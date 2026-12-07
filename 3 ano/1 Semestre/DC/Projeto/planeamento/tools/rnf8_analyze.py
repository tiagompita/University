#!/usr/bin/env python3
"""
Analise da medicao do RNF8 feita pelo rnf8_measure.py (modo "analisar").

Le a serie a 1 kHz, os instantes das publicacoes MQTT e as janelas a 100 kHz, e escreve na
pasta das evidencias: os graficos (30 min, um periodo de 60 s, zoom de uma amostra), a serie
reduzida a 10 Hz e um analise.json com os numeros usados na tabela de patamares.
"""
import csv
import gzip
import json
import os

import numpy as np
from PIL import Image, ImageDraw

RATE = 100_000
INK = "#1f2b31"
RED = "#b4233c"
BLUE = "#3b4cc0"
GREY = "#8a989c"


def plot(path, title, x, y_lo, y_hi, x_label, marks=None, y_max=None, y_line=None, notes=None):
    """Grafico de linha com envelope minimo/maximo por coluna de pixeis."""
    w, h = 1200, 460
    left, right, top, bottom = 70, 20, 40, 50
    im = Image.new("RGB", (w, h), "white")
    dr = ImageDraw.Draw(im)
    x0, x1 = float(x[0]), float(x[-1])
    ymax = y_max if y_max else float(np.max(y_hi)) * 1.05

    def px(v):
        return left + (w - left - right) * (v - x0) / (x1 - x0)

    def py(v):
        return h - bottom - (h - top - bottom) * min(v, ymax) / ymax

    # grelha e eixos
    for k in range(6):
        v = ymax * k / 5
        dr.line([(left, py(v)), (w - right, py(v))], fill="#e3e9e6")
        dr.text((8, py(v) - 6), f"{v:.0f} mA", fill=GREY)
    for k in range(11):
        v = x0 + (x1 - x0) * k / 10
        dr.line([(px(v), h - bottom), (px(v), h - bottom + 5)], fill=GREY)
        dr.text((px(v) - 12, h - bottom + 9), f"{v:.4g}", fill=GREY)
    dr.text((w - right - 60, h - 18), x_label, fill=GREY)
    dr.text((left, 10), title, fill=INK)

    for m in marks or []:
        if x0 <= m <= x1:
            dr.line([(px(m), top), (px(m), h - bottom)], fill="#c9d7d1")

    cols = w - left - right
    edges = np.linspace(0, len(x), cols + 1).astype(int)
    for c in range(cols):
        a, b = edges[c], max(edges[c + 1], edges[c] + 1)
        lo, hi = float(np.min(y_lo[a:b])), float(np.max(y_hi[a:b]))
        dr.line([(left + c, py(hi)), (left + c, py(lo))], fill=RED)
    if y_line is not None:
        dr.line([(left, py(y_line)), (w - right, py(y_line))], fill=BLUE)
        dr.text((w - right - 150, py(y_line) - 14), f"media {y_line:.1f} mA", fill=BLUE)
    for k, text in enumerate(notes or []):
        dr.text((left + 8, top + 4 + 14 * k), text, fill=INK)
    im.save(path, "PNG", optimize=True)


