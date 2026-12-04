#!/usr/bin/env bash
# Captura o log serie. Uso (Ubuntu nativo ou WSL): bash cap.sh <segundos> <ficheiro> [--reset]
DIR="$(cd "$(dirname "$0")" && pwd)"
# o activate do IDF recusa correr se o $0 nao for uma shell, por isso vai dentro de um bash -c com $0=bash
bash -c '. ~/.espressif/tools/activate_idf_v6.1.sh >/dev/null && python "$1/capture.py" /dev/ttyUSB0 "${@:2}"' \
     bash "$DIR" "$@"
echo "EXIT=$?"
