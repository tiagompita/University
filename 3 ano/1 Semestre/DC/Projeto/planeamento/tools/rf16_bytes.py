#!/usr/bin/env python3
"""
Bytes por leitura a partir de uma captura (pcapng) do trafego do no com o PC (RF16).
  python rf16_bytes.py <captura.pcapng> <mqtt|ws|coap|coaps> [--node 192.168.1.68]
Usa o tshark so para exportar campos; nao decifra o DTLS (nao precisa da PSK).
Por leitura:
  aplicacao  = bytes do JSON da leitura
  protocolo  = bytes acima do TCP/UDP que nao sao o JSON (MQTT, WS, CoAP, registos DTLS)
  IP         = soma do ip.len de todos os pacotes da leitura (com a janela: a sessao inteira)
"""
import argparse, collections, json, statistics, subprocess, sys

TSHARK = r"C:\Program Files\Wireshark\tshark.exe"
PORTS = {"mqtt": 1883, "ws": 9001, "coap": 5683, "coaps": 5684}
FIELDS = ["frame.number", "frame.time_epoch", "ip.src", "ip.dst", "ip.len", "tcp.stream",
          "tcp.len", "tcp.flags.syn", "tcp.flags.fin", "udp.length", "mqtt.msgtype", "mqtt.topic",
          "mqtt.msg", "mqtt.len", "websocket.payload_length", "coap.type", "coap.code",
          "coap.mid", "coap.payload_length", "dtls.record.content_type", "dtls.record.length",
          "dtls.handshake.type"]


def rows(pcap, node, port):
    flt = "ip.addr==%s && (tcp.port==%d || udp.port==%d)" % (node, port, port)
    args = [TSHARK, "-r", pcap, "-Y", flt, "-T", "fields", "-E", "separator=\t",
            "-E", "occurrence=a", "-E", "aggregator=,"]
    for f in FIELDS:
        args += ["-e", f]
    if port == 9001:
        args += ["-d", "tcp.port==9001,http"]
    if port == 5684:
        args += ["-d", "udp.port==5684,dtls"]
    if port == 5683:
        args += ["-d", "udp.port==5683,coap"]
    out = subprocess.run(args, capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        v = line.split("\t")
        yield dict(zip(FIELDS, v + [""] * (len(FIELDS) - len(v))))


def ints(s):
    return [int(x) for x in s.split(",") if x != ""]


def is_reading(payload_hex):
    try:
        j = json.loads(bytes.fromhex(payload_hex.replace(":", "")).decode())
        return "seq" in j
    except Exception:
        return False


def tcp_sessions(rs, node):
    by = collections.defaultdict(list)
    for r in rs:
        by[r["tcp.stream"]].append(r)
    res = []
    for k, pk in by.items():
        ip = sum(int(r["ip.len"]) for r in pk)
        tcp_payload = sum(int(r["tcp.len"] or 0) for r in pk)
        pub = [r for r in pk if r["ip.src"] == node and "3" in r["mqtt.msgtype"].split(",")]
        app = 0
        n = 0
        for r in pub:
            for t, m in zip(r["mqtt.topic"].split(","), r["mqtt.msg"].split(",")):
                if t.endswith("/telemetry") and is_reading(m):
                    app += len(m.replace(":", "")) // 2
                    n += 1
        res.append({"stream": k, "pacotes": len(pk), "ip": ip, "acima_tcp": tcp_payload,
                    "leituras": n, "app": app, "t0": float(pk[0]["frame.time_epoch"])})
    return sorted(res, key=lambda s: s["t0"])


def main():
    a = argparse.ArgumentParser()
    a.add_argument("pcap"); a.add_argument("modo", choices=PORTS)
    a.add_argument("--node", default="192.168.1.68")
    a = a.parse_args()
    rs = list(rows(a.pcap, a.node, PORTS[a.modo]))
    if a.modo in ("mqtt", "ws"):
        ss = [s for s in tcp_sessions(rs, a.node) if s["leituras"] == 1]
        print("sessoes com 1 leitura:", len(ss))
        for s in ss:
            print("  %(pacotes)3d pacotes  IP %(ip)5d B  acima do TCP %(acima_tcp)5d B  JSON %(app)d B" % s)
        if ss:
            for k in ("pacotes", "ip", "acima_tcp", "app"):
                print("mediana", k, statistics.median(s[k] for s in ss))
    else:
        for r in rs:
            print(r["frame.time_epoch"][:14], r["ip.src"], r["ip.len"], r["udp.length"],
                  r["coap.type"], r["coap.code"], r["coap.payload_length"],
                  r["dtls.record.content_type"], r["dtls.record.length"], r["dtls.handshake.type"])


if __name__ == "__main__":
    main()
