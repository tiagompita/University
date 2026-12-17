#!/usr/bin/env python3
"""
Ensaio longo no USB: a partir do registo continuo da telemetria verifica o boot_id, o seq e os
intervalos entre chegadas, e no log serie conta os arranques e o motivo de cada um.

  python ensaio_check.py <inicio HH:MM:SS> <fim HH:MM:SS> (de hoje) <registo_mqtt> <log_serie>
"""
import json, re, sys, time

ini, fim, mqtt, serie = sys.argv[1:5]


def today(hms):
    return time.mktime(time.strptime(time.strftime("%Y-%m-%d ") + hms, "%Y-%m-%d %H:%M:%S"))


t_ini, t_fim = today(ini), today(fim)
rows = []
for line in open(mqtt, encoding="utf-8", errors="replace"):
    p = line.split(" ", 3)
    if len(p) < 4 or not p[2].endswith("/telemetry") or not (t_ini <= float(p[1]) <= t_fim):
        continue
    try:
        d = json.loads(p[3])
    except ValueError:
        continue
    rows.append((float(p[1]), d["seq"], d["boot_id"], d.get("timestamp_ms")))

if not rows:
    print("SEM_LEITURAS"); sys.exit(1)
seqs = [r[1] for r in rows]
boots = sorted({r[2] for r in rows})
gaps = [(a[1], b[1]) for a, b in zip(rows, rows[1:]) if b[1] != a[1] + 1]
dt = [b[0] - a[0] for a, b in zip(rows, rows[1:])]
late = [round(x, 1) for x in dt if x > 75]
dts = [b[3] - a[3] for a, b in zip(rows, rows[1:]) if a[2] == b[2] and a[3] is not None and b[3] is not None]
print("leituras", len(rows), "seq", seqs[0], "->", seqs[-1], "boot_id", boots)
print("buracos no seq", gaps if gaps else "nenhum")
print("intervalo entre chegadas: min %.1f s, max %.1f s; acima de 75 s: %s" % (min(dt), max(dt), late if late else "nenhum"))
if dts:
    print("periodo pelo timestamp_ms: min %d ms, max %d ms, medio %.1f ms" % (min(dts), max(dts), sum(dts) / len(dts)))
txt = open(serie, encoding="utf-8", errors="replace").read()
print("arranques no log serie:", re.findall(r"arranque \d+: reset \w+", txt) or "nenhum")
print("panic/watchdog no log serie:", len(re.findall(r"Guru Meditation|abort\(\)|task_wdt|Backtrace", txt)))
