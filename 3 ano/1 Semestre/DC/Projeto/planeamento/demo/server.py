#!/usr/bin/env python3
"""
Apresentacao sincronizada com a placa (defesa do EcoNode).

  python3 server.py                 placa real (portatil Ubuntu, /dev/ttyUSB0)
  python3 server.py --sim           sem placa: eventos simulados, para ensaiar os slides
  python3 server.py --gravar        guarda os eventos de cada slide em gravacoes/ (reserva)

Abre http://localhost:8100/ . Cada slide do guiao.json tem uma lista de acoes; ao avancar
para o slide o browser pede /api/act e este servidor executa-as. Tudo o que e enviado e
recebido (serie, MQTT, BLE, comandos) sai por /events (SSE) para o painel do slide.

So biblioteca padrao, mais: pyserial (serie), bleak (BLE), mosquitto, mosquitto_pub e
mosquitto_sub (MQTT). Segredos: a chave HMAC e a PSK leem-se de ../segredos/ e nunca saem
para o ecra; cada linha de ../segredos/mascarar.txt e trocada por *** em todos os eventos.
"""
import argparse, asyncio, hashlib, hmac, json, os, queue, random, re, shutil, socket
import subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", "econode"))
SEG = os.path.normpath(os.path.join(HERE, "..", "segredos"))
NODE = 1019
BASE = "econode/%d/" % NODE
ANSI = re.compile(r"\x1b\[[0-9;]*m")

p = argparse.ArgumentParser()
p.add_argument("--sim", action="store_true")
p.add_argument("--gravar", action="store_true")
p.add_argument("--porta", type=int, default=8100)
p.add_argument("--serie", default="/dev/ttyUSB0")
p.add_argument("--ip", help="IP do portatil na rede da placa (por omissao, detetado)")
p.add_argument("--chave", default=os.path.join(SEG, "hmac_key_teste.txt"))
p.add_argument("--psk", default=os.path.join(SEG, "dtls_psk_teste.txt"))
ARGS = p.parse_args()


def my_ip():
    if ARGS.ip:
        return ARGS.ip
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def read_secret(path):
    try:
        return open(path, encoding="utf-8").read().strip()
    except OSError:
        return ""


MASK = [l.strip() for l in read_secret(os.path.join(SEG, "mascarar.txt")).splitlines() if l.strip()]
for _f in (ARGS.chave, ARGS.psk):
    if read_secret(_f):
        MASK.append(read_secret(_f))

# ------------------------------------------------------------------ eventos
EVENTS = []                 # todos os eventos desta sessao
SUBS = []                   # uma queue por browser ligado
LOCK = threading.Lock()
STATE = {"slide": "capa", "broker": False}


