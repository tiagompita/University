import json, sys
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
for r in (rows if len(sys.argv) > 2 else rows[-1:]):
    print(r.get("fim"), r["nome"], "| %s mA | dormir %s%% acordado %s%% radio %s%% | msgs %s seq_ok %s reinicios %s | cfg %s ble %s rf17 %s | VALIDA %s" % (
        r.get("media_mA"), r.get("pct_dormir"), r.get("pct_acordado"), r.get("pct_radio"), r.get("mensagens"), r.get("seq_ok"), r.get("reinicios"),
        r.get("config_set"), r.get("ble"), r.get("rf17"), r.get("valida")))
    if len(sys.argv) <= 2:
        print("   por minuto", r.get("por_minuto")); print("  ", r.get("rf17_txt", r.get("erro", "")))
