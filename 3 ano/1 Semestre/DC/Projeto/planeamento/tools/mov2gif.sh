#!/usr/bin/env bash
# Converte um video do telemovel (.mov) num GIF sem som e comprimido.
# Uso (Git Bash): bash mov2gif.sh <entrada.mov> <saida.gif> [largura] [fps]
set -e
IN="$1"; OUT="$2"; W="${3:-480}"; FPS="${4:-10}"
# o GIF so tem 256 cores: gera-se primeiro uma paleta propria do video
ffmpeg -v error -y -i "$IN" -an \
  -vf "fps=$FPS,scale=$W:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" \
  -loop 0 "$OUT"
ls -la "$OUT"
