#!/usr/bin/env python3
"""
Medicao de consumo para o RNF8 (bloco O do TESTES_HW).

Um PPK2 em modo source meter alimenta a placa pelo pino 5V (USB da placa desligado) e
mede a corrente a 100 kHz. Ao mesmo tempo o script subscreve a telemetria no broker do
PC, para saber em que instantes o no publicou e cruzar os picos com o que ele fazia.

Uso (Windows, com o PPK2 numa porta COM e o broker a correr):
  python rnf8_measure.py medir --port COM3 --out <pasta> [--warmup 120] [--duration 1800]
  python rnf8_measure.py analisar --out <pasta> --evid <pasta das evidencias> --label "v1.0 (d0dc0d0)"

Precisa de: pip install ppk2-api numpy pillow, e do mosquitto_sub.

Ficheiros de "medir" (grandes, nao vao para o repo):
  resumo.json        media exata sobre a medicao toda, minimo, maximo, condicoes
  serie_1khz.npy     corrente media por janela de 1 ms, em uA (float32)
  mqtt.csv           instante de cada mensagem de telemetria, em segundos desde o inicio da medicao
  janela_N.npy       2 s a 100 kHz a volta de tres publicacoes, em uA (float32)
"""
import argparse
import collections
import csv
import json
import os
import subprocess
import sys
import threading
import time

import numpy as np
from ppk2_api.ppk2_api import PPK2_API

RATE = 100_000              # amostras por segundo do PPK2
VOUT_MV = 5000              # pino 5V da placa
DECIM = 100                 # 100 amostras -> 1 ponto (1 kHz)
WIN_BEFORE_S = 1.5          # a publicacao chega ao PC depois da leitura do sensor
WIN_AFTER_S = 0.5
RING_S = 4.0
CONNECT_TIMEOUT_S = 180.0


