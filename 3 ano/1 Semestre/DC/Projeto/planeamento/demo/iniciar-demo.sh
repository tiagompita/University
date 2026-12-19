#!/usr/bin/env bash
# Arranca a demo com a placa: servidor, slides em ecra inteiro no projetor e notas no ecra do portatil.
# Corre num terminal (o atalho do ambiente de trabalho abre um): Ctrl+C para tudo.

cd "$(dirname "$(readlink -f "$0")")" || exit 1
URL=http://localhost:8100
# tudo o que aparece no terminal fica em demo.log, e o que acontece na demo em diario.jsonl (para analisar depois)
: > diario.jsonl
exec > >(tee demo.log) 2>&1
echo "== $(date '+%d/%m %H:%M:%S') iniciar-demo"

pausa() { echo; read -rp "Enter para fechar " _; }

# o mosquitto do sistema ocupa a porta 1883 (o servidor arranca o seu proprio broker)
if systemctl is-active --quiet mosquitto 2>/dev/null; then
    echo "A parar o mosquitto do sistema (pede a password):"
    sudo systemctl stop mosquitto || { pausa; exit 1; }
fi
if ss -ltn | grep -q ':8100 '; then
    echo "A porta 8100 ja esta ocupada: ha outro server.py a correr? Fecha-o primeiro."
    pausa; exit 1
fi

python3 -u server.py --diario diario.jsonl &
SRV=$!
# fechar a janela do terminal tambem conta: o servidor larga o BLE antes de sair
trap 'kill $SRV 2>/dev/null; wait $SRV 2>/dev/null; rm -f .livre' EXIT
trap 'exit' HUP INT TERM
until curl -s "$URL/api/info" >/dev/null 2>&1; do
    kill -0 $SRV 2>/dev/null || { echo "O servidor nao arrancou (ver acima)."; pausa; exit 1; }
    sleep 0.3
done

# ---------------------------------------------------------------- ecras
# "nome largura altura x y primario", um por linha; o do portatil e o eDP/LVDS (ou o primario)
ecras() {
    xrandr --listmonitors 2>/dev/null | sed -n 's/^ *[0-9]*: *\([+*]*\)\([^ ]*\) \([0-9]*\)\/[0-9]*x\([0-9]*\)\/[0-9]*+\([0-9]*\)+\([0-9]*\).*/\2 \3 \4 \5 \6 \1/p'
}
LISTA=$(ecras)
PORTATIL=$(echo "$LISTA" | grep -E '^(eDP|LVDS|DSI)' | head -1)
[ -z "$PORTATIL" ] && PORTATIL=$(echo "$LISTA" | grep '\*' | head -1)
[ -z "$PORTATIL" ] && PORTATIL=$(echo "$LISTA" | head -1)
PROJETOR=$(echo "$LISTA" | grep -vxF "$PORTATIL" | head -1)
read -r _ PW PH PX PY _ <<< "$PORTATIL"
read -r _ JW JH JX JY _ <<< "$PROJETOR"
echo
echo "Ecras: $(echo "$LISTA" | wc -l). Portatil: ${PORTATIL:-?}. Projetor: ${PROJETOR:-nenhum}."

# ---------------------------------------------------------------- browser
# duas janelas de perfis separados (assim cada uma abre no seu ecra); falam pelo servidor
BROWSER=""
for b in google-chrome google-chrome-stable chromium chromium-browser brave-browser microsoft-edge; do
    command -v "$b" >/dev/null && { BROWSER=$b; break; }
done

if [ -n "$BROWSER" ]; then
    case "$(readlink -f "$(command -v "$BROWSER")")" in
        */snap/*) PERFIS="$HOME/snap/$(basename "$BROWSER")/common/econode-demo" ;;
        *) PERFIS="$HOME/.cache/econode-demo" ;;
    esac
    COMUM=(--no-first-run --no-default-browser-check --disable-session-crashed-bubble
           --autoplay-policy=no-user-gesture-required --ozone-platform=x11)
    if [ -n "$PROJETOR" ]; then
        "$BROWSER" "${COMUM[@]}" --user-data-dir="$PERFIS/slides" --window-position="$JX,$JY" \
            --window-size="$JW,$JH" --kiosk "$URL/" >/dev/null 2>&1 &
    else
        echo "So ha um ecra: os slides abrem numa janela normal (liga o projetor e usa Juntar ecras)."
        "$BROWSER" "${COMUM[@]}" --user-data-dir="$PERFIS/slides" --new-window "$URL/" >/dev/null 2>&1 &
    fi
    sleep 2
    "$BROWSER" "${COMUM[@]}" --user-data-dir="$PERFIS/notas" --window-position="${PX:-0},${PY:-0}" \
        --window-size="${PW:-1280},${PH:-800}" --start-maximized --app="$URL/notas.html" >/dev/null 2>&1 &
    echo "Slides no projetor (Alt+F4 fecha) e notas no portatil, com $BROWSER."
    # foco preso: se outra janela ficar com o teclado, devolve-o as notas (L nas notas liberta)
    if command -v xdotool >/dev/null; then
        rm -f .livre
        (
            NOTAS=$(timeout 20 xdotool search --sync --name "EcoNode · notas" 2>/dev/null | head -1)
            SLIDES=$(xdotool search --name "EcoNode · defesa" 2>/dev/null | head -1)
            [ -n "$NOTAS" ] || exit 0
            while kill -0 $SRV 2>/dev/null; do
                A=$(xdotool getactivewindow 2>/dev/null)
                if [ ! -f .livre ] && [ "$A" != "$NOTAS" ] && [ "$A" != "$SLIDES" ]; then
                    xdotool windowactivate "$NOTAS" 2>/dev/null
                fi
                sleep 0.5
            done
        ) &
        echo "Foco preso nas notas (L nas notas liberta, L outra vez prende)."
    else
        echo "Sem xdotool: o foco nao fica preso (sudo apt install xdotool). As notas avisam a vermelho."
    fi
else
    # o Firefox nao deixa escolher o ecra: os slides abrem no principal e passam-se com Super+Shift+seta
    firefox --new-instance --profile "$(mktemp -d)" --kiosk "$URL/" >/dev/null 2>&1 &
    sleep 3
    firefox --new-instance --profile "$(mktemp -d)" "$URL/notas.html" >/dev/null 2>&1 &
    echo "Firefox: passa a janela dos slides para o projetor com Super+Shift+seta."
fi

echo
echo "Servidor a correr. Ctrl+C aqui termina a demo."
wait $SRV
