#!/usr/bin/env python3
"""
Teste de corte de energia na gravacao do config.json (RF7', bloco N do TESTES_HW).

Um PPK2 em modo source meter alimenta a placa pelo pino 5V e le dois GPIO do firmware
de teste (CONFIG_ECONODE_TEST_POWERCUT) na porta logica:
  D0 = "a gravar": a 1 do fopen do config.tmp ate ao fim do rename
  D1 = "fase": troca de nivel em cada passo (fsync, fclose, remove, rename, fim)

Uso (Windows, com o PPK2 numa porta COM):
  python powercut.py calibrar --saves 5 --out <pasta>
  python powercut.py cortar --cycles 50 --out <pasta> [--seed 1019] [--lead-ms 8]

Precisa de: pip install ppk2-api
O USB da placa tem de estar desligado durante os cortes, senao alimenta a placa.
"""
import argparse
import csv
import json
import os
import random
import statistics
import sys
import time

from ppk2_api.ppk2_api import PPK2_API

RATE = 100_000              # amostras por segundo do PPK2
VOUT_MV = 5000              # pino 5V da placa; o regulador da placa faz os 3,3 V
BOOT_IGNORE_S = 1.0         # depois de ligar, os GPIO ainda nao estao configurados
MARKER_TIMEOUT_S = 90.0     # cartao que falha a montagem no arranque so volta ao fim de ~20 s
OFF_S = 1.0                 # tempo desligado entre ciclos
GLITCH = 5                  # amostras seguidas (50 us) para aceitar uma mudanca de nivel
PHASES = ["escrita do tmp", "fsync", "fclose", "remove", "rename", "completa"]


class Stream:
    """Le o PPK2 e entrega as amostras uma a uma, com o indice (tempo = indice / RATE)."""

    def __init__(self, ppk):
        self.ppk = ppk
        self.index = 0
        self.keep = None        # lista de (uA, bits) enquanto se guarda um traco
        self.t0 = time.monotonic()
        # menor diferenca vista entre o relogio do PC e o tempo das amostras: serve para
        # saber a que instante do PC corresponde uma amostra (os dados chegam em blocos)
        self.offset = None
        # estado filtrado de cada entrada: [nivel aceite, amostras seguidas no nivel contrario]
        self.filt = [[0, 0], [0, 0], [0, 0]]

    def _clean(self, ch, raw):
        """
        De 1024 em 1024 amostras o PPK2 entrega uma com as entradas logicas todas trocadas.
        So se aceita uma mudanca de nivel depois de GLITCH amostras seguidas.
        """
        f = self.filt[ch]
        if raw == f[0]:
            f[1] = 0
        else:
            f[1] += 1
            if f[1] >= GLITCH:
                f[0] = raw
                f[1] = 0
        return f[0]

    def lag_ms(self):
        """Quanto o processamento vai atrasado em relacao ao tempo real."""
        return (time.monotonic() - self.t0) * 1000.0 - self.index * 1000.0 / RATE

    def read(self):
        """Devolve as amostras novas como lista de (indice, uA, d0, d1, placa_morta)."""
        # leitura bloqueante: um sleep no Windows dura ate 15 ms e atrasava os cortes
        ser = self.ppk.ser
        data = ser.read(ser.in_waiting or 1)
        if data == b"":
            return []
        samples, digital = self.ppk.get_samples(data)
        out = []
        for ua, bits in zip(samples, digital):
            # D2 nao esta ligado a nada e vai para o traco como referencia: fica a 0
            row = (self.index, ua, self._clean(0, bits & 1), self._clean(1, (bits >> 1) & 1),
                   self._clean(2, (bits >> 2) & 1))
            out.append(row)
            if self.keep is not None:
                self.keep.append(row)
            self.index += 1
        d = time.monotonic() - self.index / RATE
        if self.offset is None or d < self.offset:
            self.offset = d
        return out

    def wall(self, index):
        """Instante do relogio do PC em que a amostra com este indice foi medida."""
        return self.offset + index / RATE


