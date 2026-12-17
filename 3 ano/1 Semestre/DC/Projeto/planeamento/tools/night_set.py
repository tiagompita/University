#!/usr/bin/env python3
"""
Envia um config/set assinado ao no quando ele esta com a janela do Wi-Fi ligada: espera por uma
mensagem de telemetria (o no esta a escuta nesse momento) e publica logo a seguir.

  python night_set.py --set '{"x":{"win":1}}' [--tries 3] [--no-sync]

Imprime o resultado do eco (ok, pending, err_...) ou SEM_ECO. Nunca escreve a chave.
"""
import argparse, hashlib, hmac, json, os, subprocess, sys, threading, time

MOSQ = r"C:\Program Files\mosquitto"
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = os.path.join(HERE, "..", "segredos", "hmac_key_teste.txt")
BASE = "econode/1019/"


def signed(fields):
    key = bytes.fromhex(open(KEY).read().strip())
    counter = int(time.time() * 1000)
    cmd = json.dumps({"counter": counter, "set": fields}, separators=(",", ":"))
    mac = hmac.new(key, cmd.encode(), hashlib.sha256).hexdigest()
    return counter, json.dumps({"cmd": cmd, "hmac": mac})


def attempt(fields, sync, timeout):
    echoes = []
    sub = subprocess.Popen([MOSQ + r"\mosquitto_sub.exe", "-h", "127.0.0.1", "-v", "-t", BASE + "telemetry",
                            "-t", BASE + "config/status"], stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    sent = [None]
    counter = [None]

    def send():
        counter[0], payload = signed(fields)
        subprocess.run([MOSQ + r"\mosquitto_pub.exe", "-h", "127.0.0.1", "-t", BASE + "config/set", "-q", "1", "-m", payload])
        sent[0] = time.time()

    def reader():
        for line in sub.stdout:
            topic, _, body = line.partition(" ")
            if topic.endswith("telemetry") and sent[0] is None and sync:
                send()
            elif topic.endswith("config/status") and counter[0] is not None and ('"counter":%d' % counter[0]) in body:
                echoes.append(body.strip())

    threading.Thread(target=reader, daemon=True).start()
    time.sleep(0.4)
    if not sync:
        send()
    t0 = time.time()
    while time.time() - t0 < timeout and not echoes:
        time.sleep(0.05)
    sub.kill()
    if not echoes:
        return None, sent[0]
    try:
        return json.loads(echoes[0]).get("result"), sent[0]
    except ValueError:
        return "eco_invalido", sent[0]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--set", required=True)
    p.add_argument("--tries", type=int, default=3)
    p.add_argument("--no-sync", action="store_true")
    p.add_argument("--timeout", type=float, default=200.0)
    a = p.parse_args()
    fields = json.loads(a.set)
    for i in range(a.tries):
        res, when = attempt(fields, not a.no_sync, a.timeout if not a.no_sync else 8.0)
        print(time.strftime("%H:%M:%S"), "tentativa", i + 1, "campos", sorted(fields.keys()), "->", res or "SEM_ECO", flush=True)
        if res:
            return 0 if res in ("ok", "pending") else 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