def mqtt_listener(cmd, events, stop):
    """Guarda o instante (relogio monotono do PC) e o texto de cada mensagem recebida."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                            encoding="utf-8", errors="replace")
    try:
        for line in proc.stdout:
            events.append((time.monotonic(), time.time(), line.strip()))
            if stop.is_set():
                break
    finally:
        proc.terminate()


def measure(args):
    os.makedirs(args.out, exist_ok=True)
    events = []
    stop = threading.Event()
    cmd = [args.mosquitto_sub, "-h", args.broker, "-p", str(args.broker_port), "-t", args.topic]
    threading.Thread(target=mqtt_listener, args=(cmd, events, stop), daemon=True).start()

    ppk = PPK2_API(args.port, timeout=1, write_timeout=1)
    # 100 kHz sao 400 kB/s: com o buffer de omissao do Windows perdem-se amostras
    if hasattr(ppk.ser, "set_buffer_size"):
        ppk.ser.set_buffer_size(rx_size=4 * 1024 * 1024)
    ppk.get_modifiers()
    ppk.set_source_voltage(VOUT_MV)
    ppk.use_source_meter()
    ppk.toggle_DUT_power("OFF")
    time.sleep(2.0)
    ppk.start_measuring()
    time.sleep(0.3)
    ppk.ser.reset_input_buffer()
    ppk.toggle_DUT_power("ON")
    t_on = time.monotonic()
    print("placa ligada; a espera da primeira mensagem de telemetria...", flush=True)

    index = 0               # amostras lidas desde que a placa ligou
    offset = None           # relogio do PC menos o tempo das amostras, o menor visto
    state = "ligar"         # ligar -> aquecer -> medir -> fim
    t_connected = None
    m_start_index = None
    total = 0.0
    count = 0
    vmin = float("inf")
    vmax = float("-inf")
    carry = np.empty(0, dtype=np.float32)
    series = []
    ring = collections.deque()      # (indice do primeiro, array) dos ultimos RING_S
    ring_len = 0
    pending_windows = []            # (indice final, numero da mensagem)
    windows_done = 0
    seen_events = 0
    measured_msgs = []
    next_report = 300.0

    while state != "fim":
        data = ppk.ser.read(ppk.ser.in_waiting or 1)
        if not data:
            continue
        samples, _digital = ppk.get_samples(data)
        if not samples:
            continue
        chunk = np.asarray(samples, dtype=np.float32)
        first = index
        index += len(chunk)
        now = time.monotonic()
        d = now - index / RATE
        if offset is None or d < offset:
            offset = d

        if state == "ligar":
            if events:
                t_connected = events[0][0]
                seen_events = len(events)
                state = "aquecer"
                print(f"telemetria a chegar {t_connected - t_on:.1f} s depois de ligar; aquecimento de {args.warmup:.0f} s", flush=True)
            elif now - t_on > args.connect_timeout:
                ppk.toggle_DUT_power("OFF")
                ppk.stop_measuring()
                sys.exit("nenhuma mensagem de telemetria: ver o broker, a rede e o config.json")
            continue

        if state == "aquecer":
            if now - t_connected >= args.warmup:
                state = "medir"
                m_start_index = index
                seen_events = len(events)
                print(f"medicao de {args.duration:.0f} s a comecar", flush=True)
            continue

        # ---- medir ----
        total += float(chunk.sum(dtype=np.float64))
        count += len(chunk)
        vmin = min(vmin, float(chunk.min()))
        vmax = max(vmax, float(chunk.max()))

        buf = np.concatenate((carry, chunk)) if len(carry) else chunk
        n = (len(buf) // DECIM) * DECIM
        if n:
            series.append(buf[:n].reshape(-1, DECIM).mean(axis=1))
        carry = buf[n:]

        ring.append((first, chunk))
        ring_len += len(chunk)
        while ring_len - len(ring[0][1]) > RING_S * RATE:
            ring_len -= len(ring.popleft()[1])

        # mensagens novas: guarda o instante e marca tres delas para uma janela a 100 kHz
        while seen_events < len(events):
            mono, wall, text = events[seen_events]
            seen_events += 1
            msg_index = (mono - offset) * RATE
            n_msg = len(measured_msgs) + 1
            measured_msgs.append(((msg_index - m_start_index) / RATE, wall, text))
            expected = args.duration / 60.0
            if n_msg in (2, max(3, int(expected // 2)), max(4, int(expected) - 2)):
                pending_windows.append((int(msg_index + WIN_AFTER_S * RATE), n_msg))

        for end_index, n_msg in list(pending_windows):
            if index >= end_index:
                start_index = end_index - int((WIN_BEFORE_S + WIN_AFTER_S) * RATE)
                parts = []
                for f0, arr in ring:
                    lo = max(start_index, f0)
                    hi = min(end_index, f0 + len(arr))
                    if hi > lo:
                        parts.append(arr[lo - f0:hi - f0])
                if parts:
                    windows_done += 1
                    np.save(os.path.join(args.out, f"janela_{windows_done}.npy"), np.concatenate(parts))
                    with open(os.path.join(args.out, f"janela_{windows_done}.json"), "w") as f:
                        json.dump({"mensagem": n_msg, "inicio_s": (start_index - m_start_index) / RATE,
                                   "publicacao_s": WIN_BEFORE_S}, f)
                pending_windows.remove((end_index, n_msg))

        elapsed = count / RATE
        if elapsed >= next_report:
            print(f"{elapsed / 60:.0f} min: media {total / count / 1000:.2f} mA, {len(measured_msgs)} mensagens", flush=True)
            next_report += 300.0
        if elapsed >= args.duration:
            state = "fim"

    wall_elapsed = time.monotonic() - (offset + m_start_index / RATE)
    ppk.toggle_DUT_power("OFF")
    ppk.stop_measuring()
    stop.set()

    mean_ua = total / count
    np.save(os.path.join(args.out, "serie_1khz.npy"), np.concatenate(series).astype(np.float32))
    with open(os.path.join(args.out, "mqtt.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t_s_desde_o_inicio", "hora_unix", "mensagem"])
        for t, wall, text in measured_msgs:
            w.writerow([f"{t:.3f}", f"{wall:.3f}", text])
    summary = {
        "media_mA": mean_ua / 1000.0,
        "potencia_media_mW": mean_ua / 1000.0 * VOUT_MV / 1000.0,
        "minimo_mA": vmin / 1000.0,
        "maximo_mA": vmax / 1000.0,
        "tensao_V": VOUT_MV / 1000.0,
        "amostras": count,
        "duracao_pelas_amostras_s": count / RATE,
        "duracao_pelo_relogio_s": wall_elapsed,
        "aquecimento_s": args.warmup,
        "mensagens_mqtt": len(measured_msgs),
        "janelas_100khz": windows_done,
        "meta_v2_20_por_cento_mA": mean_ua / 1000.0 * 0.20,
        "inicio_unix": measured_msgs[0][1] - measured_msgs[0][0] if measured_msgs else None,
    }
    with open(os.path.join(args.out, "resumo.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["medir", "analisar"])
    p.add_argument("--port", default="COM3")
    p.add_argument("--out", required=True)
    p.add_argument("--warmup", type=float, default=120.0)
    p.add_argument("--duration", type=float, default=1800.0)
    p.add_argument("--broker", default="127.0.0.1")
    p.add_argument("--broker-port", type=int, default=1883)
    p.add_argument("--topic", default="econode/1019/telemetry")
    p.add_argument("--mosquitto-sub", default=r"C:\Program Files\mosquitto\mosquitto_sub.exe")
    p.add_argument("--connect-timeout", type=float, default=CONNECT_TIMEOUT_S,
                   help="quanto se espera pela primeira mensagem de telemetria depois de ligar")
    p.add_argument("--evid", default=None)
    p.add_argument("--label", default="")
    args = p.parse_args()
    if args.mode == "medir":
        measure(args)
    else:
        from rnf8_analyze import analyze
        analyze(args)


if __name__ == "__main__":
    main()