def find_ppk2(port):
    if port:
        return port
    found = PPK2_API.list_devices()
    if len(found) != 1:
        sys.exit(f"PPK2 nao encontrado ou mais do que um: {found}. Indica a porta com --port.")
    dev = found[0]
    return dev[0] if isinstance(dev, (tuple, list)) else dev


def power(ppk, on):
    ppk.toggle_DUT_power("ON" if on else "OFF")


def wait_save(stream, t_on_index):
    """
    Espera por uma gravacao completa (D0 a subir depois de ter estado a 0, e a descer).
    Devolve um dicionario com os tempos, ou None se o marcador nao aparecer.
    """
    ignore_until = t_on_index + int(BOOT_IGNORE_S * RATE)
    deadline = t_on_index + int(MARKER_TIMEOUT_S * RATE)
    low_run = 0
    rise = None
    toggles = []            # indices das trocas do D1 dentro da gravacao
    last_d1 = 0

    while True:
        for idx, _ua, d0, d1, _d2 in stream.read():
            if rise is None:
                if idx < ignore_until:
                    continue
                if d0 == 0:
                    low_run += 1
                elif low_run >= RATE // 100:    # 10 ms a 0 antes de subir: e uma subida a serio
                    rise = idx
                    last_d1 = 0
                else:
                    low_run = 0
                if idx > deadline:
                    return None
                continue
            if d0 == 0:
                return {
                    "lag_ms": stream.lag_ms(), "rise": rise, "fall": idx, "steps": toggles,
                    "busy_ms": (idx - rise) * 1000.0 / RATE, "boot_s": (rise - t_on_index) / RATE,
                }
            if d1 != last_d1:
                toggles.append(idx)
                last_d1 = d1


def cut_cycle(stream, t_on_index, period_s, delay_s, do_cut):
    """
    Um ciclo de corte. O script ve os dados com dezenas de ms de atraso, por isso nao
    consegue cortar dentro da gravacao que acabou de ver: usa a primeira gravacao para
    acertar o relogio e corta na seguinte, que comeca um periodo depois, com o atraso sorteado.
    Depois olha para os dados ate a alimentacao cair e ve em que passo a gravacao ia.
    """
    first = wait_save(stream, t_on_index)
    if first is None:
        return None
    target = stream.wall(first["rise"]) + period_s + delay_s
    cut_cmd_wall = None
    rise = None
    fall = None
    toggles = []
    last_d1 = 0
    d0_prev = 0
    dead = None
    stop_at = None
    off_run = 0

    while True:
        if cut_cmd_wall is None and time.monotonic() >= target:
            do_cut()
            cut_cmd_wall = time.monotonic()
        for idx, ua, d0, d1, _d2 in stream.read():
            if idx <= first["fall"]:
                continue
            # saida do PPK2 aberta: a corrente medida cai para zero durante 2 ms seguidos
            if cut_cmd_wall is not None and dead is None:
                off_run = off_run + 1 if ua < 500.0 else 0
                if off_run >= RATE // 500:
                    dead = idx - off_run
                    # a placa ainda vive uns ms nos condensadores: segue os marcadores mais 30 ms
                    stop_at = dead + (RATE * 30) // 1000
            # fica a ultima gravacao que comecou antes de a placa morrer
            if d0 == 1 and d0_prev == 0:
                rise, fall, toggles, last_d1 = idx, None, [], 0
            elif d0 == 0 and d0_prev == 1 and rise is not None and fall is None:
                fall = idx
            elif d0 == 1 and d1 != last_d1:
                toggles.append(idx)
                last_d1 = d1
            d0_prev = d0
            if stop_at is not None and idx >= stop_at:
                # sem alimentacao as entradas do PPK2 ficam no ultimo nivel, por isso:
                # D0 ainda a 1, ou a 0 com menos de 5 passos feitos = a placa morreu a meio da gravacao;
                # D0 a 0 com os 5 passos = a gravacao acabou antes de a placa morrer
                inside = rise is not None and (fall is None or len(toggles) < 5)
                return {
                    "first": first, "rise": rise, "fall": fall, "dead": dead, "steps": toggles,
                    "inside": inside,
                    "phase": PHASES[min(len(toggles), 5)] if inside else "entre gravacoes (a anterior ficou completa)",
                    "cut_ms": (stream_index_of(stream, cut_cmd_wall) - rise) * 1000.0 / RATE if rise else None,
                    "dead_ms": (dead - rise) * 1000.0 / RATE if rise else None,
                    "boot_s": first["boot_s"], "lag_ms": stream.lag_ms(),
                }
        if cut_cmd_wall is not None and time.monotonic() > cut_cmd_wall + 3.0 and dead is None:
            sys.exit("a corrente nao caiu depois do corte: a saida do PPK2 nao abriu")


