"""
Ferramenta de teste CoAP (UDP, RFC 7252 + RFC 7641), so biblioteca padrao.

  python coap_tool.py server [--port 5683] [--log ficheiro]
      Responde a cada CON POST com um ACK 2.04 (piggyback, mesmo MID e token)
      e regista: hora, tipo, MID, token, path, seq do JSON e marcas de duplicado
        RETX = mesmo MID e token ja vistos (retransmissao do libcoap)
        DUP_SEQ = seq ja recebido com outro token (reenvio da aplicacao)

  python coap_tool.py observe <ip_do_no> [--port 5683] [--path telemetry] [--secs 60] [--log ficheiro]
      GET com Observe=0 e regista cada notificacao (Observe, tipo, seq do JSON).
      Responde com ACK vazio as notificacoes CON.
"""
import argparse
import json
import os
import random
import socket
import sys
import time

TYPES = {0: "CON", 1: "NON", 2: "ACK", 3: "RST"}


def now():
    t = time.time()
    return time.strftime("%H:%M:%S", time.localtime(t)) + ".%03d" % int((t % 1) * 1000)


def parse(data):
    if len(data) < 4:
        return None
    ver = data[0] >> 6
    typ = (data[0] >> 4) & 3
    tkl = data[0] & 0x0F
    code = data[1]
    mid = (data[2] << 8) | data[3]
    if ver != 1 or tkl > 8 or len(data) < 4 + tkl:
        return None
    token = data[4:4 + tkl]
    i = 4 + tkl
    opts = []
    num = 0
    payload = b""
    while i < len(data):
        if data[i] == 0xFF:
            payload = data[i + 1:]
            break
        delta = data[i] >> 4
        length = data[i] & 0x0F
        i += 1
        if delta == 13:
            delta = data[i] + 13
            i += 1
        elif delta == 14:
            delta = ((data[i] << 8) | data[i + 1]) + 269
            i += 2
        if length == 13:
            length = data[i] + 13
            i += 1
        elif length == 14:
            length = ((data[i] << 8) | data[i + 1]) + 269
            i += 2
        num += delta
        opts.append((num, data[i:i + length]))
        i += length
    return {"type": typ, "code": code, "mid": mid, "token": token, "opts": opts, "payload": payload}


def code_str(code):
    return "%d.%02d" % (code >> 5, code & 0x1F)


def seq_of(payload):
    try:
        return json.loads(payload.decode("utf-8")).get("seq")
    except Exception:
        return None


def extra_of(payload):
    try:
        j = json.loads(payload.decode("utf-8"))
        if "result" in j:  # eco do /config (sem segredos)
            return "result=%s counter=%s uri=%s" % (j.get("result"), j.get("counter"), (j.get("config") or {}).get("telemetry_uri"))
        return "fv=%s bat=%s" % (j.get("format_version"), j.get("battery_pct"))
    except Exception:
        return ""


def out(fh, line):
    print(line, flush=True)
    if fh:
        fh.write(line + "\n")
        fh.flush()