def emit(src, text, d="", **extra):
    """src: cmd | mqtt | ble | serie | coap | nota | sis ; d: '>' enviado, '<' recebido"""
    text = ANSI.sub("", str(text)).rstrip()
    for m in MASK:
        text = text.replace(m, "***")
    ev = dict(id=len(EVENTS), t=time.time(), src=src, d=d, text=text, slide=STATE["slide"], **extra)
    with LOCK:
        EVENTS.append(ev)
        for q in SUBS:
            q.put(ev)
    if ARGS.gravar and not extra.get("gravado"):
        os.makedirs(os.path.join(HERE, "gravacoes"), exist_ok=True)
        with open(os.path.join(HERE, "gravacoes", ev["slide"] + ".jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")


def replay(slide):
    path = os.path.join(HERE, "gravacoes", slide + ".jsonl")
    if not os.path.exists(path):
        emit("sis", "sem gravacao para este slide")
        return
    evs = [json.loads(l) for l in open(path, encoding="utf-8")]
    t0 = evs[0]["t"] if evs else 0
    start = time.time()
    for e in evs:
        time.sleep(max(0, (e["t"] - t0) - (time.time() - start)))
        extra = {k: e[k] for k in ("contagem", "rotulo") if k in e}
        emit(e["src"], e["text"], e["d"], gravado=True, **extra)


# ------------------------------------------------------------------ serie
class Serie:
    def __init__(self):
        self.ser = None

    def start(self):
        import serial
        s = serial.Serial()
        s.port, s.baudrate, s.timeout = ARGS.serie, 115200, 0.2
        # DTR e RTS ativas ao abrir, senao a placa reinicia (ver tools/capture.py)
        s.dtr = True
        s.rts = True
        s.open()
        self.ser = s
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        buf = b""
        while True:
            try:
                buf += self.ser.read(4096)
            except Exception as e:
                emit("sis", "porta serie: %s" % e)
                return
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                line = line.decode("utf-8", "replace").strip()
                if line:
                    emit("serie", line)

    def reset(self):
        # so RTS ativo = EN em baixo; o BOOT fica alto e a placa arranca normal
        self.ser.dtr = False
        time.sleep(0.2)
        self.ser.dtr = True


SERIE = Serie()

# ------------------------------------------------------------------ MQTT
PROCS = {}


def broker(op):
    if op == "start" and "broker" not in PROCS:
        PROCS["broker"] = subprocess.Popen(
            ["mosquitto", "-c", os.path.join(REPO, "dashboard", "mosquitto.conf")],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        STATE["broker"] = True
        emit("cmd", "broker MQTT a correr (1883 e ws 9001)", ">")
    elif op == "stop" and "broker" in PROCS:
        PROCS.pop("broker").terminate()
        STATE["broker"] = False
        emit("cmd", "broker MQTT parado", ">")


def mqtt_watch():
    """mosquitto_sub em ciclo: quando o broker cai, volta a tentar"""
    while True:
        if not STATE["broker"]:
            time.sleep(0.5)
            continue
        pr = subprocess.Popen(["mosquitto_sub", "-h", "127.0.0.1", "-v", "-t", BASE + "#"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        for line in pr.stdout:
            topic, _, payload = line.strip().partition(" ")
            emit("mqtt", topic.replace(BASE, "") + "  " + payload, "<")
        time.sleep(0.5)


def subst(v):
    if isinstance(v, str):
        return v.replace("${IP}", my_ip()).replace("${PSK}", read_secret(ARGS.psk))
    if isinstance(v, dict):
        return {k: subst(x) for k, x in v.items()}
    return v


def cfgset(fields, bad_hmac=False):
    fields = subst(fields)
    key = bytes(32) if bad_hmac else bytes.fromhex(read_secret(ARGS.chave))
    cmd = json.dumps({"counter": int(time.time() * 1000), "set": fields}, separators=(",", ":"))
    mac = hmac.new(key, cmd.encode(), hashlib.sha256).hexdigest()
    shown = {k: ("***" if k in ("wifi_password", "dtls_psk") else v) for k, v in fields.items()}
    emit("mqtt", "config/set  %s  hmac %s…%s" % (json.dumps(shown), mac[:8], " (chave errada)" if bad_hmac else ""), ">")
    subprocess.run(["mosquitto_pub", "-h", "127.0.0.1", "-t", BASE + "config/set", "-q", "1",
                    "-m", json.dumps({"cmd": cmd, "hmac": mac})], check=False)


# ------------------------------------------------------------------ BLE
def cfg_uuid(i):
    return "e0c0de%02x-0000-4000-8000-%012x" % (i, NODE)


def sig(u):
    return "0000%04x-0000-1000-8000-00805f9b34fb" % u


BLE_CHR = {
    "temp": (sig(0x2A6E), "Temperature 0x2A6E", lambda b: "%.2f °C" % (int.from_bytes(b[:2], "little", signed=True) / 100)),
    "hum": (sig(0x2A6F), "Humidity 0x2A6F", lambda b: "%.2f %%" % (int.from_bytes(b[:2], "little") / 100)),
    "bat": (sig(0x2A19), "Battery Level 0x2A19", lambda b: "%d %%" % b[0]),
    "period": (cfg_uuid(1), "config: período", lambda b: b.decode("utf-8", "replace")),
    "ssid": (cfg_uuid(2), "config: SSID", lambda b: b.decode("utf-8", "replace")),
    "pass": (cfg_uuid(3), "config: password", lambda b: b.decode("utf-8", "replace")),
    "uri": (cfg_uuid(4), "config: URI", lambda b: b.decode("utf-8", "replace")),
}


class Ble:
    """uma ligacao que fica aberta entre slides (ligar demora alguns segundos)"""
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.client = None
        threading.Thread(target=self.loop.run_forever, daemon=True).start()

    def run(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(40)

    async def conn(self):
        from bleak import BleakClient, BleakScanner
        if self.client and self.client.is_connected:
            return self.client
        emit("ble", "a procurar EcoNode-%d" % NODE, ">")
        dev = await BleakScanner.find_device_by_name("EcoNode-%d" % NODE, timeout=15)
        if dev is None:
            raise RuntimeError("nó não encontrado")
        self.client = BleakClient(dev)
        await self.client.connect()
        emit("ble", "ligado", "<")
        return self.client

    async def read(self, car):
        u, name, dec = BLE_CHR[car]
        c = await self.conn()
        emit("ble", "read  " + name, ">")
        try:
            emit("ble", dec(bytes(await c.read_gatt_char(u))), "<")
        except Exception as e:
            emit("ble", "recusado: %s" % e, "<", erro=True)

    async def write(self, car, valor):
        u, name, _ = BLE_CHR[car]
        c = await self.conn()
        emit("ble", 'write %s  "v1|%s"' % (name, valor), ">")
        try:
            await c.write_gatt_char(u, ("v1|" + valor).encode(), response=True)
            emit("ble", "aceite", "<")
        except Exception as e:
            emit("ble", "recusado: %s" % e, "<", erro=True)


BLE = None

# ------------------------------------------------------------------ processos de fundo (servidores CoAP)
def proc(nome, cmd=None, op="start"):
    if op == "stop":
        if nome in PROCS:
            PROCS.pop(nome).terminate()
            emit("cmd", nome + " parado", ">")
        return
    if nome in PROCS:
        return
    cmd = [subst(c).replace("${REPO}", REPO) for c in cmd]
    shown = " ".join(os.path.basename(c) if "/" in c else c for c in cmd)
    emit("cmd", shown, ">")
    pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    PROCS[nome] = pr

    def pump():
        for line in pr.stdout:
            emit("coap", line, "<")
    threading.Thread(target=pump, daemon=True).start()


# ------------------------------------------------------------------ simulacao
SIM = {"seq": 92400, "pending": 0, "period": 5, "uri": "mqtt", "boot": 41}


def sim_loop():
    while True:
        time.sleep(SIM["period"])
        SIM["seq"] += 1
        emit("serie", "I (%d) sensor: leitura seq=%d" % (time.monotonic() * 1000 % 1e6, SIM["seq"]))
        if STATE["broker"]:
            n = SIM["pending"] + 1
            for s in range(SIM["seq"] - n + 1, SIM["seq"] + 1):
                emit("mqtt", 'telemetry  {"seq":%d,"boot_id":%d,"utc":"%s","temperature_c":%.2f,"humidity_pct":%.2f,"battery_pct":100,"pending":%d}'
                     % (s, SIM["boot"], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), 21 + random.random(), 48 + random.random(), SIM["seq"] - s), "<")
                emit("serie", "I telemetry: seq=%d confirmada (%s)" % (s, "PUBACK" if SIM["uri"] in ("mqtt", "ws") else "CoAP ACK"))
                time.sleep(0.15)
            SIM["pending"] = 0
        else:
            SIM["pending"] += 1
            emit("serie", "W telemetry: sem servidor, %d pendentes no cartao" % SIM["pending"])


def sim_act(a):
    t = a["tipo"]
    if t == "reset":
        SIM["boot"] += 1
        SIM["seq"] += 37
        for l in ("I main: EcoNode 1019 a arrancar (boot_id %d)" % SIM["boot"], "I sd_card: cartao montado",
                  "I config: config.json valido (v1), periodo %d s" % SIM["period"],
                  "I sd_datalog: fila do cartao: %d por entregar" % SIM["pending"],
                  "I sensor: DHT20 pronto", "I ble_service: a anunciar EcoNode-1019"):
            emit("serie", l)
            time.sleep(0.25)
    elif t == "broker":
        STATE["broker"] = a["op"] == "start"
        emit("cmd", "broker MQTT " + ("a correr" if STATE["broker"] else "parado"), ">")
    elif t == "cfgset":
        f = subst(a["set"])
        shown = {k: ("***" if k in ("wifi_password", "dtls_psk") else v) for k, v in f.items()}
        emit("mqtt", "config/set  %s  hmac 52df9edd…%s" % (json.dumps(shown), " (chave errada)" if a.get("bad_hmac") else ""), ">")
        time.sleep(0.8)
        net = "wifi_ssid" in f
        res = "err_auth" if a.get("bad_hmac") else ("pending" if net else "ok")
        if res == "ok" and "sample_period_s" in f:
            SIM["period"] = f["sample_period_s"]
        if res == "ok" and "telemetry_uri" in f:
            SIM["uri"] = f["telemetry_uri"].split(":")[0]
        emit("mqtt", 'config/status  {"result":"%s"}' % res, "<", erro=res.startswith("err"))
        if net:
            threading.Timer(a.get("sim_revert", 60), lambda: emit("mqtt", 'config/status  {"result":"reverted"}', "<")).start()
    elif t == "ble_read":
        _, name, _ = BLE_CHR[a["car"]]
        emit("ble", "read  " + name, ">")
        time.sleep(0.5)
        val = {"temp": "21.46 °C", "hum": "48.20 %", "bat": "100 %", "period": "v1|%d" % SIM["period"], "uri": "v1|mqtt://…"}.get(a["car"])
        if val:
            emit("ble", val, "<")
        else:
            emit("ble", "recusado: Read Not Permitted (0x02)", "<", erro=True)
    elif t == "ble_write":
        _, name, _ = BLE_CHR[a["car"]]
        v = subst(a["valor"])
        emit("ble", 'write %s  "v1|%s"' % (name, v), ">")
        time.sleep(0.5)
        emit("ble", "aceite", "<")
        if a["car"] == "period":
            SIM["period"] = int(v)
        if a["car"] == "uri":
            SIM["uri"] = v.split(":")[0]
    elif t == "proc":
        emit("cmd", a["nome"] + (" parado" if a.get("op") == "stop" else " a correr"), ">")


# ------------------------------------------------------------------ acoes
def run_actions(acts):
    for a in acts:
        try:
            t = a["tipo"]
            if a.get("antes"):
                time.sleep(a["antes"])
            if t == "nota":
                emit("nota", a["texto"])
            elif t == "contagem":
                emit("sis", a.get("rotulo", ""), contagem=a["segundos"], rotulo=a.get("rotulo", ""))
            elif ARGS.sim:
                sim_act(a)
            elif t == "reset":
                emit("cmd", "reset da placa (EN)", ">")
                SERIE.reset()
            elif t == "broker":
                broker(a["op"])
            elif t == "cfgset":
                cfgset(a["set"], a.get("bad_hmac", False))
            elif t == "ble_read":
                BLE.run(BLE.read(a["car"]))
            elif t == "ble_write":
                BLE.run(BLE.write(a["car"], subst(a["valor"])))
            elif t == "proc":
                proc(a["nome"], a.get("cmd"), a.get("op", "start"))
        except Exception as e:
            emit("sis", "ação %s falhou: %s" % (a.get("tipo"), e), erro=True)


def preflight():
    if ARGS.sim:
        return [["modo", False, "SIMULAÇÃO: sem placa"]]
    r = []
    r.append(["porta série", os.path.exists(ARGS.serie), ARGS.serie])
    for b in ("mosquitto", "mosquitto_pub", "mosquitto_sub", "coap-server-openssl"):
        r.append([b, shutil.which(b) is not None, ""])
    try:
        import bleak  # noqa
        r.append(["bleak", True, ""])
    except ImportError:
        r.append(["bleak", False, "pip install bleak"])
    r.append(["chave HMAC", bool(read_secret(ARGS.chave)), ""])
    r.append(["PSK", bool(read_secret(ARGS.psk)), ""])
    ip = my_ip()
    r.append(["IP do portátil", not ip.startswith("127."), ip])
    r.append(["broker", STATE["broker"], ""])
    return r


# ------------------------------------------------------------------ HTTP
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
        ".png": "image/png", ".jpg": "image/jpeg", ".mp4": "video/mp4", ".gif": "image/gif", ".svg": "image/svg+xml"}
ROOTS = {"/ev/": os.path.join(REPO, "docs", "evidences"), "/dash/": os.path.join(REPO, "dashboard"), "/": HERE}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            q = queue.Queue()
            with LOCK:
                SUBS.append(q)
            try:
                while True:
                    try:
                        ev = q.get(timeout=10)
                        self.wfile.write(("data: %s\n\n" % json.dumps(ev, ensure_ascii=False)).encode())
                    except queue.Empty:
                        self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
            except OSError:
                pass
            finally:
                with LOCK:
                    SUBS.remove(q)
            return
        if path == "/api/info":
            return self.send(200, json.dumps({"sim": ARGS.sim, "ip": my_ip(), "preflight": preflight()}).encode())
        if path == "/":
            path = "/index.html"
        for prefix, root in ROOTS.items():
            if path.startswith(prefix):
                full = os.path.normpath(os.path.join(root, path[len(prefix):]))
                if full.startswith(root) and os.path.isfile(full) and "segredos" not in full:
                    return self.send(200, open(full, "rb").read(), MIME.get(os.path.splitext(full)[1], "application/octet-stream"))
                break
        self.send(404, b"{}")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
        if self.path == "/api/act":
            STATE["slide"] = body.get("slide", STATE["slide"])
            threading.Thread(target=run_actions, args=(body.get("acoes", []),), daemon=True).start()
        elif self.path == "/api/replay":
            STATE["slide"] = body["slide"]
            threading.Thread(target=replay, args=(body["slide"],), daemon=True).start()
        self.send(200, b"{}")


def main():
    global BLE
    if ARGS.sim:
        STATE["broker"] = True
        threading.Thread(target=sim_loop, daemon=True).start()
    else:
        BLE = Ble()
        try:
            SERIE.start()
        except Exception as e:
            print("porta serie:", e)
        broker("start")
        threading.Thread(target=mqtt_watch, daemon=True).start()
    print("http://localhost:%d/  %s  IP %s" % (ARGS.porta, "(SIMULACAO)" if ARGS.sim else "", my_ip()))
    try:
        ThreadingHTTPServer(("127.0.0.1", ARGS.porta), H).serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for pr in PROCS.values():
            pr.terminate()


if __name__ == "__main__":
    main()
