# NOITE 08/12 → 09/12 (estado corrente; atualizado a cada passo)

Prompt da app: sessão autónoma da noite (RF16, patamar de +8 mA, fase 2 no branch `rnf8-janelas`, D3). O master não muda; nada de push.

## Estado
- 22:26 Passo 0a feito: **MODO B**. Com o USB ligado o PPK2 lê 26,27 mA (D2: 30,60 mA), sem nenhum valor acima de 60 mA nem abaixo de 16 mA: os picos entram pelo díodo do VBUS (D1, 1N5819HW) e o CP2102N deixa de estar suspenso. Medições só com o USB desligado.
- Passo 0b: desenho em `rascunhos/fase2_janelas.md`, à espera do "aprovo".

- 22:28 "Aprovo" do desenho da fase 2. Branch `rnf8-janelas` criado a partir do 890b7aa.
- 22:41 Fase 2 escrita, testada pela série (logs `s8_X_fecho_ppk/N1_*` e `N2_*`) e gravada: commit **cfbdb0c**, build `~/janelas-wt-knobs` com `sdkconfig.defaults;sdkconfig.knobs`. É a ÚNICA gravação da noite.
  - A janela arranca DESLIGADA (`win` a 0). Parâmetros por `config/set` assinado, objeto `"x"`: `win`, `listen_ms`, `li`, `txp`, `fastch`, `adv_ms`, `led_ms`, `bright_ms`, `led_off`, `ps`, `fastip`. Ficam em RAM; um reinício repõe os valores por omissão.
  - Com `win` a 1 um `config/set` só chega dentro da janela: enviar logo a seguir a ver chegar a telemetria.
  - Visto pela série: janela de ~10 s com DHCP e 6 s de escuta; ~4 s com `fastip` e 3 s de escuta; `config/set` dentro da janela respondeu `ok`.
  - Visto: o AP às vezes não responde à autenticação (motivo 2); a nova tentativa passou de 5 s para 0,5 s com a janela ligada.
- O RF16 vai ser medido neste binário com `win` a 0 (não no 890b7aa): não há segunda gravação. Uma medição de controlo compara-o com a D2.
- Placa: período 60 s, `mqtt://192.168.1.207:1883`.

- 22:42 USB desligado. Sessão do PPK2 `medicoes/2026-12-08/NR_sessao` aberta às 22:42 (placa ligada toda a noite; potenciómetro A MEIO; arranque 8763).
- Build de raiz do cfbdb0c: passa nas três configurações (`~/chk-cfbdb0c-2241`).
- 22:44 a correr: N1, controlo com a janela desligada (1 + 7 min).
- Registo contínuo da telemetria: `medicoes/2026-12-08/noite_mqtt.txt` (`tools/night_mqttlog.py`, em segundo plano). Depois do primeiro teste do broker parado o `mqtt.csv` das medições fica vazio: usar este registo.
- Scripts: `tools/night_set.py` (parâmetros dentro da janela), `night_rf17.py` (broker parado 3 min), `night_ble.py` (scan BLE), `night_check.py` (resumo de uma medição).
- Seguinte: RF16 (`planos/plano_rf16.json`), depois as iterações da fase 2.

## Como retomar
1. Ler este ficheiro e o `medicoes/2026-12-08/LEIA-ME.md`.
2. `netstat -ano | grep -E ':(1883|5683|5684)'` e `wsl hostname -I`: relançar os servidores que faltarem (HANDOFF, secção F).
3. Ver se há uma sessão do PPK2 a correr (`_estado.txt` da última pasta `*_sessao`).

