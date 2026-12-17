"""RF16 com a poupanca ligada (sessao NR, 08/12 a noite): energia por leitura e corrente de base por transporte.

Metodo (o mesmo da analise da tarde): a hora de chegada de cada leitura ao servidor diz onde procurar o
pulso (4,5 s antes a 1 s depois, por causa do desvio do relogio do PPK2). A energia e a corrente acima da
base local (10 s antes e 10 s depois, sem o pulso) integrada em 1,5 s a volta do pulso. A "base" do
transporte e a media do traco sem os 3 s a volta de cada pulso.
  python analise_rf16_noite.py
"""
import csv, datetime, json, re, numpy as np
S = "NR_sessao"

def load(f):
    r = json.load(open(f"{S}/{f}/resumo.json", encoding="utf-8"))
    s = np.load(f"{S}/{f}/serie_1khz.npy"); s = (s[:, -1] if s.ndim > 1 else s) / 1000.0
    return r, s

def arr_mqtt(f):
    return [float(x["t_s_desde_o_inicio"]) for x in csv.DictReader(open(f"{S}/{f}/mqtt.csv", encoding="utf-8"))]

def arr_coap(r):
    out = []; day = datetime.datetime.fromtimestamp(r["inicio_unix"]).date()
    for line in open("servidor_coap.txt", encoding="utf-8", errors="replace"):
        m = re.search(r"^(\d\d:\d\d:\d\d\.\d+) .*CON 0\.02", line)
        if m:
            t = datetime.datetime.combine(day, datetime.datetime.strptime(m.group(1), "%H:%M:%S.%f").time()).timestamp() - r["inicio_unix"]
            if 0 <= t <= r["duracao_s"]: out.append(t)
    return out

def dtls_events(r, pat):
    out = []; last = None; day = datetime.datetime.fromtimestamp(r["inicio_unix"])
    for line in open("servidor_dtls.txt", encoding="utf-8", errors="replace"):
        m = re.match(r"^Dec 08 (\d\d:\d\d:\d\d\.\d+) ", line)
        if m:
            last = datetime.datetime.combine(day.date(), datetime.datetime.strptime(m.group(1), "%H:%M:%S.%f").time()).timestamp() - r["inicio_unix"]
        if re.search(pat, line) and last is not None and 0 <= last <= r["duracao_s"]:
            out.append(last)
    return out

def go(name, f, arr):
    r, s = load(f)
    k = np.ones(500) / 500.0; qs = []; lag = []; mask = np.ones(len(s), bool)
    for t in arr:
        a, b = int((t - 4.5) * 1000), int((t + 1.0) * 1000)
        if a < 12000 or b + 12000 > len(s): continue
        sm = np.convolve(s[a:b], k, mode="same"); c = a + int(np.argmax(sm))
        base = np.concatenate((s[c - 11000:c - 1000], s[c + 1000:c + 11000])).mean()
        qs.append((s[c - 750:c + 750] - base).sum() / 1000.0); lag.append(t - c / 1000.0)
        mask[max(0, c - 1500):c + 1500] = False
    qs = np.array(qs)
    print(f"{name:8s} media {r['media_mA']:5.2f} mA | base (sem as leituras) {s[mask].mean():5.2f} mA | leituras n={len(qs):2d}: "
          f"{qs.mean():5.2f} mC (dp {qs.std():.2f}, erro padrao {qs.std()/np.sqrt(max(1,len(qs))):.2f}) = {qs.mean()*5:5.1f} mJ a 5,0 V | chegada - pulso {np.mean(lag):+.2f} s")

go("mqtt://", "R1_mqtt", arr_mqtt("R1_mqtt"))
go("ws://", "R2_ws", arr_mqtt("R2_ws"))
r, _ = load("R3_coap"); go("coap://", "R3_coap", arr_coap(r))
r, _ = load("R4_coaps"); go("coaps://", "R4_coaps", dtls_events(r, r"t:CON c:POST"))

# handshake DTLS isolado (R5): do SESSION_NEW ao DTLS_CONNECTED no servidor
r, s = load("R5_handshake_dtls")
new = dtls_events(r, r"COAP_EVENT_SERVER_SESSION_NEW"); con = dtls_events(r, r"COAP_EVENT_DTLS_CONNECTED")
print("handshake: SESSION_NEW aos", [round(x, 2) for x in new], "s; DTLS_CONNECTED aos", [round(x, 2) for x in con], "s")
for t0, t1 in zip(new, con):
    a, b = int((t0 - 1.5) * 1000), int((t1 + 1.0) * 1000)
    base = np.concatenate((s[max(0, a - 8000):a], s[b:b + 8000])).mean()
    q = (s[a:b] - base).sum() / 1000.0
    print(f"  janela de {t0-1.5:.1f} a {t1+1.0:.1f} s: base local {base:.1f} mA, carga extra {q:.2f} mC = {q*5:.1f} mJ a 5,0 V (duracao no servidor {1000*(t1-t0):.0f} ms)")
