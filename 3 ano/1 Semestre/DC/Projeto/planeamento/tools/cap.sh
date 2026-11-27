#!/usr/bin/env bash
# Captura o log serie. Uso (no WSL): bash cap.sh <segundos> <ficheiro> [--reset]
. ~/.espressif/tools/activate_idf_v6.1.sh >/dev/null
DIR="$(cd "$(dirname "$0")" && pwd)"
python "$DIR/capture.py" /dev/ttyUSB0 "$1" "$2" "${@:3}"
echo "EXIT=$?"
