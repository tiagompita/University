#!/usr/bin/env bash
# Grava a versao de antes do ADR 0006 (commit 9ec3d03, pai do 10d16f4) para comparar.
# Usa um clone em ~/econode-antes, sem mexer no repo do projeto.
# Uso (no WSL): bash flash_antes.sh [porta]
set -o pipefail
PORT="${1:-/dev/ttyUSB0}"
REPO='/mnt/c/Users/tiago/Documents/University/3 ano/1 Semestre/DC/Projeto/econode'
if [ ! -d ~/econode-antes ]; then
  git clone -q "$REPO" ~/econode-antes || exit 1
fi
git -C ~/econode-antes checkout -q --detach 9ec3d03 || exit 1
git -C ~/econode-antes log --oneline -1
. ~/.espressif/tools/activate_idf_v6.1.sh >/dev/null
idf.py -C ~/econode-antes -B ~/econode-antes-build -p "$PORT" build flash 2>&1 | tail -15
echo "EXIT=$?"
