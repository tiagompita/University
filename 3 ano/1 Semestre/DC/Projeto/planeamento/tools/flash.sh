#!/usr/bin/env bash
# Compila e grava o econode. Uso (Ubuntu nativo ou WSL): bash flash.sh [porta]
set -o pipefail
PORT="${1:-/dev/ttyUSB0}"
REPO="$(cd "$(dirname "$0")/../../econode" && pwd)"
# o activate do IDF recusa correr se o $0 nao for uma shell, por isso vai dentro de um bash -c com $0=bash
bash -c '. ~/.espressif/tools/activate_idf_v6.1.sh >/dev/null && idf.py -C "$1" -B ~/econode-build -p "$2" build flash' \
     bash "$REPO" "$PORT" 2>&1 | tail -15
echo "EXIT=$?"
