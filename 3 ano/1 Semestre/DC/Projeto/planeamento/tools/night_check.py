#!/usr/bin/env python3
"""Resumo de uma medicao: media, faixas de corrente, seq e boot_id. python night_check.py <pasta> [<pasta>...]"""
import csv, json, re, sys
import numpy as np

for folder in sys.argv[1:]:
    r = json.load(open(folder + "/resumo.json", encoding="utf-8"))
    s = np.load(folder + "/serie_1khz.npy"); s = (s[:, -1] if s.ndim > 1 else s) / 1000.0
    rows = list(csv.reader(open(folder + "/mqtt.csv", encoding="utf-8")))[1:]
    seqs = [int(m.group(1)) for m in (re.search(r'"seq":(\d+)', x[2]) for x in rows) if m]
    boots = sorted({m.group(1) for m in (re.search(r'"boot_id":(\d+)', x[2]) for x in rows) if m})
    cont = all(b - a == 1 for a, b in zip(seqs, seqs[1:]))
    pm = [s[i * 60000:(i + 1) * 60000].mean() for i in range(len(s) // 60000)]
    name = folder.replace("\\", "/").rstrip("/").split("/")[-1]
    print("%s: media %.2f mA | <12: %.0f%% (%.1f) | 12-25: %.0f%% | 25-60: %.0f%% | >60: %.0f%% (%.0f) | min %.1f max %.0f" % (
        name, r["media_mA"], 100 * (s < 12).mean(), s[s < 12].mean() if (s < 12).any() else 0, 100 * ((s >= 12) & (s < 25)).mean(),
        100 * ((s >= 25) & (s < 60)).mean(), 100 * (s >= 60).mean(), s[s >= 60].mean() if (s >= 60).any() else 0, s.min(), s.max()))
    print("   por minuto: %s" % " ".join("%.1f" % x for x in pm))
    print("   mqtt: %d mensagens, seq %s a %s, seguidos=%s, boot_id=%s" % (len(seqs), seqs[0] if seqs else "-", seqs[-1] if seqs else "-", cont, boots))