def analyze(args):
    src, dst = args.out, args.evid
    os.makedirs(dst, exist_ok=True)
    s = np.load(os.path.join(src, "serie_1khz.npy")).astype(np.float64) / 1000.0   # mA, 1 kHz
    with open(os.path.join(src, "resumo.json")) as f:
        summary = json.load(f)
    msgs = [float(r["t_s_desde_o_inicio"]) for r in csv.DictReader(open(os.path.join(src, "mqtt.csv"), encoding="utf-8"))]
    t = np.arange(len(s)) / 1000.0
    mean = summary["media_mA"]

    # ---- niveis onde o sistema passa o tempo: histograma da serie a 1 kHz ----
    hist, edges = np.histogram(s, bins=np.arange(0, max(400.0, s.max() + 1), 0.5))
    order = np.argsort(hist)[::-1]
    levels = []
    for i in order:
        c = (edges[i] + edges[i + 1]) / 2
        if all(abs(c - l["mA"]) > 4 for l in levels):
            near = (s > c - 2) & (s < c + 2)
            levels.append({"mA": round(float(c), 1), "tempo_pct": round(100 * float(near.mean()), 2)})
        if len(levels) >= 6:
            break
    pct = {p: round(float(np.percentile(s, p)), 2) for p in (1, 5, 25, 50, 75, 95, 99, 99.9)}

    # ---- periodicidades: espectro da serie a 1 kHz (media retirada) ----
    seg = s[: (len(s) // 65536) * 65536].reshape(-1, 65536)
    spec = np.abs(np.fft.rfft(seg - seg.mean(axis=1, keepdims=True), axis=1)).mean(axis=0)
    freqs = np.fft.rfftfreq(65536, d=0.001)
    peaks = []
    for i in np.argsort(spec[5:])[::-1] + 5:
        f = float(freqs[i])
        if all(abs(f - p["Hz"]) > 0.15 for p in peaks):
            peaks.append({"Hz": round(f, 3), "periodo_ms": round(1000.0 / f, 1), "peso": round(float(spec[i]), 1)})
        if len(peaks) >= 10:
            break

    # ---- a amostra: media das publicacoes alinhadas, a 1 kHz, de -3 s a +2 s ----
    stack = []
    for m in msgs:
        i = int(m * 1000)
        if i - 3000 >= 0 and i + 2000 <= len(s):
            stack.append(s[i - 3000:i + 2000])
    event = np.mean(stack, axis=0) if stack else np.zeros(5000)
    base = float(np.median(s))
    extra = event - base
    event_charge_mC = float(extra[extra > 0].sum() / 1000.0)        # mA*s = mC
    # impulsos acima da base, fora das amostras: quantos por segundo e quanto duram
    thr = base + 15.0
    above = s > thr
    starts = np.flatnonzero(above[1:] & ~above[:-1])
    ends = np.flatnonzero(~above[1:] & above[:-1])
    if len(ends) and len(starts) and ends[0] < starts[0]:
        ends = ends[1:]
    n = min(len(starts), len(ends))
    widths = (ends[:n] - starts[:n]) if n else np.array([0])

    analysis = {
        "rotulo": args.label,
        "media_mA": mean,
        "mediana_mA": base,
        "percentis_mA_a_1khz": pct,
        "niveis_mais_frequentes": levels,
        "periodicidades": peaks,
        "amostras_alinhadas": len(stack),
        "carga_extra_por_amostra_mC": round(event_charge_mC, 2),
        "contributo_das_amostras_para_a_media_mA": round(event_charge_mC / 60.0, 3),
        "impulsos_acima_de_base_mais_15mA": {
            "por_segundo": round(n / (len(s) / 1000.0), 2),
            "largura_mediana_ms": float(np.median(widths)),
            "largura_p95_ms": float(np.percentile(widths, 95)),
            "tempo_pct": round(100 * float(above.mean()), 2),
        },
    }
    with open(os.path.join(dst, "analise.json"), "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2, ensure_ascii=False)
    with open(os.path.join(dst, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # ---- serie reduzida para o repo: media, minimo e maximo por janela de 100 ms ----
    k = (len(s) // 100) * 100
    r = s[:k].reshape(-1, 100)
    with gzip.open(os.path.join(dst, "serie_10hz.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "media_mA", "min_mA", "max_mA"])
        for i in range(len(r)):
            w.writerow([f"{i / 10:.1f}", f"{r[i].mean():.2f}", f"{r[i].min():.2f}", f"{r[i].max():.2f}"])
    with open(os.path.join(dst, "mqtt.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t_s_desde_o_inicio"])
        for m in msgs:
            w.writerow([f"{m:.3f}"])

    # ---- graficos ----
    sec = s[: (len(s) // 1000) * 1000].reshape(-1, 1000)
    plot(os.path.join(dst, "30min.png"),
         f"{args.label}: 30 min, minimo e maximo por segundo (as linhas claras sao as publicacoes MQTT)",
         np.arange(len(sec)) / 60.0, sec.min(axis=1), sec.max(axis=1), "min",
         marks=[m / 60.0 for m in msgs], y_line=mean)
    if len(msgs) > 3:
        a = int((msgs[2] - 10.0) * 1000)
        b = a + 60000
        plot(os.path.join(dst, "periodo_60s.png"),
             f"{args.label}: um periodo de 60 s a 1 kHz (publicacao aos {msgs[2] - a / 1000.0:.1f} s)",
             t[a:b] - t[a], s[a:b], s[a:b], "s", marks=[m - a / 1000.0 for m in msgs], y_line=mean)
    win = os.path.join(src, "janela_1.npy")
    if os.path.exists(win):
        wv = np.load(win).astype(np.float64) / 1000.0
        tw = np.arange(len(wv)) / RATE
        plot(os.path.join(dst, "amostra_2s.png"),
             f"{args.label}: uma amostra a 100 kHz (a publicacao chega ao PC aos 1,5 s)",
             tw, wv, wv, "s", marks=[1.5])
        a, b = int(1.0 * RATE), int(1.6 * RATE)
        plot(os.path.join(dst, "amostra_zoom.png"),
             f"{args.label}: zoom da amostra, 600 ms a 100 kHz",
             (tw[a:b] - tw[a]) * 1000.0, wv[a:b], wv[a:b], "ms", marks=[500.0])
        a, b = int(0.2 * RATE), int(0.5 * RATE)
        plot(os.path.join(dst, "repouso_300ms.png"),
             f"{args.label}: 300 ms em repouso a 100 kHz (antes da amostra)",
             (tw[a:b] - tw[a]) * 1000.0, wv[a:b], wv[a:b], "ms")
    plot(os.path.join(dst, "amostra_media.png"),
         f"{args.label}: media de {len(stack)} amostras alinhadas pela publicacao (aos 3 s), a 1 kHz",
         np.arange(5000) / 1000.0, event, event, "s", marks=[3.0], y_line=base)
    print(json.dumps(analysis, indent=2, ensure_ascii=False))
