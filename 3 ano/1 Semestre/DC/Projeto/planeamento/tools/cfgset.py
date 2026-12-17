#!/usr/bin/env python3
"""
Envia um pedido assinado para econode/<id>/config/set e mostra os ecos de config/status.

  python cfgset.py --key-file ../segredos/hmac_key_teste.txt --set '{"sample_period_s":10}' [--wait 5]
  --bad-hmac        assina com uma chave errada
  --counter N       usa este contador em vez da hora
  --save-cmd F      guarda o pedido em F;  --replay F  reenvia o pedido guardado em F
  --no-send         nao publica por MQTT: o pedido guardado envia-se por CoAP (POST /config)

Precisa do mosquitto_pub e do mosquitto_sub. Nunca escreve a chave no ecra.
"""
import argparse, hashlib, hmac, json, subprocess, sys, threading, time

MOSQ = r"C:\Program Files\mosquitto"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--key-file", required=True)
    p.add_argument("--set", default="{}")
    p.add_argument("--base", default="econode/1019/")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--wait", type=float, default=5.0)
    p.add_argument("--bad-hmac", action="store_true")
    p.add_argument("--counter", type=int, default=0)
    p.add_argument("--save-cmd")
    p.add_argument("--replay")
    p.add_argument("--no-send", action="store_true", help="so gera o pedido (com --save-cmd), para enviar por CoAP")
    a = p.parse_args()

    if a.replay:
        payload = open(a.replay, encoding="utf-8").read()
    else:
        key = bytes.fromhex(open(a.key_file).read().strip())
        if a.bad_hmac:
            key = bytes(32)
        counter = a.counter or int(time.time() * 1000)
        cmd = json.dumps({"counter": counter, "set": json.loads(a.set)}, separators=(",", ":"))
        mac = hmac.new(key, cmd.encode(), hashlib.sha256).hexdigest()
        payload = json.dumps({"cmd": cmd, "hmac": mac})
        print("pedido: counter", counter, "campos", sorted(json.loads(a.set).keys()))
    if a.save_cmd:
        open(a.save_cmd, "w", encoding="utf-8").write(payload)
    if a.no_send:
        return

    out = []
    def listen():
        r = subprocess.run([MOSQ + r"\mosquitto_sub.exe", "-h", a.host, "-t", a.base + "config/status",
                            "-W", str(int(a.wait))], capture_output=True, text=True)
        out.extend(r.stdout.splitlines())
    t = threading.Thread(target=listen); t.start()
    time.sleep(0.7)
    subprocess.run([MOSQ + r"\mosquitto_pub.exe", "-h", a.host, "-t", a.base + "config/set", "-q", "1", "-m", payload], check=True)
    t0 = time.time()
    t.join()
    for line in out:
        print("eco:", line)
    if not out:
        print("eco: (nenhum em %.0f s)" % a.wait)

if __name__ == "__main__":
    main()
