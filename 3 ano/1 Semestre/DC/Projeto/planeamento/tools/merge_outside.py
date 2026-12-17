#!/usr/bin/env python3
"""
config/set enviado FORA da janela do Wi-Fi: espera por uma leitura, deixa passar --delay s (a janela
ja fechou), publica com QoS 1 e espera pelo eco. Com a sessao persistente o eco chega na janela seguinte.

  python merge_outside.py [--set '{"sample_period_s":60}'] [--delay 20] [--wait 120]

Imprime as horas da leitura, do envio, da leitura seguinte e do eco. Nunca escreve a chave.
"""
import argparse, json, os, subprocess, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from night_set import signed, MOSQ, BASE  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("--set", default='{"sample_period_s":60}')
a.add_argument("--delay", type=float, default=20)
a.add_argument("--wait", type=float, default=120)
a = a.parse_args()

lines = []
sub = subprocess.Popen([MOSQ + r"\mosquitto_sub.exe", "-h", "127.0.0.1", "-v", "-t", BASE + "telemetry",
                        "-t", BASE + "config/status"], stdout=subprocess.PIPE, text=True,
                       encoding="utf-8", errors="replace")


def reader():
    for line in sub.stdout:
        lines.append((time.time(), line.strip()))


threading.Thread(target=reader, daemon=True).start()


def hms(t):
    return time.strftime("%H:%M:%S", time.localtime(t))


def wait_for(pred, start, limit):
    t0 = time.time()
    while time.time() - t0 < limit:
        for t, l in lines[start:]:
            if pred(l):
                return t, l
        time.sleep(0.2)
    return None, None


t_tel, _ = wait_for(lambda l: l.startswith(BASE + "telemetry"), 0, 150)
if t_tel is None:
    print("SEM_LEITURA"); sys.exit(2)
print("leitura", hms(t_tel))
time.sleep(a.delay)
mark = len(lines)
counter, payload = signed(json.loads(a.set))
subprocess.run([MOSQ + r"\mosquitto_pub.exe", "-h", "127.0.0.1", "-q", "1", "-t", BASE + "config/set",
                "-m", payload], check=True)
t_sent = time.time()
print("enviado", hms(t_sent), "counter", counter)
t_next, _ = wait_for(lambda l: l.startswith(BASE + "telemetry"), mark, a.wait)
print("leitura seguinte", hms(t_next) if t_next else "nenhuma")
t_eco, eco = wait_for(lambda l: l.startswith(BASE + "config/status") and str(counter) in l, mark, a.wait)
if t_eco is None:
    print("SEM_ECO"); sys.exit(1)
res = json.loads(eco.split(" ", 1)[1]).get("result")
print("eco", hms(t_eco), "resultado", res, "atraso %.1f s" % (t_eco - t_sent))
sub.kill()