## Medições desta noite
| Id | Hash | Condições | Média | Arranques |
|---|---|---|---|---|
| N0 | 890b7aa | mqtt 60 s, USB LIGADO, 1 + 7 min | 26,27 mA (inválida para comparar) | 1 |
- 22:52 N1 controlo: 30,89 mA (D2: 30,60 mA), equivalente. A correr: RF16 (`planos/plano_rf16.json`), fim por volta das 23:45.
- 23:43 RF16 medido (R1 a R5 em NR_sessao): mqtt 30,99; ws 29,12; coap 29,22; coaps 30,11 mA; sem reinícios (arranque 8763). Energia por leitura por calcular. A correr: iterações da fase 2 (`tools/night_iter.py`, resultados em `NR_sessao/iteracoes.jsonl`).
- 23:50 RF16 analisado (`medicoes/2026-12-08/analise_rf16_noite.py`, saída em `NR_sessao/rf16_resultados.txt`). Base por transporte: mqtt 30,70; ws 28,69; coap 28,98; coaps 30,02 mA. Energia por leitura: mqtt 84 mJ, ws 125 mJ, coap 74 mJ, coaps 33 mJ, mas com desvio-padrão de 5 a 7 mC em 7 a 25 mC e o pulso encontrado até 3,8 s da chegada: **pouco fiável** com a poupança ligada (o rádio acorda 19 % do tempo e esconde o pulso da leitura). Handshake DTLS: 55 mJ (180 ms no servidor). Os números da tarde (sem poupança) continuam a ser os mais limpos.
- 23:59 I01 janela ligada (omissão): **17,75 mA**, válida (seq, config/set ok, BLE, RF17 ok). Rádio 5 % do tempo, acordado 30 %, a dormir 65 %. MANTIDA. A correr: I02 fastip=1.
- 00:17 I02 fastip=1: **16,60 mA** (-1,15), seq/config/RF17 ok; o scan BLE falhou à primeira e passou à segunda (scan do PC, não do nó: passa a ter 3 tentativas). MANTIDA. Janelas boas com ~1,0 a 1,25 s de rádio; algumas com 2 a 4 s. Patamar 12-25 mA: 31 % do tempo a 20 mA (~3 mA acima do sono): próximas alavancas são os períodos das tarefas. A correr: I03 led_ms=500.
- 00:34 I03 led_ms=500: **14,91 mA** (-1,69), válida em tudo. MANTIDA. META ATINGIDA na medição rápida (<= 16,48): pela regra (i) segue a D3 de 2 + 30 min no mesmo binário e estado (win=1 fastip=1 led_ms=500). A correr: D3, fim por volta das 01:15.
- 01:14 **D3 (00:36:44 a 01:06:44): 16,51 mA**, 80,0 % abaixo da v1; 0,03 mA ACIMA da meta de 16,48: não confirma. seq 86306 a 86334 seguidos, um só arranque, config/set ok, RF17 ok.
  - 5 das 30 janelas correram mal: rádio ligado 6 a 12 s nesse minuto (minutos 9, 10, 16, 22 a 25), com a leitura a chegar ~10 s mais tarde. Sem esses minutos a média anda pelos 14,6 mA. Causa por ver (não há série): provavelmente o AP a não responder à primeira e o nó a repetir a procura.
  - **Achado:** o período real das leituras é ~64,7 s e não 60 s (uptime entre leituras: 64,6 a 65,5 s). Com a janela desligada era ~62,4 s. Os ticks do FreeRTOS atrasam-se em light sleep (tick a 100 Hz, cada sono perde uma fração de tick). Afeta também o 890b7aa do master.
  - O scan BLE do PC só apanha o nó em parte das tentativas de 15 a 20 s; em 40 s recebe 6 a 15 anúncios. O nó anuncia; a validação passou a usar 40 s.
- Pela regra, a D3 não confirmou: o ciclo continua. A correr: I04 fastch=1.
- 01:35 I04 fastch=1: 16,04 mA, válida; um minuto mau (9,7 s de rádio), os outros 14,0 a 14,6 mA com 1,3 a 1,7 s de rádio, como na I03. Não melhora: REVERTIDA (inconclusiva: a diferença é a janela má).
  - Hipótese para as janelas más (por confirmar pela série): o `wifi_manager_radio_off()` chama `esp_wifi_disconnect()` e logo `esp_wifi_stop()`; o deauth pode não chegar a sair e o AP continua a ter o nó como associado. Na ligação seguinte o AP (com PMF) manda esperar e o nó repete. Correção a testar: esperar pelo `WIFI_EVENT_STA_DISCONNECTED` (ou ~100 ms) antes do `esp_wifi_stop()`. Não se pode regravar esta noite.
