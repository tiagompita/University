#!/usr/bin/env bash
# Compila e grava o econode. Uso (no WSL): bash flash.sh [porta]
set -o pipefail
PORT="${1:-/dev/ttyUSB0}"
. ~/.espressif/tools/activate_idf_v6.1.sh >/dev/null
idf.py -C '/mnt/c/Users/tiago/Documents/University/3 ano/1 Semestre/DC/Projeto/econode' \
       -B ~/econode-build -p "$PORT" build flash 2>&1 | tail -15
echo "EXIT=$?"
