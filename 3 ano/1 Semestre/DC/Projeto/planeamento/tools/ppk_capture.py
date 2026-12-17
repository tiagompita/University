#!/usr/bin/env python3
"""
Captura de corrente com o PPK2 em source meter (5,0 V no pino 5V, USB da placa desligado).
Guarda o traço bruto reduzido a 1 kHz (media exata de cada ms) e a hora do PC de cada
instante, para cruzar depois com as chegadas ao broker ou ao servidor CoAP.

  python ppk_capture.py --out <pasta> --warmup 120 --duration 600 [--power-cycle] [--power-off]
                        [--meta chave=valor ...]

Por omissao NAO corta a alimentacao: a placa fica ligada antes e depois, para se mudar o
transporte entre medicoes sem a reiniciar. --power-cycle desliga 2 s e volta a ligar no inicio.

Ficheiros:
  resumo.json          media, minimo, maximo, duracao, inicio_unix (hora do PC do 1.o ponto), meta
  serie_1khz.npy       corrente media por ms, em uA (float32)
  serie_1khz.csv.gz    o mesmo em texto: t_s,uA
  mqtt.csv             chegadas de telemetria ao broker durante a medicao (vazio fora do MQTT/WS)

Precisa de: pip install ppk2-api numpy, e do mosquitto_sub.
"""
import argparse
import csv
import gzip
import json
import os
import subprocess
import threading
import time

import numpy as np
from ppk2_api.ppk2_api import PPK2_API

RATE = 100_000
VOUT_MV = 5000
DECIM = 100


def mqtt_listener(cmd, events, stop):
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    except OSError:
        return
    while not stop.is_set():
        line = proc.stdout.readline()
        if not line:
            break
        events.append((time.monotonic(), time.time(), line.strip()))
    proc.terminate()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", default="COM3")
    p.add_argument("--out", required=True)
    p.add_argument("--warmup", type=float, default=120.0)
    p.add_argument("--duration", type=float, default=600.0)
    p.add_argument("--power-cycle", action="store_true")
    p.add_argument("--power-off", action="store_true", help="desliga a placa no fim")
    p.add_argument("--meta", action="append", default=[])
    p.add_argument("--need-mqtt", type=float, default=0.0,
                   help="desiste se nao chegar telemetria ao broker neste tempo depois de ligar (0 = nao verifica)")
    p.add_argument("--broker", default="127.0.0.1")
    p.add_argument("--topic", default="econode/1019/telemetry")
    p.add_argument("--mosquitto-sub", default=r"C:\Program Files\mosquitto\mosquitto_sub.exe")
    a = p.parse_args()

    os.makedirs(a.out, exist_ok=True)
    events = []
    stop = threading.Event()
    cmd = [a.mosquitto_sub, "-h", a.broker, "-t", a.topic]
    threading.Thread(target=mqtt_listener, args=(cmd, events, stop), daemon=True).start()

    ppk = PPK2_API(a.port, timeout=1, write_timeout=1)
    # 100 kHz sao 400 kB/s: com o buffer de omissao do Windows perdem-se amostras
    if hasattr(ppk.ser, "set_buffer_size"):
        ppk.ser.set_buffer_size(rx_size=4 * 1024 * 1024)
    ppk.get_modifiers()
    ppk.set_source_voltage(VOUT_MV)
    ppk.use_source_meter()
    if a.power_cycle:
        ppk.toggle_DUT_power("OFF")
        time.sleep(2.0)
    ppk.start_measuring()
    time.sleep(0.3)
    ppk.ser.reset_input_buffer()
    ppk.toggle_DUT_power("ON")
    t0 = time.monotonic()
    print(f"placa ligada; {a.warmup:.0f} s de estabilizacao e {a.duration:.0f} s de medicao", flush=True)

    index = 0
    offset = None
    m_start = None
    total = 0.0
    count = 0
    vmin, vmax = float("inf"), float("-inf")
    carry = np.empty(0, dtype=np.float32)
    series = []
    next_report = 60.0

    while True:
        data = ppk.ser.read(ppk.ser.in_waiting or 1)
        if not data:
            continue
        samples, _digital = ppk.get_samples(data)
        if not samples:
            continue
        chunk = np.asarray(samples, dtype=np.float32)
        index += len(chunk)
        now = time.monotonic()
        d = now - index / RATE
        if offset is None or d < offset:
            offset = d
        if a.need_mqtt and not events and now - t0 > a.need_mqtt:
            ppk.stop_measuring()
            ppk.toggle_DUT_power("OFF")
            raise SystemExit(f"SEM TELEMETRIA em {a.need_mqtt:.0f} s: o no nao chegou ao broker; medicao abandonada")
        if m_start is None:
            if now - t0 < a.warmup:
                continue
            m_start = index
            print("medicao a comecar", flush=True)
            continue

        total += float(chunk.sum(dtype=np.float64))
        count += len(chunk)
        vmin = min(vmin, float(chunk.min()))
        vmax = max(vmax, float(chunk.max()))
        buf = np.concatenate((carry, chunk)) if len(carry) else chunk
        n = (len(buf) // DECIM) * DECIM
        if n:
            series.append(buf[:n].reshape(-1, DECIM).mean(axis=1))
        carry = buf[n:]

        elapsed = count / RATE
        if elapsed >= next_report:
            print(f"{elapsed / 60:.0f} min: media {total / count / 1000:.2f} mA", flush=True)
            next_report += 60.0
        if elapsed >= a.duration:
            break

    ppk.stop_measuring()
    if a.power_off:
        ppk.toggle_DUT_power("OFF")
    stop.set()

    # hora do PC do primeiro ponto medido
    start_mono = offset + m_start / RATE
    start_unix = time.time() - (time.monotonic() - start_mono)
    serie = np.concatenate(series).astype(np.float32)
    np.save(os.path.join(a.out, "serie_1khz.npy"), serie)
    with gzip.open(os.path.join(a.out, "serie_1khz.csv.gz"), "wt", newline="") as f:
        f.write("t_s,uA\n")
        for i in range(0, len(serie), 100000):
            block = serie[i:i + 100000]
            t = (np.arange(i, i + len(block)) / 1000.0)
            f.write("\n".join(f"{x:.3f},{y:.1f}" for x, y in zip(t, block)) + "\n")
    with open(os.path.join(a.out, "mqtt.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t_s_desde_o_inicio", "hora_unix", "mensagem"])
        for mono, wall, text in events:
            t = mono - start_mono
            if 0 <= t <= a.duration:
                w.writerow([f"{t:.3f}", f"{wall:.3f}", text])
    mean_ua = total / count
    summary = {
        "media_mA": mean_ua / 1000.0,
        "potencia_media_mW": mean_ua / 1000.0 * VOUT_MV / 1000.0,
        "minimo_mA": vmin / 1000.0,
        "maximo_mA": vmax / 1000.0,
        "tensao_V": VOUT_MV / 1000.0,
        "amostras_100khz": count,
        "duracao_s": count / RATE,
        "estabilizacao_s": a.warmup,
        "inicio_unix": start_unix,
        "inicio_local": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(start_unix)),
        "chegadas_mqtt": sum(1 for mono, _, _ in events if 0 <= mono - start_mono <= a.duration),
        "meta": dict(m.split("=", 1) for m in a.meta),
    }
    with open(os.path.join(a.out, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
