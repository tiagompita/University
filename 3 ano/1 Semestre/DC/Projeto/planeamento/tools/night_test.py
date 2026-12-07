#!/usr/bin/env python3
"""
Teste longo sem supervisao (bloco P do TESTES_HW), com o PPK2 em modo source meter a 5,0 V
no pino 5V da placa e o USB da placa desligado.

  fase1   arranques a frio: desliga a saida, liga, mede o tempo ate a primeira mensagem MQTT
  fase3   resistencia: placa sempre ligada, regista todas as mensagens e um resumo por hora
  tudo    supervisor: fase 1, fase 2 (rnf8_measure.py medir) e fase 3, cada uma num processo;
          se uma fase morrer tenta-a mais uma vez, regista e passa a seguinte

Uso (Windows, com o PPK2 numa porta COM e o broker a correr):
  python night_test.py tudo --port COM3 --out <pasta>
A fase 3 corre ate existir o ficheiro PARAR na pasta de saida, ou ate --max-hours.

Precisa de: pip install ppk2-api numpy, e do mosquitto_sub.
"""
import argparse
import csv
import ctypes
import datetime
import json
import os
import subprocess
import sys
import threading
import time

import numpy as np
from ppk2_api.ppk2_api import PPK2_API

RATE = 100_000
VOUT_MV = 5000
HERE = os.path.dirname(os.path.abspath(__file__))


def keep_awake():
    """Impede o Windows de suspender enquanto o processo viver (nao mexe nas definicoes)."""
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    except Exception:
        pass


def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(path, text):
    line = f"{now_str()}  {text}"
    print(line, flush=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


class Mqtt:
    """mosquitto_sub num processo a parte; cada mensagem fica com a hora de chegada."""

    def __init__(self, args):
        self.events = []
        self.cmd = [args.mosquitto_sub, "-h", args.broker, "-p", str(args.broker_port), "-t", args.topic]
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            try:
                proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                        text=True, encoding="utf-8", errors="replace")
                for line in proc.stdout:
                    try:
                        msg = json.loads(line)
                    except ValueError:
                        msg = {}
                    self.events.append((time.monotonic(), time.time(), msg))
            except Exception:
                pass
            # o mosquitto_sub so sai se o broker cair: volta a tentar
            time.sleep(5.0)


