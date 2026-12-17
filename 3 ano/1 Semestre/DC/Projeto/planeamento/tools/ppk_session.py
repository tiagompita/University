#!/usr/bin/env python3
"""
Sessao de medicoes com o PPK2 sem desligar a placa entre elas.

A placa liga uma vez e fica ligada enquanto o script correr. Cada medicao e pedida por um
ficheiro de comando na pasta da sessao:

  _cmd.json   {"nome": "B1_mqtt", "aquecimento": 120, "duracao": 600, "meta": {...}}
  _cmd.json   {"parar": true}                      desliga a placa e acaba

O script apaga o _cmd.json quando o le, e escreve _estado.txt com o que esta a fazer.
Cada medicao fica em <pasta da sessao>/<nome>/ com os mesmos ficheiros do ppk_capture.py:
resumo.json, serie_1khz.npy, serie_1khz.csv.gz e mqtt.csv.

  python ppk_session.py --dir <pasta da sessao> [--port COM3]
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


def save(folder, job, series, total, count, vmin, vmax, start_mono, events):
    os.makedirs(folder, exist_ok=True)
    start_unix = time.time() - (time.monotonic() - start_mono)
    serie = np.concatenate(series).astype(np.float32)
    np.save(os.path.join(folder, "serie_1khz.npy"), serie)
    with gzip.open(os.path.join(folder, "serie_1khz.csv.gz"), "wt", newline="") as f:
        f.write("t_s,uA\n")
        for i in range(0, len(serie), 100000):
            block = serie[i:i + 100000]
            t = np.arange(i, i + len(block)) / 1000.0
            f.write("\n".join(f"{x:.3f},{y:.1f}" for x, y in zip(t, block)) + "\n")
    duration = count / RATE
    arrivals = [(mono - start_mono, wall, text) for mono, wall, text in list(events)
                if 0 <= mono - start_mono <= duration]
    with open(os.path.join(folder, "mqtt.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t_s_desde_o_inicio", "hora_unix", "mensagem"])
        for t, wall, text in arrivals:
            w.writerow([f"{t:.3f}", f"{wall:.3f}", text])
    mean_ua = total / count
    summary = {
        "media_mA": mean_ua / 1000.0,
        "potencia_media_mW": mean_ua / 1000.0 * VOUT_MV / 1000.0,
        "minimo_mA": vmin / 1000.0,
        "maximo_mA": vmax / 1000.0,
        "tensao_V": VOUT_MV / 1000.0,
        "amostras_100khz": count,
        "duracao_s": duration,
        "estabilizacao_s": job.get("aquecimento", 0),
        "inicio_unix": start_unix,
        "inicio_local": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(start_unix)),
        "chegadas_mqtt": len(arrivals),
        "meta": job.get("meta", {}),
    }
    with open(os.path.join(folder, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    return summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", default="COM3")
    p.add_argument("--dir", required=True)
    p.add_argument("--broker", default="127.0.0.1")
    p.add_argument("--topic", default="econode/1019/telemetry")
    p.add_argument("--mosquitto-sub", default=r"C:\Program Files\mosquitto\mosquitto_sub.exe")
    a = p.parse_args()

    os.makedirs(a.dir, exist_ok=True)
    cmd_path = os.path.join(a.dir, "_cmd.json")
    state_path = os.path.join(a.dir, "_estado.txt")

    def state(text):
        with open(state_path, "w", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + text + "\n")
        print(time.strftime("%H:%M:%S ") + text, flush=True)

    events = []
    stop = threading.Event()
    sub = [a.mosquitto_sub, "-h", a.broker, "-t", a.topic]
    threading.Thread(target=mqtt_listener, args=(sub, events, stop), daemon=True).start()

    ppk = PPK2_API(a.port, timeout=1, write_timeout=1)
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
    state("placa ligada; a espera de comandos")

    index = 0
    offset = None
    raw_f = None
    job = None          # medicao em curso
    t_job = 0.0
    m_start = None
    total = 0.0
    count = 0
    vmin, vmax = float("inf"), float("-inf")
    carry = np.empty(0, dtype=np.float32)
    series = []
    recent = []         # media dos ultimos segundos, para o _estado
    next_poll = 0.0
    next_report = 0.0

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
        recent.append((now, float(chunk.mean())))
        recent = [r for r in recent if now - r[0] <= 5.0]

        if job is None:
            if now >= next_poll:
                next_poll = now + 0.5
                if os.path.exists(cmd_path):
                    try:
                        with open(cmd_path, encoding="utf-8") as f:
                            new = json.load(f)
                        os.remove(cmd_path)
                    except (OSError, ValueError):
                        continue
                    if new.get("parar"):
                        break
                    job = new
                    t_job = now
                    m_start = None
                    total, count = 0.0, 0
                    vmin, vmax = float("inf"), float("-inf")
                    carry = np.empty(0, dtype=np.float32)
                    series = []
                    state(f"{job['nome']}: aquecimento de {job.get('aquecimento', 0):.0f} s")
            if now >= next_report:
                next_report = now + 10.0
                avg = sum(r[1] for r in recent) / len(recent) / 1000.0
                with open(state_path, "a", encoding="utf-8") as f:
                    f.write(time.strftime("%H:%M:%S ") + f"em espera; ultimos 5 s: {avg:.1f} mA; chegadas MQTT: {len(events)}\n")
            continue

        if m_start is None:
            if now - t_job < job.get("aquecimento", 0):
                continue
            m_start = index
            next_report = 60.0
            raw_f = None
            if job.get("bruto"):
                # traco bruto: uma amostra float32 (uA) por cada 10 us, sem cabecalho
                os.makedirs(os.path.join(a.dir, job["nome"]), exist_ok=True)
                raw_f = open(os.path.join(a.dir, job["nome"], "bruto_100khz_float32_uA.bin"), "wb")
            state(f"{job['nome']}: medicao de {job['duracao']:.0f} s a comecar")
            continue

        total += float(chunk.sum(dtype=np.float64))
        count += len(chunk)
        if raw_f is not None:
            raw_f.write(chunk.tobytes())
        vmin = min(vmin, float(chunk.min()))
        vmax = max(vmax, float(chunk.max()))
        buf = np.concatenate((carry, chunk)) if len(carry) else chunk
        n = (len(buf) // DECIM) * DECIM
        if n:
            series.append(buf[:n].reshape(-1, DECIM).mean(axis=1))
        carry = buf[n:]

        elapsed = count / RATE
        if elapsed >= next_report:
            state(f"{job['nome']}: {elapsed / 60:.0f} min, media {total / count / 1000:.2f} mA")
            next_report += 60.0
        if elapsed >= job["duracao"]:
            summary = save(os.path.join(a.dir, job["nome"]), job, series, total, count, vmin, vmax,
                           offset + m_start / RATE, events)
            state(f"{job['nome']}: FEITA, media {summary['media_mA']:.2f} mA, {summary['chegadas_mqtt']} chegadas MQTT; a espera de comandos")
            if raw_f is not None:
                raw_f.close()
                raw_f = None
            job = None
            next_report = 0.0

    ppk.stop_measuring()
    ppk.toggle_DUT_power("OFF")
    stop.set()
    state("placa desligada; sessao terminada")


if __name__ == "__main__":
    main()
