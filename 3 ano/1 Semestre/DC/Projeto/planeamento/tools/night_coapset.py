#!/usr/bin/env python3
"""Pedido assinado por CoAP (POST /config do no) logo a seguir a uma leitura chegar ao servidor
CoAP ou DTLS do PC, para cair dentro da janela do Wi-Fi.
  python night_coapset.py --set '{"telemetry_uri":"mqtt://..."}' --log <servidor_coap.txt|servidor_dtls.txt> [--tries 3]"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppk_plano

a = argparse.ArgumentParser()
a.add_argument("--set", required=True); a.add_argument("--log", required=True); a.add_argument("--tries", type=int, default=3)
a = a.parse_args()
fields = json.loads(a.set)
for i in range(a.tries):
    pos = os.path.getsize(a.log)
    t0 = time.time()
    while time.time() - t0 < 200:
        time.sleep(0.05)
        if os.path.getsize(a.log) > pos:
            with open(a.log, encoding="utf-8", errors="replace") as f:
                f.seek(pos); new = f.read()
            pos = os.path.getsize(a.log)
            if "CON 0.02" in new or "c:POST" in new:
                break
    else:
        print(time.strftime("%H:%M:%S"), "tentativa", i + 1, "sem leitura em 200 s"); continue
    r = ppk_plano.coap_set(fields)
    print(time.strftime("%H:%M:%S"), "tentativa", i + 1, "->", r, flush=True)
    if "2.04" in r:
        sys.exit(0)
sys.exit(1)
