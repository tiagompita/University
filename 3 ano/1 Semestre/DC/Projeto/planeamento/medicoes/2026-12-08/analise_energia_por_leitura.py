"""Energia por leitura a partir das medicoes da sessao B (analise preliminar, 08/12).

Metodo: a hora de chegada de cada amostra ao servidor diz onde procurar; o pulso da leitura
procura-se nos 4,5 s antes e 1 s depois (o relogio das amostras do PPK2 desliza ~1 s em 12 min
em relacao ao do PC, por isso a chegada nao coincide com o pulso). A energia e a corrente acima
da base (media dos 10 s antes e dos 10 s depois, sem o pulso) integrada em 1,5 s a volta do pulso.
"""
import sys, json, csv, re, datetime, numpy as np
D = sys.argv[1] if len(sys.argv) > 1 else "."
def mq(folder):
    with open(folder + "/mqtt.csv", encoding="utf-8") as f:
        return [float(r["t_s_desde_o_inicio"]) for r in csv.DictReader(f)]
def lg(path, r):
    out = []; day = datetime.datetime.fromtimestamp(r["inicio_unix"]).date()
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.search(r"^(\d\d:\d\d:\d\d\.\d+) .*CON 0\.02", line)
        if m:
            t = datetime.datetime.combine(day, datetime.datetime.strptime(m.group(1), "%H:%M:%S.%f").time()).timestamp() - r["inicio_unix"]
            if 0 <= t <= r["duracao_s"]: out.append(t)
    return out
def go(name, folder, arr):
    s = np.load(folder + "/serie_1khz.npy") / 1000.0
    k = np.ones(500) / 500.0
    qs, lag = [], []
    for t in arr:
        a, b = int((t - 4.5) * 1000), int((t + 1.0) * 1000)
        if a < 12000 or b + 12000 > len(s): continue
        sm = np.convolve(s[a:b], k, mode="same")
        c = a + int(np.argmax(sm))
        base = np.concatenate((s[c - 11000:c - 1000], s[c + 1000:c + 11000])).mean()
        qs.append((s[c - 750:c + 750] - base).sum() / 1000.0)
        lag.append(t - c / 1000.0)
    qs = np.array(qs)
    print(f"{name:8s} n={len(qs):2d}  carga extra {qs.mean():5.2f} mC (dp {qs.std():.2f}, erro padrao {qs.std()/np.sqrt(len(qs)):.2f})  energia a 5,0 V {qs.mean()*5:5.1f} mJ  | chegada - pulso: {np.mean(lag):+.2f} s")
go("mqtt://", D + "/B_sessao/B1_mqtt", mq(D + "/B_sessao/B1_mqtt"))
go("ws://", D + "/B_sessao/B2_ws", mq(D + "/B_sessao/B2_ws"))
f = D + "/B_sessao/B3_coap"; go("coap://", f, lg(D + "/servidor_coap.txt", json.load(open(f + "/resumo.json"))))