def server(args):
    fh = open(args.log, "a", encoding="utf-8") if args.log else None
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", args.port))
    out(fh, "%s START servidor UDP %d (pid %d)" % (now(), args.port, os.getpid()))
    seen_mid_tok = set()
    seen_seq = {}
    while True:
        data, addr = s.recvfrom(2048)
        m = parse(data)
        if m is None:
            out(fh, "%s %s:%d pacote invalido (%d B)" % (now(), addr[0], addr[1], len(data)))
            continue
        tok = m["token"].hex()
        path = "/".join(v.decode("utf-8", "replace") for n, v in m["opts"] if n == 11)
        seq = seq_of(m["payload"])
        marks = []
        key = (m["mid"], tok)
        if key in seen_mid_tok:
            marks.append("RETX")
        else:
            seen_mid_tok.add(key)
            if seq is not None:
                if seq in seen_seq and seen_seq[seq] != tok:
                    marks.append("DUP_SEQ(token anterior %s)" % seen_seq[seq])
                seen_seq[seq] = tok
        out(fh, "%s %s:%d %s %s mid=%d token=%s path=/%s seq=%s %s %s" % (
            now(), addr[0], addr[1], TYPES[m["type"]], code_str(m["code"]),
            m["mid"], tok, path, seq, extra_of(m["payload"]), " ".join(marks)))
        if m["type"] == 0 and m["code"] == 0:  # CON vazio (ping): responde RST, como manda o RFC 7252
            s.sendto(bytes([0x70, 0x00, m["mid"] >> 8, m["mid"] & 0xFF]), addr)
            continue
        if m["type"] == 0:  # CON: ACK piggyback com o mesmo MID e token
            code = 0x44  # 2.04
            if args.code:
                c, d = args.code.split(".")
                code = (int(c) << 5) | int(d)
            if args.ok_path and path != args.ok_path:
                code = 0x84  # 4.04
            hdr = bytes([0x60 | len(m["token"]), code, m["mid"] >> 8, m["mid"] & 0xFF])
            s.sendto(hdr + m["token"], addr)


def observe(args):
    fh = open(args.log, "a", encoding="utf-8") if args.log else None
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(1.0)
    token = os.urandom(4)
    mid = random.randint(0, 0xFFFF)
    path = args.path.encode()
    # Observe (6) vazio = registo; Uri-Path (11) delta 5
    pkt = bytes([0x40 | len(token), 0x01, mid >> 8, mid & 0xFF]) + token
    pkt += bytes([0x60])
    pkt += bytes([0x50 | len(path)]) + path if len(path) < 13 else bytes([0x5D, len(path) - 13]) + path
    s.sendto(pkt, (args.ip, args.port))
    out(fh, "%s GET Observe=0 coap://%s:%d/%s token=%s" % (now(), args.ip, args.port, args.path, token.hex()))
    end = time.time() + args.secs
    n = 0
    while time.time() < end:
        try:
            data, addr = s.recvfrom(2048)
        except socket.timeout:
            continue
        m = parse(data)
        if m is None:
            continue
        obs = [int.from_bytes(v, "big") for k, v in m["opts"] if k == 6]
        n += 1
        out(fh, "%s %s %s mid=%d observe=%s seq=%s %s" % (
            now(), TYPES[m["type"]], code_str(m["code"]), m["mid"],
            obs[0] if obs else "-", seq_of(m["payload"]), extra_of(m["payload"])))
        if m["type"] == 0:
            s.sendto(bytes([0x60, 0x00, m["mid"] >> 8, m["mid"] & 0xFF]), addr)
    if args.dereg:
        # GET com Observe=1 = cancelar o registo
        mid = random.randint(0, 0xFFFF)
        pkt = bytes([0x40 | len(token), 0x01, mid >> 8, mid & 0xFF]) + token + bytes([0x61, 0x01])
        pkt += bytes([0x50 | len(path)]) + path if len(path) < 13 else bytes([0x5D, len(path) - 13]) + path
        s.sendto(pkt, (args.ip, args.port))
        out(fh, "%s GET Observe=1 (cancelar)" % now())
    else:
        out(fh, "%s sai sem cancelar o registo" % now())
    out(fh, "%s FIM: %d mensagens" % (now(), n))


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("server")
    a.add_argument("--port", type=int, default=5683)
    a.add_argument("--log")
    a.add_argument("--code", help="responde sempre com este codigo, por exemplo 5.03")
    a.add_argument("--ok-path", help="2.04 so neste caminho; 4.04 nos outros")
    b = sub.add_parser("observe")
    b.add_argument("ip")
    b.add_argument("--port", type=int, default=5683)
    b.add_argument("--path", default="telemetry")
    b.add_argument("--secs", type=int, default=60)
    b.add_argument("--log")
    b.add_argument("--dereg", action="store_true")
    args = p.parse_args()
    server(args) if args.cmd == "server" else observe(args)


if __name__ == "__main__":
    sys.exit(main())