class Ppk:
    def __init__(self, port):
        self.api = PPK2_API(port, timeout=1, write_timeout=1)
        if hasattr(self.api.ser, "set_buffer_size"):
            self.api.ser.set_buffer_size(rx_size=4 * 1024 * 1024)
        self.api.get_modifiers()
        self.api.set_source_voltage(VOUT_MV)
        self.api.use_source_meter()
        self.api.toggle_DUT_power("OFF")
        self.api.start_measuring()
        time.sleep(0.3)
        self.api.ser.reset_input_buffer()

    def power(self, on):
        self.api.toggle_DUT_power("ON" if on else "OFF")

    def read(self):
        """Amostras novas em uA (pode vir vazio)."""
        ser = self.api.ser
        data = ser.read(ser.in_waiting or 1)
        if not data:
            return np.empty(0, dtype=np.float32)
        samples, _ = self.api.get_samples(data)
        return np.asarray(samples, dtype=np.float32)

    def idle(self, seconds):
        """Deixa passar tempo sem parar de ler, para o buffer da porta nao encher."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.read()


# ------------------------------------------------------------------ fase 1

BOOT_TRACE_S = 10.0


def save_boot_trace(path, chunks):
    """Guarda o arranque reduzido a 10 kHz: media e maximo de cada 0,1 ms, em decimas de mA."""
    if not chunks:
        return
    raw = np.concatenate(chunks)[: int(BOOT_TRACE_S * 100_000)]
    k = (len(raw) // 10) * 10
    b = raw[:k].reshape(-1, 10) / 100.0
    np.savez_compressed(path, media_dmA=np.clip(b.mean(axis=1), 0, 32767).astype(np.int16),
                        maximo_dmA=np.clip(b.max(axis=1), 0, 32767).astype(np.int16))

def phase1(args):
    keep_awake()
    os.makedirs(args.out, exist_ok=True)
    logf = os.path.join(args.out, "fase1.log")
    path = os.path.join(args.out, "fase1_arranques.csv")
    done = 0
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            done = max(0, sum(1 for _ in f) - 1)
    else:
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["ciclo", "hora", "t_primeira_mensagem_s", "primeiro_seq", "sensor_status_da_primeira",
                                    "pending_da_primeira", "timestamp_ms_da_primeira", "corrente_media_1o_minuto_mA", "mensagens_no_ciclo",
                                    "seqs", "nota"])
    mqtt = Mqtt(args)
    ppk = Ppk(args.port)
    log(logf, f"fase 1: a comecar no ciclo {done + 1} de {args.cycles}")
    for n in range(done + 1, args.cycles + 1):
        ppk.power(False)
        ppk.idle(args.off_s)
        first_event = len(mqtt.events)
        ppk.power(True)
        t_on = time.monotonic()
        hour = now_str()
        total = 0.0
        count = 0
        first = None
        boot = []           # os primeiros BOOT_TRACE_S a 100 kHz, para ver o arranque do radio
        boot_len = 0
        while True:
            chunk = ppk.read()
            el = time.monotonic() - t_on
            if boot_len < int(BOOT_TRACE_S * 100_000) and len(chunk):
                boot.append(chunk)
                boot_len += len(chunk)
            if el <= 60.0 and len(chunk):
                total += float(chunk.sum(dtype=np.float64))
                count += len(chunk)
            if first is None and len(mqtt.events) > first_event:
                first = mqtt.events[first_event]
            # liga 3 min; sem telemetria espera ate ao timeout
            if first is not None and el >= args.on_s:
                break
            if first is None and el >= args.timeout_s:
                break
        save_boot_trace(os.path.join(args.out, f"arranque_ciclo_{n:02d}.npz"), boot)
        msgs = mqtt.events[first_event:]
        seqs = [m[2].get("seq") for m in msgs]
        if first is None:
            row = [n, hour, "", "", "", "", "", f"{total / max(count, 1) / 1000:.2f}", 0, "", "sem telemetria"]
            log(logf, f"ciclo {n}: SEM TELEMETRIA em {args.timeout_s:.0f} s")
        else:
            m = first[2]
            t_first = first[0] - t_on
            note = "sensor falhou na primeira" if m.get("sensor_status") else ""
            # num arranque a serio o tempo do no recomeca do zero; se vier maior do que o tempo
            # desde que se ligou a saida, a placa nunca desligou (USB da placa ligado?)
            ts = m.get("timestamp_ms")
            if isinstance(ts, (int, float)) and ts > (t_first + 5.0) * 1000.0:
                note = "A PLACA NAO REINICIOU (timestamp_ms maior do que o tempo desde que se ligou): USB ligado?"
            row = [n, hour, f"{t_first:.2f}", m.get("seq", ""), m.get("sensor_status", ""), m.get("pending", ""),
                   m.get("timestamp_ms", ""), f"{total / max(count, 1) / 1000:.2f}", len(msgs), " ".join(str(s) for s in seqs), note]
            log(logf, f"ciclo {n}: primeira mensagem aos {t_first:.1f} s, seq {m.get('seq')}, timestamp_ms {ts}, "
                      f"sensor_status {m.get('sensor_status')}, media do 1.o minuto {total / max(count, 1) / 1000:.1f} mA, "
                      f"{len(msgs)} mensagens" + (f" -- {note}" if note else ""))
        with open(path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(row)
    ppk.power(False)
    log(logf, "fase 1: fim")


# ------------------------------------------------------------------ fase 3

def phase3(args):
    keep_awake()
    os.makedirs(args.out, exist_ok=True)
    logf = os.path.join(args.out, "fase3.log")
    msg_path = os.path.join(args.out, "fase3_mensagens.csv")
    hour_path = os.path.join(args.out, "fase3_horas.csv")
    min_path = os.path.join(args.out, "fase3_corrente_por_minuto.csv")
    stop_file = os.path.join(args.out, "PARAR")
    for path, head in ((msg_path, ["hora", "hora_unix", "seq", "timestamp_ms", "sensor_status", "pending", "temperature_c", "humidity_pct"]),
                       (hour_path, ["hora_do_fim", "corrente_media_mA", "mensagens", "esperadas", "amostras_em_falta_no_seq",
                                    "reinicios", "pending_maximo", "sensor_em_erro"]),
                       (min_path, ["hora", "corrente_media_mA", "corrente_maxima_mA"])):
        if not os.path.exists(path):
            with open(path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(head)
    mqtt = Mqtt(args)
    ppk = Ppk(args.port)
    ppk.power(True)
    t_start = time.monotonic()
    log(logf, "fase 3: placa ligada, a registar ate existir o ficheiro PARAR")

    seen = 0
    last_seq = None
    last_ts = None
    h_sum, h_n = 0.0, 0
    h_msgs = h_missing = h_restarts = h_sensor = 0
    h_pending = 0
    m_sum, m_n, m_max = 0.0, 0, 0.0
    next_min = t_start + 60.0
    next_hour = t_start + args.hour_s
    while True:
        chunk = ppk.read()
        if len(chunk):
            s = float(chunk.sum(dtype=np.float64))
            h_sum += s
            h_n += len(chunk)
            m_sum += s
            m_n += len(chunk)
            m_max = max(m_max, float(chunk.max()))
        while seen < len(mqtt.events):
            _mono, wall, m = mqtt.events[seen]
            seen += 1
            seq, ts = m.get("seq"), m.get("timestamp_ms")
            with open(msg_path, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([now_str(), f"{wall:.3f}", seq, ts, m.get("sensor_status"), m.get("pending"),
                                        m.get("temperature_c"), m.get("humidity_pct")])
            h_msgs += 1
            h_pending = max(h_pending, m.get("pending") or 0)
            if m.get("sensor_status"):
                h_sensor += 1
            if isinstance(seq, int) and isinstance(last_seq, int):
                # o tempo do no a andar para tras = reinicio (o seq salta ate 99 nesse caso)
                if isinstance(ts, int) and isinstance(last_ts, int) and ts < last_ts:
                    h_restarts += 1
                    log(logf, f"REINICIO do no: seq {last_seq} -> {seq}, timestamp_ms {last_ts} -> {ts}")
                elif seq > last_seq + 1:
                    h_missing += seq - last_seq - 1
                    log(logf, f"salto no seq sem reinicio: {last_seq} -> {seq} ({seq - last_seq - 1} em falta)")
                elif seq <= last_seq:
                    log(logf, f"seq repetido ou fora de ordem: {last_seq} -> {seq}")
            last_seq, last_ts = seq, ts
        t = time.monotonic()
        if t >= next_min:
            with open(min_path, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([now_str(), f"{m_sum / max(m_n, 1) / 1000:.2f}", f"{m_max / 1000:.1f}"])
            m_sum, m_n, m_max = 0.0, 0, 0.0
            next_min += 60.0
        stop = os.path.exists(stop_file) or (t - t_start) > args.max_hours * 3600.0
        if t >= next_hour or stop:
            expected = round((args.hour_s if t >= next_hour else args.hour_s - (next_hour - t)) / args.period_s)
            mean = h_sum / max(h_n, 1) / 1000
            with open(hour_path, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([now_str(), f"{mean:.2f}", h_msgs, expected, h_missing, h_restarts, h_pending, h_sensor])
            log(logf, f"hora: media {mean:.2f} mA, {h_msgs} mensagens de {expected} esperadas, {h_missing} em falta no seq, "
                      f"{h_restarts} reinicios, pending maximo {h_pending}, {h_sensor} com o sensor em erro")
            h_sum, h_n = 0.0, 0
            h_msgs = h_missing = h_restarts = h_sensor = 0
            h_pending = 0
            next_hour += args.hour_s
        if stop:
            break
    log(logf, "fase 3: fim (a placa fica ligada ate o processo sair)")


# ------------------------------------------------------------------ supervisor

def run_phase(logf, name, cmd, retries=1):
    for attempt in range(retries + 1):
        log(logf, f"{name}: a arrancar (tentativa {attempt + 1})")
        try:
            code = subprocess.call(cmd)
        except Exception as e:      # noqa: BLE001
            code = f"excecao {e}"
        log(logf, f"{name}: terminou com {code}")
        if code == 0:
            return True
        # o PPK2 faz reset quando o processo sai: da-lhe tempo para voltar a aparecer
        time.sleep(15.0)
    log(logf, f"{name}: FALHOU depois de {retries + 1} tentativas; passa a fase seguinte")
    return False


def supervisor(args):
    keep_awake()
    os.makedirs(args.out, exist_ok=True)
    logf = os.path.join(args.out, "supervisor.log")
    py = sys.executable
    common = ["--port", args.port, "--broker", args.broker, "--broker-port", str(args.broker_port),
              "--topic", args.topic, "--mosquitto-sub", args.mosquitto_sub]
    me = os.path.abspath(__file__)
    log(logf, "teste da noite: inicio")
    run_phase(logf, "fase 1 (arranques a frio)",
              [py, "-u", me, "fase1", "--out", args.out, "--cycles", str(args.cycles), "--on-s", str(args.on_s),
               "--off-s", str(args.off_s), "--timeout-s", str(args.timeout_s)] + common)
    time.sleep(15.0)
    run_phase(logf, "fase 2 (consumo da v2, protocolo do bloco O)",
              [py, "-u", os.path.join(HERE, "rnf8_measure.py"), "medir", "--out", os.path.join(args.out, "fase2_v2"),
               "--warmup", str(args.warmup), "--duration", str(args.duration), "--connect-timeout", "300"] + common)
    time.sleep(15.0)
    # a fase 3 e a que tem de aguentar ate de manha: tenta-se mais vezes
    run_phase(logf, "fase 3 (resistencia)",
              [py, "-u", me, "fase3", "--out", args.out, "--max-hours", str(args.max_hours),
               "--hour-s", str(args.hour_s), "--period-s", str(args.period_s)] + common, retries=5)
    log(logf, "teste da noite: fim")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["tudo", "fase1", "fase3"])
    p.add_argument("--port", default="COM3")
    p.add_argument("--out", required=True)
    p.add_argument("--broker", default="127.0.0.1")
    p.add_argument("--broker-port", type=int, default=1883)
    p.add_argument("--topic", default="econode/1019/telemetry")
    p.add_argument("--mosquitto-sub", default=r"C:\Program Files\mosquitto\mosquitto_sub.exe")
    p.add_argument("--cycles", type=int, default=30)
    p.add_argument("--off-s", type=float, default=10.0)
    p.add_argument("--on-s", type=float, default=180.0)
    p.add_argument("--timeout-s", type=float, default=300.0)
    p.add_argument("--warmup", type=float, default=120.0)
    p.add_argument("--duration", type=float, default=1800.0)
    p.add_argument("--max-hours", type=float, default=14.0)
    p.add_argument("--hour-s", type=float, default=3600.0)
    p.add_argument("--period-s", type=float, default=60.0)
    args = p.parse_args()
    {"tudo": supervisor, "fase1": phase1, "fase3": phase3}[args.mode](args)


if __name__ == "__main__":
    main()
