#!/usr/bin/env python3
"""
RF17 sem intervencao: para o broker N segundos, volta a liga-lo e ve se as leituras feitas entretanto
chegam todas, por ordem de seq e sem falhas.

  python night_rf17.py [--down 180] [--collect 200]

Imprime RF17_OK ou RF17_FALHOU com os seq vistos.
"""
import argparse, json, os, re, subprocess, sys, time

MOSQ = r"C:\Program Files\mosquitto"
HERE = os.path.dirname(os.path.abspath(__file__))
BROKER_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "econode", "dashboard"))
TOPIC = "econode/1019/telemetry"


def collect(seconds, want=None):
    p = subprocess.Popen([MOSQ + r"\mosquitto_sub.exe", "-h", "127.0.0.1", "-t", TOPIC], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    out = []
    t0 = time.time()
    import threading
    def rd():
        for line in p.stdout:
            m = re.search(r'"seq":(\d+).*?"boot_id":(\d+)', line)
            if m:
                out.append((time.time(), int(m.group(1)), int(m.group(2))))
    threading.Thread(target=rd, daemon=True).start()
    while time.time() - t0 < seconds and (want is None or len(out) < want):
        time.sleep(0.2)
    p.kill()
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--down", type=int, default=180)
    a.add_argument("--collect", type=int, default=200)
    a = a.parse_args()

    before = collect(130, want=1)
    if not before:
        print("RF17_FALHOU sem telemetria antes de parar o broker"); return 1
    last_seq, boot = before[-1][1], before[-1][2]
    print(time.strftime("%H:%M:%S"), "ultimo seq antes:", last_seq, "boot_id", boot, flush=True)

    subprocess.run(["taskkill", "/F", "/IM", "mosquitto.exe"], capture_output=True)
    t_down = time.time()
    print(time.strftime("%H:%M:%S"), "broker parado", flush=True)
    time.sleep(a.down)
    subprocess.Popen([MOSQ + r"\mosquitto.exe", "-c", "mosquitto.conf"], cwd=BROKER_DIR,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | 0x00000008)
    time.sleep(1.5)
    print(time.strftime("%H:%M:%S"), "broker de volta", flush=True)

    got = collect(a.collect)
    seqs = [s for _, s, _ in got]
    boots = sorted({b for _, _, b in got})
    expected_min = max(2, a.down // 60)
    ok = (len(seqs) >= expected_min and seqs[0] == last_seq + 1 and
          all(y - x == 1 for x, y in zip(seqs, seqs[1:])) and boots == [boot])
    first_delay = (got[0][0] - t_down - a.down) if got else -1
    print(time.strftime("%H:%M:%S"), "RF17_OK" if ok else "RF17_FALHOU", "seq", seqs, "boot_id", boots,
          "primeira chegada %.0f s depois de o broker voltar" % first_delay, flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
