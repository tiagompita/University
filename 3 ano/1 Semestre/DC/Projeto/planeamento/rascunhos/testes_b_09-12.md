# Testes à mão do merge (09/12), firmware fb39c69 (sdkconfig.defaults, janela ligada)

Ordem pensada para poucas ações físicas. Série a ser capturada o tempo todo (log contínuo),
telemetria em `medicoes/2026-12-08/noite_mqtt.txt`. Cada teste dá um ficheiro filtrado em
`econode/docs/evidences/<RF>/merge-rnf8/` (sem commit).

## Bloco 1 — sem ações físicas (eu, ~30 min)
1. Período: 5 leituras seguidas, `timestamp_ms` a subir 60 000 ms (±100).
2. config/set FORA da janela (`cfgset.py -q 1`, 20 s depois de a janela fechar): o eco chega na
   janela seguinte, com `ok`.
3. RF17: broker parado 3 min (`night_rf17.py`), leituras em atraso entregues por ordem.
4. `ws://` com janela: config/set do URI para ws, leituras por ws, janelas a fechar, config/set por ws.
5. `coap://`: rádio sempre ligado (nenhuma "Janela Wi-Fi fechada"), Observe pelo PC, POST /config.
6. `coaps://`: rádio sempre ligado, entrega com DTLS, POST /config.
7. Volta a `mqtt://`: a janela volta.

## Bloco 2 — telemóvel com o nRF Connect (Tiago, ~10 min)
1. Ligar ao EcoNode-1019 e ler: ESS (temperatura, humidade, notificações), Battery Service 0x180F,
   período e URI. SSID, password e PSK: sem leitura. Capturas de ecrã.
2. Escrever o período `v1|60`: pede a passkey no TFT; aceitar; a escrita passa.
3. RST na placa; voltar a ligar e escrever `v1|60`: não pede passkey (bond guardado).
4. BOOT curto (a luz acende) e BOOT longo 3 s (nada parte, a luz continua a funcionar).

## Bloco 3 — dashboard no PC (Tiago, ~3 min)
1. SSID e password da rede atual, os dois no mesmo pedido: uma só reconexão, eco `ok`.
2. Password errada: `pending`, a janela fica aberta, `reverted` aos 60 s, volta a entregar.

## Bloco 4 — cartão (Tiago, ~4 min)
1. Tirar o cartão com a placa a correr: LED de erro do cartão, leituras em RAM.
2. Voltar a pôr: as leituras em atraso saem por ordem.

## Bloco 5 — provisionamento do zero (Tiago, ~6 min)
1. Desligar, tirar o cartão, ligar: PROV no TFT, LED de provisionamento.
2. No nRF Connect: SSID, password e URI (`v1|...`): sai de provisionamento, liga e envia.
3. Desligar, pôr o cartão, ligar.

## Bloco 6 — hotspot (Tiago; broker no portátil)
1. Pelo dashboard: SSID e password do hotspot e o URI do broker do portátil, no mesmo pedido.
2. Confirmação dentro dos 60 s, leituras no broker do portátil.
3. Volta à rede de casa (dashboard do portátil ou BLE).
