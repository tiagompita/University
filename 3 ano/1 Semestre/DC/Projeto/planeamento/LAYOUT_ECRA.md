# Layout do ecrã EcoNode (guardado a 03/12/2026)

Fonte: maquete interativa https://claude.ai/artifact/U7WRKSfCRVfzyub8GDKrMe (versão 1796341713-ed6c). Este ficheiro é a referência; se a maquete mudar, atualizar aqui.

**Implementar já (EXTRAS #13):** ecrã de arranque, zona fixa, página 1, página 2 e o BOOT (1 → 2 → 1).
**Ainda não:** página ⚙ e definições 1–4 (EXTRAS #14, depois do RF7′), ecrã de emparelhamento (RF9′), bateria (RF19, ver EXTRAS #15). Itens sem fonte de dados mostram "--".

```
LAYOUT DO ECRÃ ECONODE (160x80, fonte 5x7, avanço 6 px, linha 8 px), gerado na maquete
Linhas separadoras COLOR_GREY de 1 px em y=11 e y=68. Barra de cima: y 0..10. Barra de baixo: y 69..79. Área do meio: y 12..67.
As barras ficam visíveis em todos os ecrãs exceto no de arranque (RF18: pendentes a todo o momento, também no emparelhamento e nas definições).
Regras de formato: valores com padding ao comprimento do pior caso; pendentes > 9999 mostram "9999+"; o seq mostrado é seq % 10000000 (só no ecrã, o seq real nunca recomeça).
BOOT (GPIO9): páginas 1 → 2 → ⚙ → 1; pressão longa ≥ 1 s reservada (EXTRAS #6). Sem toques durante 30 s volta à página 1.
Botão extra (BTN, GPIO por decidir): só atua na página ⚙ (entra nas definições). Nas definições: BOOT = definição seguinte (1 → 2 → 3 → 4 → 1), ícone ◄►; BTN = valor seguinte da lista, dá a volta no fim, ícone ▲▼. Nas 1 a 3 não há pressões longas. Na 4 "Guardar e sair": BTN grava numa só escrita atómica (caminho do RF7′) e volta à página 1; manter BTN ≥ 1 s sai sem guardar (descarta o rascunho). Sem toques durante 30 s sai sem guardar.
Listas: período 5, 10, 30, 60, 300, 3600 s (omissão 5); voltar à pág. 1 10 s, 30 s, 60 s, nunca (omissão 30 s); provisionar BLE Nao/Sim.

ECRÃ DE ARRANQUE (ecrã inteiro, ~3 s):
- Arranque: EcoNode: x=38 y=2 escala 2 COLOR_CYAN (0x07FF), "EcoNode" (84x16 px)
- Arranque: rótulo NODE: x=3 y=22 escala 1 COLOR_GREEN (0x07E0), "NODE" (24x8 px)
- Arranque: node_id: x=33 y=22 escala 1 COLOR_WHITE (0xFFFF), "1019 (0x03FB)" (78x8 px)
- Arranque: rótulo UUID: x=3 y=36 escala 1 COLOR_BLUE (0x001F), "UUID" (24x8 px)
- Arranque: UUID linha 1: x=3 y=46 escala 1 COLOR_WHITE, "E0C0 DE00-0000-4000-" (120x8 px)
- Arranque: UUID linha 2: x=3 y=56 escala 1 COLOR_WHITE, "8000-0000 0000 03FB" (114x8 px)
- Arranque: versão: x=132 y=69 escala 1 COLOR_WHITE, "v2.0" (24x8 px)

ZONA FIXA:
- Estado Wi-Fi (RF2): x=2 y=2 escala 1 COLOR_GREEN, "WiFi" (24x8 px)
- Transporte MQTT/WS/CoAP (RF2, RF13): x=38 y=2 escala 1 COLOR_GREEN, pior caso "CoAPs" (30x8 px)
- Estado BLE (RF2): x=80 y=2 escala 1 COLOR_GREY, "BLE" (18x8 px)
- Estado do cartão (RF4): x=110 y=2 escala 1 COLOR_GREEN, "SD" (12x8 px)
- Bateria (RF19): x=134 y=2 escala 1 COLOR_WHITE, pior caso "100%" (24x8 px)
- Leituras pendentes (RF18): x=2 y=71 escala 1 COLOR_YELLOW (0xFFE0), pior caso "Pend 9999" (54x8 px); mostra a fila em RAM da telemetria, "Pend --" enquanto ela não escrever
- Número de sequência (RF4′): x=71 y=71 escala 1 COLOR_GREY (0x8410), pior caso "#9999999" (48x8 px)
- node_id: x=134 y=71 escala 1 COLOR_WHITE, "1019" (24x8 px)

PÁGINA 1:
- Rótulo TEMP (RF2): x=28 y=17 escala 1 COLOR_CYAN, "TEMP" (24x8 px)
- Rótulo HUM (RF2): x=111 y=17 escala 1 COLOR_CYAN, "HUM" (18x8 px)
- Provisionamento (RF10): x=70 y=17 escala 1 COLOR_LIGHT_BLUE (0x3D5F), "PROV" (24x8 px), vazio fora do modo de provisionamento; cabe entre o TEMP (28–52) e o HUM (111–129)
- Temperatura (RF2): x=4 y=31 escala 2 COLOR_WHITE, pior caso "-40.0C" (72x16 px)
- Humidade (RF2): x=84 y=31 escala 2 COLOR_BLUE, pior caso "100.0%" (72x16 px)
- Hora UTC (RF4′): x=25 y=55 escala 1 COLOR_GREY, "14:32" (30x8 px)
- Data UTC (RF4′): x=90 y=55 escala 1 COLOR_GREY, "03/12/2026" (60x8 px)

PÁGINA 2:
- node_id em hex: x=26 y=16 escala 1 COLOR_WHITE, "Node 1019 (0x03FB)" (108x8 px)
- Período (RF1): x=4 y=26 escala 1 COLOR_CYAN, pior caso "Periodo 3600 s" (84x8 px)
- Esquema do URI (RF13): x=4 y=36 escala 1 COLOR_GREEN, pior caso "Telem coaps://" (84x8 px)
- Endereço IP: x=4 y=46 escala 1 COLOR_CYAN, pior caso "IP 255.255.255.255" (108x8 px)
- Perdas do cartão: x=35 y=56 escala 1 COLOR_WHITE, pior caso "Perdas SD 9999+" (90x8 px); leituras não gravadas no cartão desde o arranque

PÁGINA ⚙ (futuro):
- Ícone GEAR 11x11 em escala 2: x=69 y=15 COLOR_WHITE
- "Definicoes": x=50 y=41 escala 1 COLOR_CYAN
- "BTN: entrar": x=47 y=53 escala 1 COLOR_GREY

DEFINIÇÕES 1–3 (futuro), comuns: cabeçalho "Definicoes n/4" x=38 y=14 GREY; "BOOT" x=4 y=57 GREY + ícone LR x=31 y=57; "BTN" x=124 y=57 GREY + ícone UD x=145 y=57
- Def. 1: "Periodo" x=59 y=25 CYAN; valor escala 2 YELLOW x=44 y=36, pior caso "3600 s"
- Def. 2: "Voltar a pag.1" x=38 y=25 CYAN; valor escala 2 YELLOW x=50 y=36, pior caso "nunca"
- Def. 3: "Provisionar BLE" x=35 y=25 CYAN; valor escala 2 YELLOW x=62 y=36, "Nao"/"Sim"

DEFINIÇÃO 4 (futuro): cabeçalho "Definicoes 4/4" x=38 y=14 GREY; "BOOT" x=4 y=57 + ícone LR x=31 y=57; "Guardar e sair" x=38 y=25 CYAN; "BTN: guardar" x=44 y=37 GREEN; "Manter: sair sem guardar" x=8 y=47 RED (0xF800)

EMPARELHAMENTO (futuro, RF9′, com as barras):
- Ícone BT 7x11 em escala 3: x=23 y=16 COLOR_DKBLUE (0x0010) — confirmar na placa se se vê; alternativa BLUE (0x001F)
- "Emparelhar BLE": x=52 y=17 escala 1 COLOR_CYAN
- Passkey: x=52 y=31 escala 2 COLOR_WHITE, "123456"
- "Confirme no telemovel": x=17 y=53 escala 1 COLOR_GREY

Ícones (bitmap, linha a linha, # = pixel aceso):
BT: ...#... ...##.. #..#.#. .#.#..# ..##.#. ...##.. ..##.#. .#.#..# #..#.#. ...##.. ...#...
LR: ...#.....#... ..##.....##.. .###########. ############# .###########. ..##.....##.. ...#.....#...
UD: ..#........ .###....... #####...... ........... ......##### .......###. ........#..
GEAR: ....###.... .##.###.##. .#########. ..##...##.. ###.....### ###.....### ###.....### ..##...##.. .#########. .##.###.##. ....###....
```
