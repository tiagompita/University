#!/usr/bin/env python3
"""
Graficos dos registos do night_test.py, para as pastas de evidencias.

  python night_plots.py arranques --csv fase1_arranques.csv --out tempo_por_ciclo.png [--title "..."]
  python night_plots.py resistencia --dir <pasta com fase3_*.csv> --out resistencia.png
  python night_plots.py consumo --ref v1/analise.json --new v2/analise.json --out lado_a_lado.png
  python night_plots.py traco --npz a.npz [--npz2 b.npz --label "..." --label2 "..."] [--t0 0.75 --t1 1.0] --out a.png

Precisa de: pip install matplotlib numpy
"""
import argparse
import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK = "#1f2b31"
RED = "#b4233c"
BLUE = "#3b4cc0"
GREY = "#8a989c"
TARGET_MA = 16.48       # meta do RNF8: 20 % da referencia


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e3e9e6", linewidth=0.8)
    ax.set_axisbelow(True)


def plot_boots(args):
    rows = list(csv.DictReader(open(args.csv, encoding="utf-8")))
    n = [int(r["ciclo"]) for r in rows]
    t = [float(r["t_primeira_mensagem_s"]) if r["t_primeira_mensagem_s"] else None for r in rows]
    cur = [float(r["corrente_media_1o_minuto_mA"]) for r in rows]
    top = max([x for x in t if x is not None] + [10.0]) * 2

    fig, (a, b) = plt.subplots(2, 1, figsize=(10, 6), sharex=True, height_ratios=[3, 2])
    a.bar([i for i, x in zip(n, t) if x is not None], [x for x in t if x is not None], color=BLUE)
    # sem telemetria: barra ate ao topo, a vermelho
    a.bar([i for i, x in zip(n, t) if x is None], [top] * sum(x is None for x in t), color=RED,
          label="sem telemetria no tempo limite")
    a.set_yscale("log")
    a.set_ylabel("tempo ate a 1.a mensagem (s)")
    a.set_title(args.title or "Arranque a frio: tempo ate a primeira mensagem MQTT, por ciclo", color=INK, loc="left")
    if any(x is None for x in t):
        a.legend(frameon=False)
    style(a)
    b.bar(n, cur, color=GREY)
    b.set_ylim(min(cur) - 5, max(cur) + 3)
    b.set_ylabel("corrente media\ndo 1.o minuto (mA)")
    b.set_xlabel("ciclo")
    b.set_xticks(n)
    style(b)
    fig.tight_layout()
    fig.savefig(args.out, dpi=110)


def plot_endurance(args):
    cur = list(csv.DictReader(open(os.path.join(args.dir, "fase3_corrente_por_minuto.csv"), encoding="utf-8")))
    msg = list(csv.DictReader(open(os.path.join(args.dir, "fase3_mensagens.csv"), encoding="utf-8")))
    t0 = float(msg[0]["hora_unix"])
    tm = [(float(m["hora_unix"]) - t0) / 3600.0 for m in msg]
    seq = [int(m["seq"]) - int(msg[0]["seq"]) for m in msg]
    tc = [i / 60.0 for i in range(len(cur))]

    fig, (a, b, c) = plt.subplots(3, 1, figsize=(10, 7.5), sharex=True)
    a.plot(tc, [float(r["corrente_media_mA"]) for r in cur], color=RED, linewidth=1)
    a.set_ylabel("corrente media\npor minuto (mA)")
    a.set_title(args.title or "Resistencia: corrente, amostras recebidas e leituras do sensor", color=INK, loc="left")
    style(a)
    b.plot(tm, seq, color=BLUE, linewidth=1.5, label="seq recebido no broker (desde o inicio)")
    b.plot(tm, [x * 60.0 for x in tm], color=GREY, linewidth=0.8, linestyle="--", label="uma amostra por minuto")
    b.set_ylabel("amostras")
    b.legend(frameon=False)
    style(b)
    c.plot(tm, [float(m["temperature_c"]) for m in msg], color=RED, linewidth=1, label="temperatura (C)")
    c.set_ylabel("temperatura (C)", color=RED)
    c2 = c.twinx()
    c2.plot(tm, [float(m["humidity_pct"]) for m in msg], color=BLUE, linewidth=1)
    c2.set_ylabel("humidade (%)", color=BLUE)
    c2.spines["top"].set_visible(False)
    c.set_xlabel("horas desde o inicio")
    style(c)
    fig.tight_layout()
    fig.savefig(args.out, dpi=110)


