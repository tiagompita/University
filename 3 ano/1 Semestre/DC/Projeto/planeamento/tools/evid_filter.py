#!/usr/bin/env python3
"""
Prepara um registo para docs/evidences/ e verifica que nenhuma evidencia leva dados da rede.

  python evid_filter.py serie  <entrada> <saida> [--modulos TELEMETRY,CONFIG,...]
  python evid_filter.py texto  <entrada> <saida>
  python evid_filter.py check  <pasta> [--ssid-de <registo serie bruto>] [--segredo <ficheiro>]...

serie: tira as cores ANSI, troca o nome da rede por <ssid> e o endereco do AP por <bssid>,
       deita fora as linhas com a password, e com --modulos fica so com as linhas desses modulos.
texto: para ecos e saidas de clientes; so faz as trocas (o "wifi_ssid" dos ecos passa a <rede>).
check: falha (codigo 1) se encontrar um nome de rede, um BSSID ou um segredo por trocar.
       Mostra so os ficheiros e as contagens, nunca os valores.
"""
import argparse
import os
import re
import sys

ANSI = re.compile(r"\x1b\[[0-9;]*m")
MAC = r"[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}"
CONNECTED = re.compile(r"(wifi:connected with )[^\r\n]*?(, aid = )")
BSSID = re.compile(r"((?:bssid = |trans-BSSID:))" + MAC)
ECHO_SSID = re.compile(r'(\\?"wifi_ssid\\?": ?\\?")[^"\\]*(\\?")')
PASSWORD = re.compile(r"pass(?!key)", re.I)

# o que nao pode sobrar numa evidencia
LEFT = [
    ("nome da rede por trocar", re.compile(r"wifi:connected with (?!<ssid>, )")),
    ("BSSID por trocar", re.compile(r"(?:bssid = |trans-BSSID:)" + MAC)),
    ("wifi_ssid por trocar", re.compile(r'"wifi_ssid\\?": ?\\?"(?!<rede>)[^"\\]')),
]


def mask(line):
    line = CONNECTED.sub(r"\1<ssid>\2", line)
    line = BSSID.sub(r"\1<bssid>", line)
    return ECHO_SSID.sub(r"\1<rede>\2", line)


def convert(src, dst, serial, modules):
    keep = re.compile(r"\b(" + "|".join(map(re.escape, modules)) + r")\b") if modules else None
    with open(src, "rb") as f:
        text = f.read().decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    out = []
    for line in text.split("\n"):
        line = mask(ANSI.sub("", line).rstrip())
        if not line:
            continue
        if serial and (PASSWORD.search(line) or (keep and not keep.search(line))):
            continue
        out.append(line)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    print("%d linhas em %s" % (len(out), dst))


def check(folder, ssid_from, secrets):
    needles = []
    if ssid_from:
        with open(ssid_from, "rb") as f:
            m = re.search(rb"wifi:connected with ([^\r\n]*?), aid = ", f.read())
        if m and m.group(1) != b"<ssid>":
            needles.append(("nome da rede", m.group(1)))
        else:
            print("aviso: nao encontrei o nome da rede em", ssid_from)
    for path in secrets:
        with open(path, "rb") as f:
            value = f.read().strip()
        if value:
            needles.append(("segredo de " + os.path.basename(path), value))

    bad = 0
    for root, _, files in os.walk(folder):
        for name in files:
            path = os.path.join(root, name)
            with open(path, "rb") as f:
                data = f.read()
            text = data.decode("utf-8", errors="replace")
            found = ["%s (%d)" % (what, len(rx.findall(text))) for what, rx in LEFT if rx.search(text)]
            found += ["%s (%d)" % (what, data.count(v)) for what, v in needles if v in data]
            if found:
                bad += 1
                print("FALHA %s: %s" % (path, ", ".join(found)))
    print("check: %d ficheiros com problemas em %s" % (bad, folder))
    return 1 if bad else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="mode", required=True)
    for mode in ("serie", "texto"):
        a = sub.add_parser(mode)
        a.add_argument("entrada")
        a.add_argument("saida")
        if mode == "serie":
            a.add_argument("--modulos", default="")
    c = sub.add_parser("check")
    c.add_argument("pasta")
    c.add_argument("--ssid-de")
    c.add_argument("--segredo", action="append", default=[])
    args = p.parse_args()

    if args.mode == "check":
        sys.exit(check(args.pasta, args.ssid_de, args.segredo))
    modules = [m for m in getattr(args, "modulos", "").split(",") if m]
    convert(args.entrada, args.saida, args.mode == "serie", modules)


if __name__ == "__main__":
    main()