def stream_index_of(stream, wall):
    return (wall - stream.offset) * RATE


def save_trace(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t_ms", "corrente_uA", "D0_a_gravar", "D1_fase", "D2_solto"])
        t0 = rows[0][0]
        for idx, ua, d0, d1, off in rows:
            w.writerow([f"{(idx - t0) * 1000.0 / RATE:.2f}", f"{ua:.0f}", d0, d1, off])


def calibrate(ppk, stream, args):
    os.makedirs(args.out, exist_ok=True)
    power(ppk, True)
    t_on = stream.index
    results = []
    rises = []
    for n in range(args.saves):
        r = wait_save(stream, t_on if n == 0 else stream.index - int(BOOT_IGNORE_S * RATE))
        if r is None:
            sys.exit("o marcador D0 nunca subiu: ver as ligacoes e o firmware de teste")
        marks = [r["rise"]] + r["steps"] + [r["fall"]]
        durs = [(b - a) * 1000.0 / RATE for a, b in zip(marks, marks[1:])]
        rises.append(r["rise"])
        results.append({"busy_ms": r["busy_ms"], "steps": len(r["steps"]), "fases_ms": durs})
        print(f"gravacao {n + 1}: {r['busy_ms']:.1f} ms, {len(r['steps'])} passos, fases {[round(d, 1) for d in durs]}, "
              f"atraso do script {r['lag_ms']:.0f} ms" + (f", arranque->gravacao {r['boot_s']:.2f} s" if n == 0 else ""))
    busy = statistics.median(x["busy_ms"] for x in results)
    period = statistics.median((b - a) * 1000.0 / RATE for a, b in zip(rises, rises[1:]))
    full = [x["fases_ms"] for x in results if x["steps"] == 5]
    med = [statistics.median(col) for col in zip(*full)] if full else []
    cal = {"busy_ms": busy, "periodo_ms": period, "fases_ms": med, "nomes": PHASES, "gravacoes": results}
    with open(os.path.join(args.out, "calibracao.json"), "w") as f:
        json.dump(cal, f, indent=2)
    print(f"mediana: {busy:.1f} ms a gravar, uma gravacao a cada {period:.1f} ms; fases {[round(d, 1) for d in med]} ms")
    print("ao sair o PPK2 faz reset e a saida desliga")


def cut(ppk, stream, args):
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "calibracao.json")) as f:
        cal = json.load(f)
    busy_ms = cal["busy_ms"]
    period_s = cal["periodo_ms"] / 1000.0
    rng = random.Random(args.seed)
    trace_cycles = {1, args.cycles // 2, args.cycles}
    rows = []

    power(ppk, False)
    end = time.monotonic() + OFF_S
    while time.monotonic() < end:
        stream.read()
    for n in range(1, args.cycles + 1):
        # o corte e pedido antes do instante pretendido, porque a placa ainda aguenta uns ms
        # nos condensadores; o intervalo cobre a gravacao toda e um pouco de cada lado
        delay_ms = rng.uniform(-args.lead_ms - 0.1 * busy_ms, busy_ms * 1.1 - args.lead_ms)
        if n in trace_cycles:
            stream.keep = []
        power(ppk, True)
        t_on = stream.index
        r = cut_cycle(stream, t_on, period_s, delay_ms / 1000.0, lambda: power(ppk, False))
        if r is None:
            power(ppk, False)
            rows.append([n, f"{delay_ms:.1f}", "", "", "", "sem marcador", ""])
            print(f"ciclo {n}: o marcador nao subiu em {MARKER_TIMEOUT_S:.0f} s")
        else:
            rows.append([n, f"{delay_ms:.1f}",
                         "" if r["cut_ms"] is None else f"{r['cut_ms']:.1f}",
                         "" if r["dead_ms"] is None else f"{r['dead_ms']:.1f}",
                         len(r["steps"]) if r["inside"] else "", r["phase"], f"{r['boot_s']:.2f}"])
            print(f"ciclo {n}: {r['phase']}"
                  + (f" (corte pedido aos {r['cut_ms']:.1f} ms da gravacao, saida aberta aos {r['dead_ms']:.1f} ms)" if r["rise"] else "")
                  + f"; arranque->1.a gravacao {r['boot_s']:.2f} s")
        if stream.keep is not None:
            keep = stream.keep
            stream.keep = None
            if r is not None and r["rise"] is not None:
                lo = r["rise"] - RATE // 50
                hi = r["dead"] + RATE // 25
                save_trace(os.path.join(args.out, f"traco_ciclo_{n:02d}.csv"),
                           [x for x in keep if lo <= x[0] <= hi])
        end = time.monotonic() + OFF_S
        while time.monotonic() < end:
            stream.read()

    with open(os.path.join(args.out, "cortes.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ciclo", "atraso_sorteado_ms", "corte_pedido_ms_desde_o_inicio_da_gravacao",
                    "saida_do_PPK2_aberta_ms_desde_o_inicio_da_gravacao", "passos_feitos",
                    "fase_em_que_caiu", "arranque_ate_1a_gravacao_s"])
        w.writerows(rows)
    # um ultimo arranque, sem corte, para o resultado do ultimo corte ficar no oplog
    power(ppk, True)
    end = time.monotonic() + 6.0
    while time.monotonic() < end:
        stream.read()
    power(ppk, False)
    print("feito; ultimo arranque de 6 s para o resultado do ultimo corte ficar no oplog, saida desligada")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["calibrar", "cortar", "desligar"])
    p.add_argument("--port", default=None)
    p.add_argument("--out", default="powercut_out")
    p.add_argument("--saves", type=int, default=5)
    p.add_argument("--cycles", type=int, default=50)
    p.add_argument("--seed", type=int, default=1019)
    p.add_argument("--lead-ms", type=float, default=8.0,
                   help="quanto antes do instante pretendido se pede o corte (a placa aguenta uns ms)")
    args = p.parse_args()

    ppk = PPK2_API(find_ppk2(args.port), timeout=1, write_timeout=1)
    # 100 kHz sao 400 kB/s: com o buffer de omissao do Windows perdem-se amostras entre leituras
    if hasattr(ppk.ser, "set_buffer_size"):
        ppk.ser.set_buffer_size(rx_size=4 * 1024 * 1024)
    ppk.get_modifiers()
    ppk.use_source_meter()
    ppk.set_source_voltage(VOUT_MV)
    if args.mode == "desligar":
        power(ppk, False)
        return
    ppk.start_measuring()
    stream = Stream(ppk)
    try:
        if args.mode == "calibrar":
            calibrate(ppk, stream, args)
        else:
            cut(ppk, stream, args)
    finally:
        ppk.stop_measuring()


if __name__ == "__main__":
    main()