- A correr: I05 fastch=0 bright_ms=500.
- 01:52 I05 bright_ms=500 (e fastch=0): **13,68 mA** (-1,23 face à I03), válida em tudo; a dormir 89 %. MANTIDA. Custo funcional: o BOOT e o potenciómetro só são lidos de 500 em 500 ms (um toque curto pode perder-se). A correr: I06 listen_ms=1000.
- 02:01 I06 listen_ms=1000: **13,27 mA** (-0,41 face à I05). A validação desta iteração ficou a meio (a placa foi regravada durante o teste do broker): não conta. Não foi adotada por omissão: a escuta fica em 2 s, para dar margem ao config/set.
- 02:02 Código final no commit **9ff70e1** (branch `rnf8-janelas`): janela ligada por omissão (`CONFIG_ECONODE_WIFI_WINDOW=y` no `sdkconfig.defaults` do branch), IP reutilizado com DHCP a cada 60 ligações, `radio_off` à espera da desassociação (até 300 ms), LED a 250 ms com a cor parada, BOOT como fonte de wake do light sleep (interrupção de nível) e tarefa do brilho a 500 ms às escuras. Saíram os parâmetros `led_ms`, `bright_ms` e `led_off`. `sdkconfig.nowindow` desliga a janela.
- 02:05 Binário final gravado: build de raiz `~/chk-9ff70e1/b-omissao` (sem parâmetros de teste; sha256 b3ae400249ebc388...). Série em `logs/s8_X_fecho_ppk/N3_final_9ff70e1_serie.log`: janela de ~3 s por leitura, BOOT confirmado pelo Tiago (páginas no log), um só arranque.
- **Esta noite já não há parâmetros por config/set** (o binário final não os tem). Fila: nova sessão do PPK2 (`NF_sessao`) -> D4 de 2 + 30 min a 60 s com o traço bruto a 100 kHz -> validação -> período de 180 s por config/set normal -> medição a 180 s -> repor 60 s.
- De manhã (combinado com o Tiago): captura B de 5 a 10 min com a app da Nordic (`.ppk2`); cartão no PC para o oplog; decidir que firmware fica na placa.
- 02:11 USB desligado. Sessão nova `NF_sessao` (arranque 8766, binário final 9ff70e1). A correr: D4 de 2 + 30 min a 60 s, com o traço bruto a 100 kHz; fim por volta das 02:55 (com a validação).
- 02:14 a 02:25 Correção tentada e REVERTIDA (commits 6d469a1 e f3222b5): fechar a janela à primeira falha de ligação. A série (`N3_*`, `N4_*`) mostra a causa das janelas más: o AP não responde à autenticação ou à associação (motivos 2, 4 e 201), várias vezes seguidas. Com uma tentativa por janela o nó esteve 6 janelas (6 min) sem entrar; as leituras saíram depois, por ordem (86802 a 86807). Com tentativas seguidas entra ao fim de ~17 s.
- 02:25 Na placa: **f3222b5 + sdkconfig.knobs** (build de raiz `~/chk-f3222b5/b-knobs`, sha 911993dae9201c07): código igual ao 9ff70e1, com os parâmetros de teste compilados (`win`, `listen_ms`, `li` 1..50, `txp`, `fastch`, `adv_ms`, `ps`, `fastip`), a começar nos valores da entrega (win=1, fastip=1, listen 2 s).
- 02:31 USB desligado; sessão `NG_sessao`. Fila: D4 (2 + 30 min, 60 s, traço bruto) -> experiência "sempre associado" (win=0, li=50) 1 + 7 min -> o melhor a 180 s -> validações.
- 02:33 Ao ligar a `NG_sessao` a placa fez ~25 arranques seguidos (8771 a 8798; brownout de arranque com o PPK2, como no bloco Q) e estabilizou sozinha no 8798. A correr desde as 02:36: D4.
- 03:16 **D4 (02:37:19 a 03:07:19): 13,68 mA** (68,4 mW), **83,4 % abaixo da v1**; META CUMPRIDA em 30 min (<= 16,48). f3222b5 + knobs nos valores da entrega. 29 leituras, seq seguido, um só arranque (8798), config/set ok, BLE ok, RF17 ok (5 leituras por ordem, 14 s depois de o broker voltar). **Nenhuma janela má em 30** (rádio 0,5 a 3,6 s por minuto). Traço bruto a 100 kHz guardado (720 MB).
- A correr: I07, experiência "sempre associado" (li=50, depois win=0), 1 + 7 min.
- 03:35 I07 "sempre associado" (win=0, li=50): **24,12 mA**, válida. Muito pior do que a janela (13,68): mesmo a acordar de 5 em 5 s o rádio fica ligado 13,6 % do tempo. REVERTIDA (volta win=1, li=10). Com este AP, ficar associado não é alternativa.
- **ATENÇÃO: o nó reiniciou às 03:16:47** (arranque 8798 -> 8799), ~6 s depois de o teste do broker parado da D4 acabar e de as 5 leituras em atraso saírem. Fora da janela medida da D4. Causa desconhecida (sem série): brownout no envio seguido das leituras em atraso, ou erro no código novo (9ff70e1). O motivo está no oplog do cartão (linha "arranque 8799: reset ..."): LER DE MANHÃ. Nos testes do broker parado com o cfbdb0c (I01 a I05, D3) não houve reinícios.
- A correr: repor win=1 li=10 e repetir só o teste do broker parado, para ver se o reinício se repete.
- 03:43 Teste do broker parado repetido com win=1: RF17_OK (89819 a 89824 por ordem), SEM reinício (continua o 8799). O reinício das 03:16:47 não se repetiu: fica por explicar até se ler o oplog. A correr: D5 a 180 s (2 + 30 min).
- 04:21 **D5 a 180 s (2 + 30 min): 12,12 mA** (85,3 % abaixo da v1), 10 leituras seguidas, sem reinícios, config/set ok, BLE ok (sem o teste do broker). Minutos sem janela: 11,5 mA. A seguir: janela nos transportes ws, coap e coaps (60 s, 1 + 5 min cada).
- 05:03 Janela nos outros transportes (60 s, 1 + 5 min cada, f3222b5 + knobs): **ws 13,81; coap 13,37; coaps 13,49 mA**. Leituras seguidas em todos (coap 89848 a 89860; coaps 89863 a 89874, um handshake DTLS por janela); mudança de transporte por config/set (MQTT/WS) e por POST /config dentro da janela (2.04 duas vezes); de volta a mqtt às 05:03 (seq 89875). Sem reinícios.
- Energia por leitura com a janela (`analise_janela_por_leitura.py`, base 11,53 mA dos minutos sem leitura da D5): mqtt 0,70 J; ws 0,74 J; coap 0,60 J; coaps 0,64 J (a 5,0 V, leitura completa: sensor, cartão, ligar o Wi-Fi, envio, escuta de 2 s). As de ws/coap/coaps vêm de 5 min só.
- A correr: D4b, repetição da D4 (2 + 30 min) para ver se o número se repete.
- 09/12 de manhã, oplog: 8799 foi BROWNOUT; houve mais 4 BROWNOUT (8800 a 8803, 06:40 a 07:59) com o PPK2 a alimentar sem medir.
- 05:44 **D4b (repetição da D4): 13,59 mA**, válida em tudo, sem reinícios (8799 desde as 03:16).
- 05:50 Fim das medições. A placa fica ligada ao PPK2 (sessão `NG_sessao`, à espera de comandos), com f3222b5 + knobs, mqtt a 60 s. O registo contínuo da telemetria continua a correr. HANDOFF.md atualizado (H, I, J, L). Resumo para o Tiago em `rascunhos/manha_09-12.md`.
