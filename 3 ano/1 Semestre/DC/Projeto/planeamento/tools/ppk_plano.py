#!/usr/bin/env python3
"""
Executa um plano de medicoes sobre uma sessao do ppk_session.py ja a correr (placa ligada).
Assim uma serie de medicoes corre de seguida sem ninguem ao pe da placa.

  python ppk_plano.py --dir <pasta da sessao> --plano <plano.json>

O plano e uma lista de passos, executados por ordem:
  {"esperar": 30}
  {"mqtt_set": {"sample_period_s": 60}}             config/set assinado, pelo broker
  {"coap_set": {"telemetry_uri": "mqtt://..."}}     POST /config assinado, pelo servidor CoAP do no
  {"medir": {"nome": "...", "aquecimento": 60, "duracao": 180, "meta": {...}},
   "durante": [{"aos": 10, "coap_set": {...}}, {"aos": 35, "mqtt_set": {...}}]}
  {"parar": true}                                    desliga a placa e acaba a sessao

Cada passo e o seu resultado ficam em <pasta da sessao>/_plano.log, com a hora do PC.
A chave de teste e lida do ficheiro pelo cfgset.py; nunca passa por aqui.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = os.path.join(HERE, "..", "segredos", "hmac_key_teste.txt")
SCRATCH = os.path.join(os.environ.get("TEMP", "."), "econode_req.json")
NODE = "192.168.1.68"


def to_wsl(path):
    path = os.path.abspath(path).replace("\\", "/")
    return "/mnt/" + path[0].lower() + path[2:]


def mask(text):
    return re.sub(r'"wifi_ssid":"[^"]*"', '"wifi_ssid":"<rede>"', text)


def mqtt_set(fields):
    r = subprocess.run([sys.executable, os.path.join(HERE, "cfgset.py"), "--key-file", KEY,
                        "--set", json.dumps(fields), "--wait", "6"], capture_output=True, text=True)
    ecos = re.findall(r'"result":"([a-z_]+)"', r.stdout)
    return "ecos: " + (", ".join(ecos) if ecos else "nenhum")


def coap_set(fields):
    subprocess.run([sys.executable, os.path.join(HERE, "cfgset.py"), "--key-file", KEY,
                    "--set", json.dumps(fields), "--no-send", "--save-cmd", SCRATCH], capture_output=True, text=True)
    cmd = ("stdbuf -oL coap-client-notls -v 6 -B 15 -m post -t 50 -f '%s' coap://%s/config 2>&1"
           % (to_wsl(SCRATCH), NODE))
    r = subprocess.run(["wsl", "-d", "Ubuntu-24.04", "-e", "bash", "-lc", cmd], capture_output=True, text=True)
    m = re.search(r't:ACK c:([0-9.]+).*?"result":"([a-z_]+)"', r.stdout)
    return ("resposta %s %s" % m.groups()) if m else "SEM RESPOSTA do no"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dir", required=True)
    p.add_argument("--plano", required=True)
    a = p.parse_args()
    cmd_path = os.path.join(a.dir, "_cmd.json")
    state_path = os.path.join(a.dir, "_estado.txt")
    log_path = os.path.join(a.dir, "_plano.log")

    def log(text):
        line = time.strftime("%H:%M:%S ") + text
        print(line, flush=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def state():
        try:
            with open(state_path, encoding="utf-8") as f:
                return f.read()
        except OSError:
            return ""

    def do(step):
        if "mqtt_set" in step:
            log("mqtt_set %s -> %s" % (sorted(step["mqtt_set"]), mqtt_set(step["mqtt_set"])))
        if "coap_set" in step:
            log("coap_set %s -> %s" % (sorted(step["coap_set"]), coap_set(step["coap_set"])))

    with open(a.plano, encoding="utf-8") as f:
        plan = json.load(f)
    log("plano com %d passos" % len(plan))
    for step in plan:
        if "esperar" in step:
            log("esperar %s s" % step["esperar"])
            time.sleep(step["esperar"])
        elif "medir" in step:
            job = step["medir"]
            with open(cmd_path, "w", encoding="utf-8") as f:
                json.dump(job, f, ensure_ascii=False)
            log("medir %s (%s + %s s)" % (job["nome"], job.get("aquecimento", 0), job["duracao"]))
            started = None
            pending = sorted(step.get("durante", []), key=lambda d: d["aos"])
            while (job["nome"] + ": FEITA") not in state():
                if started is None and (job["nome"] + ": medicao de") in state():
                    started = time.monotonic()
                if started is not None and pending and time.monotonic() - started >= pending[0]["aos"]:
                    do(pending.pop(0))
                time.sleep(0.5)
            log(state().strip().split("\n")[-1][9:])
        elif "parar" in step:
            with open(cmd_path, "w", encoding="utf-8") as f:
                json.dump({"parar": True}, f)
            log("parar: a placa desliga")
        else:
            do(step)
    log("plano terminado")


if __name__ == "__main__":
    main()