def plot_consumption(args):
    ref = json.load(open(args.ref, encoding="utf-8"))
    new = json.load(open(args.new, encoding="utf-8"))

    def parts(a):
        base = a["mediana_mA"]
        sample = a["contributo_das_amostras_para_a_media_mA"]
        return base, a["media_mA"] - base - sample, sample

    names = ["referencia", "v2 preliminar"]
    vals = [parts(ref), parts(new)]
    fig, ax = plt.subplots(figsize=(9, 4))
    left = [0.0, 0.0]
    for k, (label, color) in enumerate([("base (repouso)", GREY), ("radio acima da base", BLUE), ("amostra de 60 em 60 s", RED)]):
        w = [v[k] for v in vals]
        ax.barh(names, w, left=left, color=color, label=label)
        left = [l + x for l, x in zip(left, w)]
    for y, total in enumerate(left):
        ax.text(total + 1, y, f"{total:.2f} mA", va="center", color=INK)
    ax.axvline(TARGET_MA, color=INK, linestyle="--", linewidth=1)
    ax.text(TARGET_MA + 1, 1.45, f"meta {TARGET_MA:.2f} mA", color=INK)
    ax.set_xlim(0, max(left) + 14)
    ax.set_xlabel("corrente media em 30 min (mA)")
    ax.set_title(args.title or "RNF8: de onde vem a corrente media", color=INK, loc="left")
    ax.legend(frameon=False, loc="lower right", ncol=3, bbox_to_anchor=(1.0, -0.38))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(args.out, dpi=110)


def plot_trace(args):
    """Um ou dois tracos de arranque. Com --t0/--t1 mostra so essa janela, a 1 ms por ponto."""
    zoom = args.t1 > 0
    step = 10 if zoom else 100         # amostras de 0,1 ms por ponto
    fig, ax = plt.subplots(figsize=(10, 4))
    for path, label, color in ((args.npz, args.label, RED), (args.npz2, args.label2, BLUE)):
        if not path:
            continue
        d = np.load(path)
        mean = d["media_dmA"] / 10.0
        peak = d["maximo_dmA"] / 10.0
        a = int(args.t0 * 10000)
        b = int(args.t1 * 10000) if zoom else len(mean)
        k = ((b - a) // step) * step
        m = mean[a:a + k].reshape(-1, step)
        pk = peak[a:a + k].reshape(-1, step)
        tt = args.t0 + np.arange(len(m)) * step / 10000.0
        ax.fill_between(tt, m.min(axis=1), pk.max(axis=1), color=color, alpha=0.25, linewidth=0)
        ax.plot(tt, m.mean(axis=1), color=color, linewidth=0.9, label=label or os.path.basename(path))
    ax.set_xlabel("segundos desde que a saida ligou")
    ax.set_ylabel("corrente (mA)")
    ax.set_title(args.title or os.path.basename(args.npz), color=INK, loc="left")
    ax.legend(frameon=False, title="linha: media; mancha: minimo e maximo")
    style(ax)
    fig.tight_layout()
    fig.savefig(args.out, dpi=110)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["arranques", "resistencia", "consumo", "traco"])
    p.add_argument("--csv")
    p.add_argument("--dir")
    p.add_argument("--ref")
    p.add_argument("--new")
    p.add_argument("--npz")
    p.add_argument("--npz2")
    p.add_argument("--label", default="")
    p.add_argument("--label2", default="")
    p.add_argument("--t0", type=float, default=0.0)
    p.add_argument("--t1", type=float, default=0.0)
    p.add_argument("--out", required=True)
    p.add_argument("--title", default="")
    args = p.parse_args()
    {"arranques": plot_boots, "resistencia": plot_endurance, "consumo": plot_consumption, "traco": plot_trace}[args.mode](args)


if __name__ == "__main__":
    main()
