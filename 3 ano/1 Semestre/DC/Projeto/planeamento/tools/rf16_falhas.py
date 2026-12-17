#!/usr/bin/env python3
"""
RF16, falhas: le o registo de um servidor CoAP (coap_tool.py) ou DTLS (coap-server-openssl -v 7)
e, dado o instante em que o servidor voltou, diz quanto tempo passou ate a 1.a entrega, os seq
entregues depois e se ha falhas ou trocas de ordem.

  python rf16_falhas.py <registo> --up HH:MM:SS [--last-seq N]
"""
import argparse, re, sys
from datetime import datetime


def secs(hms):
    h, m, s = hms.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def entries(path):
    out = []
    last_t = None
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"(?:\w{3} \d{2} )?(\d{2}:\d{2}:\d{2}(?:\.\d+)?) ", line)
        if m:
            last_t = secs(m.group(1))
        s = re.search(r'seq[=":]+(\d+)', line)
        if s and ("CON" in line) and last_t is not None and "RETX" not in line:
            out.append((last_t, int(s.group(1))))
    return out


a = argparse.ArgumentParser()
a.add_argument("log")
a.add_argument("--up", required=True)
a.add_argument("--last-seq", type=int)
a = a.parse_args()
up = secs(a.up)
got = [(t, s) for t, s in entries(a.log) if t >= up]
if not got:
    print("sem entregas depois de", a.up); sys.exit(1)
seqs = [s for _, s in got]
uniq = []
for s in seqs:
    if s not in uniq:
        uniq.append(s)
ordem = all(y > x for x, y in zip(uniq, uniq[1:]))
cont = all(y - x == 1 for x, y in zip(uniq, uniq[1:]))
inicio_ok = a.last_seq is None or uniq[0] == a.last_seq + 1
print("1.a entrega %.1f s depois de o servidor voltar" % (got[0][0] - up))
print("entregas:", len(seqs), "seq unicos:", len(uniq), "de", uniq[0], "a", uniq[-1])
print("por ordem:", ordem, "| sem falhas:", cont and inicio_ok, "| duplicados:", len(seqs) - len(uniq))
print("RF16_OK" if (ordem and cont and inicio_ok) else "RF16_FALHOU")
