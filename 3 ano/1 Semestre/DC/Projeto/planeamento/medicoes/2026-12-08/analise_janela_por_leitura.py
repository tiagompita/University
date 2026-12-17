"""Energia por leitura com a janela do Wi-Fi (fase 2), por transporte.

A D5 (180 s) tem minutos sem leitura nenhuma: a media desses minutos e a base do no com o
radio desligado. Em cada medicao a 60 s, o que passa da base e o custo de uma leitura completa
(sensor, cartao, ligar o Wi-Fi, transporte, envio com confirmacao, escuta de 2 s, desligar).
  python analise_janela_por_leitura.py
"""
import json, numpy as np
def serie(p):
    s = np.load(p + "/serie_1khz.npy"); return (s[:, -1] if s.ndim > 1 else s) / 1000.0
d5 = serie("NG_sessao/D5_final_f3222b5_180s_30min")
mins = np.array([d5[i*60000:(i+1)*60000].mean() for i in range(len(d5)//60000)])
quiet = mins[mins < np.percentile(mins, 60)]
base = float(np.median(quiet))
print("base sem leituras (D5, %d minutos sem janela): %.2f mA" % (len(quiet), base))
for nome, pasta in [("mqtt (D4)", "NG_sessao/D4_final_f3222b5_60s_30min"), ("ws", "NG_sessao/T1_janela_ws"),
                    ("coap", "NG_sessao/T2_janela_coap"), ("coaps", "NG_sessao/T3_janela_coaps")]:
    r = json.load(open(pasta + "/resumo.json", encoding="utf-8"))
    periodo = 65.0   # periodo real medido pelo uptime (os ticks atrasam-se em light sleep)
    extra_mC = (r["media_mA"] - base) * periodo
    print("%-10s media %.2f mA -> por leitura %.0f mC = %.2f J a 5,0 V (periodo real ~%.0f s)" % (nome, r["media_mA"], extra_mC, extra_mC * 5 / 1000, periodo))
