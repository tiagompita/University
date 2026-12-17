#!/usr/bin/env python3
"""Registo continuo da telemetria e dos ecos (hora do PC), que sobrevive a paragens do broker.
  python night_mqttlog.py <ficheiro>     (o nome da rede nos ecos e trocado por <rede>)"""
import re, subprocess, sys, time

MOSQ = r"C:\Program Files\mosquitto\mosquitto_sub.exe"
out = sys.argv[1]
while True:
    p = subprocess.Popen([MOSQ, "-h", "127.0.0.1", "-v", "-t", "econode/1019/#"], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    for line in p.stdout:
        line = re.sub(r'"wifi_ssid":"[^"]*"', '"wifi_ssid":"<rede>"', line.strip())
        if "config/set" in line.split(" ", 1)[0]:
            line = line.split(" ", 1)[0] + " (pedido assinado)"
        with open(out, "a", encoding="utf-8") as f:
            f.write("%s %.3f %s\n" % (time.strftime("%H:%M:%S"), time.time(), line))
    with open(out, "a", encoding="utf-8") as f:
        f.write("%s %.3f # ligacao ao broker perdida\n" % (time.strftime("%H:%M:%S"), time.time()))
    time.sleep(1.0)
