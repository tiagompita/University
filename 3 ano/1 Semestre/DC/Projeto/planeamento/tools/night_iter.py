#!/usr/bin/env python3
"""
Uma iteracao da fase 2: aplica parametros, mede 1 + 7 min e valida sem intervencao.

  python night_iter.py --nome I03_listen1000 --set '{"listen_ms":1000}' --desc "escuta de 1 s" [--sem-rf17] [--dur 420]

Passos: config/set assinado com {"x": ...} (dentro da janela, se estiver ligada) -> medir -> seq e boot_id
no registo continuo -> config/set de teste dentro da janela -> scan BLE -> broker parado 3 min (RF17).
Resultado numa linha de <sessao>/iteracoes.jsonl e no ecra.
"""
import argparse, json, os, re, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(HERE, "..", "medicoes", "2026-12-08"))
SESS = os.path.join(BASE, os.environ.get("NOITE_SESSAO", "NR_sessao"))
MQTTLOG = os.path.join(BASE, "noite_mqtt.txt")


def run(args, timeout=None):
    r = subprocess.run([sys.executable] + args, capture_output=True, text=True, timeout=timeout)
    return (r.stdout or "") + (r.stderr or "")


def telemetry_between(t0, t1):
    out = []
    with open(MQTTLOG, encoding="utf-8", errors="replace") as f:
        for line in f:
            p = line.split(" ", 3)
            if len(p) < 4 or not p[2].endswith("/telemetry"):
                continue
            try:
                t = float(p[1])
            except ValueError:
                continue
            m = re.search(r'"seq":(\d+).*?"boot_id":(\d+)', p[3])
            if m and t0 <= t <= t1:
                out.append((t, int(m.group(1)), int(m.group(2))))
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--nome", required=True)
    a.add_argument("--set", default="")
    a.add_argument("--desc", default="")
    a.add_argument("--dur", type=int, default=420)
    a.add_argument("--aq", type=int, default=60)
    a.add_argument("--sem-rf17", action="store_true")
    a.add_argument("--estado", default="")
    a.add_argument("--firmware", default="cfbdb0c + sdkconfig.knobs (build ~/janelas-wt-knobs)")
    a.add_argument("--periodo", default="60")
    a.add_argument("--bruto", action="store_true")
    a = a.parse_args()
    res = {"nome": a.nome, "desc": a.desc, "set": a.set, "inicio": time.strftime("%H:%M:%S")}

    if a.set:
        o = run([os.path.join(HERE, "night_set.py"), "--set", json.dumps({"x": json.loads(a.set)})], timeout=700)
        res["aplicar"] = o.strip().split("->")[-1].strip() if "->" in o else "?"
        print("aplicar:", o.strip(), flush=True)
        if res["aplicar"] != "ok":
            res["valida"] = False
            res["erro"] = "parametros nao aplicados"
            json.dump(res, open(os.path.join(SESS, "iteracoes.jsonl"), "a", encoding="utf-8"), ensure_ascii=False); open(os.path.join(SESS, "iteracoes.jsonl"), "a").write("\n")
            print("RESULTADO", json.dumps(res, ensure_ascii=False)); return 1

    meta = {"firmware": a.firmware, "transporte": "mqtt://", "periodo_s": a.periodo,
            "potenciometro": "a meio (luz apagada pela janela de 30 s)", "ble": "a anunciar", "cartao": "sim",
            "montagem": "MN_5V0_com_100uF_no_5V_e_100uF_entre_3V_e_GND, USB desligado",
            "parametros_desta_iteracao": a.set, "estado_acumulado": a.estado, "descricao": a.desc}
    plan = os.path.join(BASE, "planos", "iter_%s.json" % a.nome)
    json.dump([{"medir": {"nome": a.nome, "aquecimento": a.aq, "duracao": a.dur, "bruto": a.bruto, "meta": meta}}], open(plan, "w", encoding="utf-8"), ensure_ascii=False)
    t_start = time.time()
    run([os.path.join(HERE, "ppk_plano.py"), "--dir", SESS, "--plano", plan], timeout=a.aq + a.dur + 120)
    t_end = time.time()
    folder = os.path.join(SESS, a.nome)
    r = json.load(open(os.path.join(folder, "resumo.json"), encoding="utf-8"))
    s = np.load(os.path.join(folder, "serie_1khz.npy")); s = (s[:, -1] if s.ndim > 1 else s) / 1000.0
    res.update({"media_mA": round(r["media_mA"], 2), "pct_dormir": round(100 * float((s < 12).mean()), 1),
                "pct_acordado": round(100 * float(((s >= 12) & (s < 60)).mean()), 1), "pct_radio": round(100 * float((s >= 60).mean()), 1),
                "por_minuto": [round(float(s[i * 60000:(i + 1) * 60000].mean()), 1) for i in range(len(s) // 60000)]})

    tel = telemetry_between(t_start + a.aq, t_end)
    seqs = [x[1] for x in tel]; boots = sorted({x[2] for x in tel})
    res["mensagens"] = len(seqs); res["boot_id"] = boots
    res["seq_ok"] = bool(seqs) and all(y - x == 1 for x, y in zip(seqs, seqs[1:])) and len(seqs) >= a.dur // (int(a.periodo) + 10) - 1
    res["reinicios"] = max(0, len(boots) - 1)

    o = run([os.path.join(HERE, "night_set.py"), "--set", '{"sample_period_s":%s}' % a.periodo, "--tries", "2"], timeout=900)
    res["config_set"] = o.strip().split("->")[-1].strip() if "->" in o else "?"
    # o scan do Windows falha as vezes com anuncios de 1 em 1 s: ate tres tentativas de 15 s
    res["ble"] = False
    for attempt in range(3):
        o = run([os.path.join(HERE, "night_ble.py"), "40"], timeout=90)
        res["ble_txt"] = o.strip()[:80]
        if "BLE_OK" in o:
            res["ble"] = True
            res["ble_tentativas"] = attempt + 1
            break
    if not a.sem_rf17:
        o = run([os.path.join(HERE, "night_rf17.py")], timeout=700)
        res["rf17"] = "RF17_OK" in o
        res["rf17_txt"] = o.strip().split("\n")[-1][:260]
    res["valida"] = bool(res["seq_ok"] and res["reinicios"] == 0 and res["config_set"] == "ok" and res["ble"] and res.get("rf17", True))
    res["fim"] = time.strftime("%H:%M:%S")
    with open(os.path.join(SESS, "iteracoes.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(res, ensure_ascii=False) + "\n")
    print("RESULTADO", json.dumps(res, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
