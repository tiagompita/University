#!/usr/bin/env python3
"""
Arranques a frio a varias tensoes do PPK2, para ver se o brownout do arranque do
radio depende da tensao de alimentacao.

  python vsweep.py --port COM3 --out logs/s8_Q_reset/tensoes [--mv 4800 5000 5200] [--rounds 10]

As tensoes vao intercaladas (4,8 / 5,0 / 5,2 / 4,8 / ...), para uma condicao que mude
devagar nao cair toda na mesma tensao. Em cada arranque guarda o traco dos primeiros
10 s e conta as calibracoes do radio: uma = arrancou bem, varias = ciclo de reinicios.
"""
import argparse
import csv
import os
import time

import numpy as np

import night_test as nt


def count_rf_cal(raw_ua):
    """Numero de patamares de calibracao do radio: media acima de 220 mA durante 30 ms."""
    k = (len(raw_ua) // 1000) * 1000
    m = raw_ua[:k].reshape(-1, 1000).mean(axis=1) / 1000.0      # mA, 10 ms por ponto
    hot = m > 220.0
    n = 0
    run = 0
    for h in hot:
        run = run + 1 if h else 0
        if run == 3:
            n += 1
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--mv", type=int, nargs="+", default=[4800, 5000, 5200])
    p.add_argument("--rounds", type=int, default=10)
    p.add_argument("--on-s", type=float, default=20.0)
    p.add_argument("--off-s", type=float, default=10.0)
    args = p.parse_args()

    nt.keep_awake()
    os.makedirs(args.out, exist_ok=True)
    logf = os.path.join(args.out, "tensoes.log")
    path = os.path.join(args.out, "tensoes.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["arranque", "hora", "tensao_mV", "calibracoes_do_radio_em_10s", "resultado",
                                "corrente_media_10s_mA", "corrente_media_1.0_a_1.3s_mA"])
    ppk = nt.Ppk(args.port)
    n = 0
    for r in range(args.rounds):
        for mv in args.mv:
            n += 1
            ppk.power(False)
            ppk.api.set_source_voltage(mv)
            ppk.idle(args.off_s)
            ppk.power(True)
            t_on = time.monotonic()
            hour = nt.now_str()
            boot = []
            while time.monotonic() - t_on < args.on_s:
                chunk = ppk.read()
                if len(chunk):
                    boot.append(chunk)
            raw = np.concatenate(boot)[: int(nt.BOOT_TRACE_S * nt.RATE)]
            nt.save_boot_trace(os.path.join(args.out, f"arranque_{n:02d}_{mv}mV.npz"), boot)
            cal = count_rf_cal(raw)
            result = "bom" if cal == 1 else ("ciclo de reinicios" if cal > 1 else "sem radio")
            after = raw[100_000:130_000].mean() / 1000.0
            with open(path, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([n, hour, mv, cal, result, f"{raw.mean() / 1000.0:.1f}", f"{after:.1f}"])
            nt.log(logf, f"arranque {n}: {mv} mV, {cal} calibracoes do radio em 10 s, {result}, "
                         f"{after:.0f} mA entre 1,0 e 1,3 s")
    ppk.power(False)
    ppk.api.set_source_voltage(nt.VOUT_MV)
    nt.log(logf, "fim")


if __name__ == "__main__":
    main()
