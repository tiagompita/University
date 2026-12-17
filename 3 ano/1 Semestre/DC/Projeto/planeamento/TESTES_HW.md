# Testes em hardware (Dinis)

Ficheiro acumulado pelo Tiago, executado pelo Dinis com a placa. O Tiago só acrescenta testes aqui; o Dinis só preenche as colunas **Resultado** e **Notas**.

## Como usar
1. Fazer `git pull` e anotar o hash do commit testado (`git rev-parse --short HEAD`).
2. Fazer os blocos **por ordem** (cada bloco indica a montagem física). Não saltar o Bloco 0.
3. Em cada teste: marcar `OK`, `FALHA` ou `N/A` e, se falhar, colar as linhas relevantes do `idf.py monitor` em Notas (ou guardar o log completo em `docs/evidences/` com o nome do requisito).
4. Se um teste falhar, **continuar** nos seguintes do mesmo bloco, a menos que dependam dele (indicado em "Requer").
5. Enviar o ficheiro preenchido ao Tiago. Fotos e screenshots (nRF Connect) valem como evidência.

Estados: `pendente` · `OK` · `FALHA` · `N/A`

Commit testado: `________`  Data: `________`  Placa/cartão usados: `________`

---

## Bloco 0 — Preparação (obrigatório)
Montagem: ESP32-C6-DevKitC-1 por USB, nada mais ligado.

**Montagem completa (válida para todos os blocos, confirmada a 27/11):**
- SPI partilhado: SCK 21, MOSI 19, MISO 20, CS do cartão 18, CS do ecrã (TCS) 22.
- Ecrã: D/C 23, RST 10, Lite 11. **Vin do módulo TFT nos 5 V da placa** (J1 pino 14), não nos 3,3 V: com 3,3 V a tensão caía no arranque do cartão, o ecrã apagava e o ACMD41 dava `ESP_ERR_TIMEOUT`.
- Pull-ups de 10 kΩ para 3V3 no SDCS, no MISO, no MOSI e **no TFTCS (GPIO22)**. A do TFTCS segura o CS do ecrã em alto enquanto o cartão monta (o `display_init` corre depois).
- DHT20: SDA 6, SCL 7, VDD 3V3, GND. Atenção à orientação do sensor: montado ao contrário dá "DHT20 sem resposta no arranque".
- Potenciómetro: cursor no GPIO3, extremos no 3V3 e no GND, ligados de forma a que o sentido anti-horário aumente o brilho (trocados a 03/12). Lite do TFT no GPIO11 (PWM do brilho).

| ID | Passos | Resultado esperado | Resultado | Notas |
|---|---|---|---|---|
| 0.1 | Clone limpo, `idf.py set-target esp32c6`, `idf.py build` (ESP-IDF v6.1.0) | Compila sem erros | pendente | |
| 0.2 | `idf.py flash monitor` | Arranca sem *reboot loop* nem `abort()` / `Guru Meditation` | pendente | |
| 0.3 | Anotar o tamanho livre de heap que o log mostrar (se existir) | Valor registado, só para comparar entre semanas | pendente | |

---

## Bloco A — Arranque, cartão SD e config (semanas 2–3, nunca testado em hardware)
Montagem: leitor microSD ligado (MOSI 19, MISO 20, SCLK 21, CS 18). Cartão FAT com `config.json` de `econode/sdcard/`.

| ID | Passos | Resultado esperado | Resultado | Notas |
|---|---|---|---|---|
| A.1 | Cartão com `config.json` válido, reiniciar | Log: cartão montado, config lida. Sem erros | OK (27/11) | "cartao montado em /sdcard" e Wi-Fi a usar as credenciais do config. Antes falhou com um `config.json` noutro formato (`sampling_period_s`, `server`, sem `topic_base` nem `ble_service_uuid`): o log só diz "config.json invalido", sem o campo. Log: `docs/evidences/RF7/arranque_config_valido.log` |
| A.2 | Reiniciar com o cartão **removido** | Aplicação continua a arrancar; aviso de "sem cartão" no log; sem crash | OK (27/11) | Feito com o cartão posto mas inacessível (`send_scr` 0x108 em 11 tentativas, depois de inserido com a placa ligada). "sem cartao... A usar valores por omissao", BLE e Wi-Fi arrancam, sem crash. Log: `docs/evidences/RF4/cartao_inacessivel_arranque.log` |
| A.3 | Cartão com `config.json` **inválido** (apagar uma `}`) | Usa defaults; aviso no log; sem crash | OK (27/11) | Ver F.5a |
| A.4 | Cartão sem `config.json` | Usa defaults; aviso no log | OK (27/11) | Ver F.5b |
| A.5 | Depois de A.1, tirar o cartão e ler num PC | Existem os ficheiros de log de operações e o CSV de amostras | OK (27/11) | `datalog.csv` (18,5 KB) e `oplog.txt` (1,6 KB). O cartão também tem um `config.json.tmp` (223 B, o config antigo) e uma pasta `FOUND.000` criada pelo Windows (fragmentos antigos, de aulas) |

## Bloco B — Sensor DHT20 e CSV (semana 2)
Montagem: DHT20 em I2C (SDA 6, SCL 7, 3V3, GND) e leitor microSD como no Bloco A.

| ID | Passos | Resultado esperado | Resultado | Notas |
|---|---|---|---|---|
| B.1 | Deixar correr 2 minutos com `sample_period_s` = 5 | Leituras de temperatura e humidade plausíveis (ambiente) no log | OK (27/11) | 24 leituras em 2 min pelo MQTT, seq 24→47 sem buracos, intervalo sempre 5000 ms, 20,7–20,9 °C, 67,1–67,4 %, `sensor_status` 0 em todas. Evidência: `docs/evidences/RF1/leituras_2min_mqtt.txt` |
| B.2 | Soprar/pôr a mão perto do sensor | Valores sobem em segundos | OK (27/11) | Com o sopro: humidade 67,9 → 96,8 % e temperatura 20,8 → 28,1 °C em ~45 s; a subida vê-se na 2.ª–3.ª leitura (5–10 s). Ao afastar, a temperatura desce logo (27,9 → 22,9 °C). Evidência: `docs/evidences/RF1/leituras_sopro_mqtt.txt` |
| B.3 | Abrir o CSV no PC | Uma linha por amostra, com campo de versão, ~1 linha/5 s | OK (27/11) | 1 cabeçalho, 6 colunas (seq, timestamp_ms, temperature_c100, humidity_c100, status, version), 782 linhas sem campos estragados, 5000 ms entre linhas. Nota: o seq recomeça em 0 a cada arranque e não há marca de arranque no CSV. Evidência: `docs/evidences/RF4/datalog.csv` |
| B.4 | Desligar o sensor (SDA ou SCL solto) durante 30 s e voltar a ligar | Log de falha do sensor e depois de recuperação; sem crash; oplog regista | OK (27/11) | SDA solto ~13–38 s: seq 3–7 com `sensor_status` 1 e valores a 0; aos 26 s (3.ª falha) "sensor sem resposta, a reiniciar..." e reinicialização falhada; aos 41 s "sensor recuperado". O seq não tem buracos, sem crash, cartão sem erros. Falta confirmar o oplog no PC. Evidências: `docs/evidences/RF1/sensor_desligado_serie.log` e `sensor_desligado_mqtt.txt` |

## Bloco C — BLE: serviço de configuração (semana 3)
Montagem: igual ao Bloco A. Telemóvel com nRF Connect (ou LightBlue).

| ID | Passos | Resultado esperado | Resultado | Notas |
|---|---|---|---|---|
| C.1 | Procurar por BLE | Aparece o nó (nome com o `node_id` 1019, a confirmar) | pendente | |
| C.2 | Ligar e listar serviços | Existe um serviço proprietário com UUID base `E0C0DE00-0000-4000-8000-0000000003FB` (últimos bytes podem variar por característica) | pendente | |
| C.3 | Ler a característica do período | Devolve `30` (ou o valor do `config.json`) | pendente | |
| C.4 | Escrever `10` no período e voltar a ler | Lê `10`; no PC o `config.json` do cartão tem 10; a amostragem passa a 10 s | pendente | |
| C.5 | Escrever `abc` ou `0` no período | Escrita rejeitada (erro GATT); período não muda | pendente | |
| C.6 | Tentar **ler** SSID e password | Leitura recusada ou vazia. **Nunca** devolve a password | pendente | |
| C.7 | Procurar a password em todo o log série e no oplog do cartão | Não aparece em lado nenhum | pendente | |

## Bloco D — Wi-Fi e telemetria (semana 3, requer integração no `main.c`)
**Só testar quando o Tiago/Dinis avisarem que o `main.c` arranca `wifi_manager` e `telemetry`.** Montagem: rede Wi-Fi 2.4 GHz, broker acessível.

| ID | Passos | Resultado esperado | Resultado | Notas |
|---|---|---|---|---|
| D.1 | SSID/password no `config.json`, reiniciar | Liga ao Wi-Fi; IP no log | pendente | |
| D.2 | `mosquitto_sub -h <broker> -t 'econode/1019/#' -v` | Chegam mensagens em `econode/1019/...` com campo de versão | pendente | |
| D.3 | Trocar o URI para `ws://...` no JSON e reiniciar (sem recompilar) | Telemetria chega por WebSocket | pendente | |
| D.4 | Desligar o router/broker 1 min com o nó a correr | Amostragem, CSV e BLE continuam; sem crash | pendente | |
| D.5 | Voltar a ligar | Reconecta sozinho; chegam as amostras em fila | pendente | |

---

## Bloco E — LED RGB, potenciómetro, ecrã TFT (semana 4)
*A preencher à medida que o código for escrito. Cada teste só entra aqui depois de compilar.*

Pinos e montagem: LED = WS2812 da própria placa no GPIO8 (não se liga nada). Potenciómetro e TFT: *(por definir pelo Tiago)*.

### LED RGB (RF3, semana 5)
**Requer:** `led.c` escrito e integrado no `main.c`, setters de erro e de transmissão ligados (ainda não estão), Blocos 0, A, B e D feitos.
**Montagem base (MB):** DHT20 em SDA 6 / SCL 7, cartão com `config.json` válido (SSID e password reais, `sample_period_s` = 5, URI do broker local), broker `mosquitto` a correr no PC na mesma rede.
**Evidência:** vídeo curto (5-10 s, telemóvel apontado ao LED) ou foto, mais a linha do `idf.py monitor` que corresponde ao estado. Guardar em `docs/evidences/RF3/` com o ID do teste no nome (ex.: `E.3.mp4`, `E.3.log`).
**Para a telemetria (Dinis):** os testes E.7 e E.8 (e o E.10, que passou para a secção RF16) precisam de uma linha de log por confirmação, com o `msg_id` e o tempo entre o envio e o PUBACK em ms.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| E.1 | MB | Reset (botão RST) e esperar 20 s | Verde fixo depois de ligar ao Wi-Fi. A cada 5 s um amarelo curto (ver E.7). Nunca vermelho nem azul | Vídeo de 10 s + linhas de arranque do log (cartão montado, config lida, Wi-Fi com IP) | OK (03/12) | Verde fixo depois do Wi-Fi, nunca vermelho nem azul (visto pelo Tiago). Log: cartão montado aos 0,6 s, sem avisos do config, IP aos 5,0 s, MQTT ligado. Evidências: `RF3/E.1-E.7.log`, `E.1-E.7.mp4` |
| E.2 | MB **sem cartão** | Tirar o cartão com a placa desligada, ligar | Vermelho **fixo** (não azul, apesar de arrancar em provisionamento) | Foto + linha "sem cartao" do log | OK (27/11) | Vermelho fixo durante os 60 s com o cartão inacessível (ver A.2). Depois de o cartão remontar sozinho passou a azul: a config só se lê no arranque e ficou nos defaults (falha já registada no histórico) |
| E.3 | MB | Com o LED verde, soltar o fio SDA do DHT20 e esperar ~20 s (3 leituras falhadas). Depois voltar a ligar | Ao fim de ~15 s: vermelho **lento** (~1 por segundo) a alternar forte/fraco, **nunca apaga**. Depois de religar, volta a verde na primeira leitura válida (≤ 5 s) | Vídeo da passagem verde → vermelho lento → verde + linhas "sensor sem resposta" e "sensor recuperado" | OK (27/11) | Vermelho lento forte/fraco a partir da 3.ª falha (26 s), nunca apaga; verde de novo na 1.ª leitura válida (41 s). Evidências: `docs/evidences/RF3/sensor_desligado_led_ecra.mp4` + `docs/evidences/RF1/sensor_desligado_serie.log` |
| E.4 | MB com `config.json` **corrompido** (apagar uma `}` no PC) | Ligar | Vermelho **rápido** (~4 por segundo) forte/fraco, nunca apaga. Não azul, apesar dos defaults | Vídeo de 5 s + linha "config.json invalido" | OK (27/11) | Ver F.5a |
| E.5 | MB **sem cartão** e com o SDA do DHT20 solto | Ligar e esperar 20 s | Vermelho **fixo** (o cartão é o erro mais grave) | Foto + linhas "sem cartao" e "sensor" do log | OK | 27/11: `ESP_ERR_TIMEOUT` no cartão com nova tentativa a cada 5 s, config por omissão, "DHT20 sem resposta no arranque". LED vermelho fixo. Log em `RF3/sem_cartao_sem_sensor.log` (sem foto) |
| E.6 | MB com o `config.json` **sem SSID** (ou sem `config.json`) | Ligar. Depois, no nRF Connect, escrever um SSID válido na característica de configuração | Azul fixo (não vermelho: ficheiro em falta não é erro). Depois da escrita do SSID sai do azul e passa a verde | Vídeo azul → verde + screenshot do nRF Connect com a escrita | OK (27/11) | Azul sem `config.json`; SSID escrito na característica E0C0DE02 aos 29,6 s ("[OCULTA POR RNF6]" no log), sai do provisionamento e o LED fica verde (Wi-Fi a tentar ligar, motivo 201). O valor tem de ir como `v1|<ssid>`, senão "Formato inválido". O `config.json` foi gravado no cartão com o SSID novo. Foto azul: `docs/evidences/RF3/config_em_falta_led_azul.jpg`; log: `provisionamento_ssid_ble.log` |
| E.7 | MB (broker local) | Observar 1 min | A cada 5 s, amarelo **fixo** durante ~0,5 s, depois verde. Sem intermitência | Vídeo de 15 s + linhas de log das confirmações (latência baixa) | OK (03/12) | Amarelo fixo ~0,5 s a cada 5 s, sem piscar, e depois verde (visto pelo Tiago). 15 PUBACK em 75 s; MQTT seq 0→13 sem buracos, Δ sempre 5000 ms. A latência não aparece no log (ver E.10). Evidências: `RF3/E.1-E.7.log`, `E.1-E.7_mqtt.txt`, `E.1-E.7.mp4` |
| E.8 | MB. No PC do broker (Linux): `sudo tc qdisc add dev <interface> root netem delay 1500ms` | Observar 3 envios. No fim: `sudo tc qdisc del dev <interface> root` | Cada envio: amarelo fixo ~0,3 s, depois amarelo **intermitente** forte/fraco até à confirmação (~1,5 s), depois verde | Vídeo de 15 s + linhas de log com latência ~1500 ms | N/A (03/12) | Precisa de `tc netem` num broker Linux e o broker é o mosquitto no Windows. O estado "amarelo intermitente" fica provado pelo E.8b |
| E.8b | MB, broker no Windows. Congelar o `mosquitto.exe` que escuta em `0.0.0.0:1883` no Monitor de Recursos (separador CPU, botão direito → Suspender processo) | Esperar 10 s e retomar (botão direito → Retomar processo) | Enquanto congelado: amarelo intermitente. Depois de descongelar: chegam as confirmações e volta a verde. (Com o broker **desligado** desde o início não há ligação nem envio, por isso fica verde: não é falha) | Vídeo + linhas de log das confirmações atrasadas | OK (03/12) | Broker suspenso de ~26 s a ~42 s: amarelo intermitente e depois verde (visto pelo Tiago). Log: 3× "A aguardar PUBACK de seq=5 (msg_id=25631...)", depois PUBACK de seq 5–8 seguidos (pendentes 3→0). Sem reboot, seq sem buracos. **Nota:** o subscritor recebeu o seq=5 16 vezes (o cliente reenvia o PUBLISH a cada ~1 s com o broker parado; QoS 1 permite duplicados, mas quem consome tem de deduplicar por `seq`). Evidências: `RF3/E.8b.log`, `E.8b_mqtt.txt`, `E.8b.mp4` |
| E.9 | Durante E.3, E.4 e E.8 | Olhar para o LED a ~1 m, com luz normal da sala | Distingue-se bem o forte do fraco e o LED nunca parece apagado. Se não se distinguir, anotar e o Tiago ajusta `LED_LEVEL_STRONG` / `LED_LEVEL_WEAK` | Nota com a impressão (bom / fraco demais / forte demais) | OK | 27/11: no vermelho lento (E.4 e F.4) distingue-se bem o forte do fraco. Os níveis ficam como estão. Não testado com o E.8, que não se aplica |

### Ecrã TFT (RF2, semana 5)
**Requer:** `display.c` escrito e `display_init()` no `main.c`, Blocos 0, A, B e D feitos.
**Montagem do ecrã (ME):** Adafruit Mini TFT 0.96" 160x80 (ST7735S) no SPI partilhado com o cartão: SCK 21, MOSI 19, TCS 22 (com pull-up de 10 kΩ para 3V3), D/C 23, RST 10, Lite 11 (não mexer, fica em alto), **Vin nos 5 V** e GND. O resto como na MB do LED (DHT20, cartão com `config.json` válido e `sample_period_s` = 5, broker local).
**Evidência:** foto do ecrã (de frente, sem reflexos) + linhas do `idf.py monitor`. Guardar em `docs/evidences/RF2/` com o ID do teste no nome (ex.: `E.11.jpg`, `E.11.log`).

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| E.11 | ME. Antes de ligar, ver o verso do módulo: um "B" dentro de um círculo junto ao leitor de cartões = Rev B (Figura 2 do lab 4) | Ligar e olhar para o ecrã logo no arranque | Imagem no sítio, sem faixas de lixo nas bordas, e cores certas ("EcoNode" ciano, "NODE" verde, "UUID" azul). Se a imagem estiver deslocada (lixo numa borda) ou as cores trocadas/invertidas (fundo branco, ciano como vermelho), trocar `TFT_REV_B` no `display.c`, compilar e repetir | Foto do ecrã de arranque + nota com o valor de `TFT_REV_B` que ficou certo | OK (27/11) | Rev B: `TFT_REV_B` = 1, MADCTL 0xA8, INVON, desvio x1 y26, SPI 10 MHz (sem alterações além do `TFT_REV_B`). Texto direito, sem lixo, backlight aceso com o Lite no GPIO11 sem configuração. Cores certas (EcoNode ciano, NODE verde, UUID azul). Evidências: `docs/evidences/RF2/arranque_ecra.log` e `arranque_ecra.jpg` |
| E.12 | ME, depois do E.11 | Reset e cronometrar o ecrã de arranque | Ecrã de arranque durante ~3 s com "EcoNode", "1019 (0x03FB)", o UUID em duas linhas a acabar em "03FB" e "v2.0". Depois passa ao ecrã de medidas | Foto do ecrã de arranque + tempo medido | OK (27/11) | Ecrã de arranque visto (EcoNode, node_id, UUID) e depois o de medidas. Tempo não cronometrado. Fotos: `docs/evidences/RF2/arranque_ecra.jpg` e `ecra_medidas.jpg` |
| E.13 | ME | Observar 30 s | Temperatura e humidade plausíveis (ex.: "21.4C", "55.2%"), o `#seq` a subir a cada 5 s, "5 s" no canto de cima, "--:--" na hora (ainda sem SNTP). Sem cintilação no resto do ecrã quando um valor muda | Foto + linhas do log com a leitura correspondente | OK (27/11) | "5 s", "--:--", seq #7 → #9 → #13 …, 22,2 °C / 63,2 %, só os valores mudam. Fotos: `docs/evidences/RF2/estado_1_tudo_ligado_seq7.jpg` e `estado_2_seq9_valores_a_mudar.jpg` |
| E.14 | ME | Desligar o Wi-Fi do router (ou parar o broker) e voltar a ligar; ligar e desligar o nRF Connect à placa | "WiFi" e "MQTT" passam de verde "OK" a cinzento "--" e voltam a verde. "BLE" fica verde só com o telemóvel ligado | Fotos dos dois estados + linhas do log de ligação/desligação | OK (27/11) | Testado com o broker parado (54–82 s), não com o Wi-Fi em baixo: "MQTT --" cinzento com "WiFi OK", depois "MQTT OK"; reconexão a cada 5 s ("Connection reset by peer"). BLE: "OK" a verde com o nRF Connect ligado (114 s) e "--" depois de desligar. Evidências: `docs/evidences/RF2/estado_rede_ble.log` e `estado_3` a `estado_6*.jpg` |
| E.15 | ME, LED verde | Tirar o cartão com a placa a funcionar. Depois voltar a pô-lo | Em ≤ ~5 s "SD" passa a vermelho; depois de repor volta a verde "OK". O resto do ecrã continua a atualizar | Fotos dos dois estados + linhas "cartao remontado" do log | FALHA (27/11) | Ao tirar: "SD --" a vermelho em ≤ 5 s, resto do ecrã a atualizar (OK). Ao repor: o ecrã fica todo preto com o backlight aceso e não volta, apesar de "cartao remontado" no log e do LED verde. Suspeita: a corrente de arranque do cartão faz cair o 3,3 V do módulo e o controlador ST7735 reinicia (perde a configuração); o display não sabe e não o reinicializa. Evidências: `docs/evidences/RF4/cartao_*.jpg` e `cartao_retirado_serie.log`. **Resolvido (03/12) pelo H.1:** o ecrã reinicia quando o cartão remonta e volta com as medidas, 9/9 (commit `256c5e5`, evidência `RF2/remontagem/`) |
| E.16 | ME | Soltar o fio SDA do DHT20 e esperar ~20 s. Depois voltar a ligar | Temperatura e humidade passam a "--.-". Voltam aos valores na primeira leitura válida | Foto com "--.-" + linhas "sensor sem resposta" e "sensor recuperado" | OK (27/11) | "--.-" logo na 1.ª leitura falhada (antes do LED, que só muda à 3.ª); valores de volta na 1.ª leitura válida. Evidência: `docs/evidences/RF3/sensor_desligado_led_ecra.mp4` |
| E.17 | ME | Deixar correr 5 min com o ecrã ativo. Depois desligar e ler o cartão no PC | O `datalog.csv` tem ~60 linhas novas, sem buracos no `seq` e sem linhas estragadas; o oplog não tem "escrita falhou". O ecrã partilha o SPI sem atrapalhar o cartão | Cópia do CSV para `docs/evidences/RF2/` + contagem das linhas | OK | 27/11: o arranque ficou a correr ~29 min (período de 5 s), não 5 min. 346 linhas (seq 0–345), sem buracos, nenhuma linha estragada, todas com status 0. O log série dos primeiros 310 s não tem erros e o oplog não tem "escrita falhou". Ficheiros em `RF2/datalog_ecra_ligado.csv` e `RF2/ecra_ligado_serie.log` |
| E.18 | ME (TFTCS no GPIO 22, já não em 3,3 V como no lab 4) | Reset 5 vezes seguidas | O cartão monta em todos os arranques ("cartao montado" no log, sem `ESP_ERR_TIMEOUT`). Se falhar, pôr uma pull-up de 10 kΩ no TFTCS (como no SDCS) e repetir | Linhas de arranque das 5 vezes + nota se foi preciso a pull-up | FALHA (3/5) | 27/11, já com a pull-up no TFTCS: resets 3–5 montam à primeira. Reset 1: `data CRC failed` (0x109) no arranque e nas tentativas aos 6 s e 11 s, sem montar. Reset 2: 0x108 no arranque, "cartao remontado" aos 6 s, mas o config já tinha ficado nos valores por omissão. LED: reset 1 vermelho, reset 2 azul (sem SSID, mesmo com o cartão já montado), resets 3–5 verde. Não aparece `ESP_ERR_TIMEOUT`: o erro é de integridade de dados, não de CS. Log em `RF4/resets_seguidos.log`. **Resolvido pelo SPI do cartão a 10 MHz** (commit `7ff4102`, evidência `RF4/spi_10mhz/`) |

---

## Bloco F — Cartão SD com o sistema a correr e arranque sem sensor (semana 5)
**Requer:** remontagem automática no `sd_card`, escrita com `fopen`/`fclose` no `sd_datalog` e no `sd_oplog`, `sensor_error` e `config_error` ligados, Blocos 0, A, B e o LED do Bloco E feitos.
**Montagem base (MB):** a mesma do LED no Bloco E (DHT20, cartão com `config.json` válido e `sample_period_s` = 5, broker local). O `sd_datalog` verifica o cartão a cada 5 s mesmo sem amostras, por isso a remoção vê-se em ~5 s com qualquer período (o F.1 usa 60 s para o provar).
**Evidência:** guardar em `docs/evidences/RF4/` com o ID do teste no nome (ex.: `F.1.mp4`, `F.1.log`). Para ver que a aquisição continua sem cartão, deixar a correr num terminal do PC: `mosquitto_sub -h localhost -t 'econode/1019/#' -v`.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| F.1 | MB com `sample_period_s` = **60**, LED verde | Tirar o cartão com a placa a funcionar logo a seguir a uma leitura e esperar 2 min | Em ≤ ~5 s (não só na leitura seguinte, 60 s depois) o LED passa a vermelho **fixo**. Sem reboot. As leituras continuam: o `seq` continua a subir no `mosquitto_sub` (e no BLE) | Vídeo verde → vermelho + linhas "escrita falhou" do `idf.py monitor` + saída do `mosquitto_sub` com o `seq` a subir | OK (27/11) | Repetido com `sample_period_s` = 60: cartão tirado logo depois da leitura dos 60 s, primeira tentativa de remontagem aos 71,2 s e depois a cada 5 s. LED vermelho fixo em < 5 s, portanto a deteção vem da verificação de 5 s e não da leitura seguinte (120 s). Sem reboot. Log: `RF4/cartao_retirado_60s.log`. A primeira tentativa desta repetição falhou: o cartão, inserido com a placa ligada, deu `send_scr` 0x108 no arranque e o config ficou nos valores por omissão (`planeamento/logs/f1_60s.log`). Antes disso, feito com `sample_period_s` = 5, não 60 (não prova que a deteção vem da verificação e não da leitura). Deteção aos 16,2 s (`data CRC failed`, depois 0x107), LED vermelho fixo, sem reboot, seq 0–11 contínuos no MQTT. Evidências: `docs/evidences/RF4/cartao_retirado_serie.log`, `cartao_retirado_mqtt.txt`, `cartao_2_retirado_sd_vermelho.jpg` |
| F.2 | Depois de F.1 (sem cartão) | Voltar a pôr o cartão e esperar 10 s | Em ≤ ~5 s volta a verde. Uma linha "cartao remontado" no log série | Vídeo vermelho → verde + linhas do log série da remontagem. Anotar quantos segundos demorou | OK com falhas (27/11) | Repetido com período de 60 s: cartão reposto entre os 176 s e os 186 s; a primeira tentativa falhou (0x108) e "cartao remontado" saiu aos 191,3 s. LED verde em < 5 s e o ecrã **não** apagou desta vez (log em `RF4/cartao_retirado_60s.log`). Na primeira vez: "cartao remontado" aos 51,3 s (≤ 5 s depois de repor) e LED verde. Mas 10 s depois (61,2 s) um novo `data CRC failed` (0x109) numa leitura; não se viu se recuperou. O ecrã ficou preto ao repor (ver E.15) |
| F.3 | Depois de F.2 | Desligar a placa, tirar o cartão e abrir no PC | `datalog.csv` e `oplog.txt` com tamanho > 0. O CSV tem o cabeçalho uma só vez e uma linha por amostra, com um buraco no `seq` só durante o tempo sem cartão. O oplog tem "cartao remontado, ausente desde ... ms" | Screenshot das propriedades dos dois ficheiros (tamanho) + cópia dos dois ficheiros para `docs/evidences/RF4/` | OK com falhas (27/11) | Cabeçalho uma vez, uma linha por amostra. No último arranque: buraco seq 2→10 (10,7–50,7 s, cartão fora, esperado) e **buraco seq 11→13 com o cartão no sítio** (o seq 12 perdeu-se no `data CRC failed` dos 61 s). Há buracos iguais noutros arranques. O oplog tem "cartao remontado, ausente desde 25748 ms", "sensor sem resposta" e "sensor recuperado"; os tempos são ms desde o arranque, sem marca de arranque. Evidências: `docs/evidences/RF4/datalog.csv` e `oplog.txt` |
| F.4 | MB com o fio **SDA do DHT20 solto** (3V3 e GND ligados) | Ligar a placa e esperar 20 s. Depois ligar o SDA | Arranca sem erro fatal e cria a tarefa do sensor. LED vermelho **lento** (~1 Hz, forte/fraco). Depois de ligar o SDA, volta a verde na primeira leitura válida (≤ 5 s) | Vídeo vermelho lento → verde + linhas "DHT20 sem resposta no arranque" e "sensor recuperado" do log série + `oplog.txt` com a recuperação | OK | 27/11, repetido com reset: cartão e MQTT ligados, "DHT20 sem resposta no arranque" aos 1,1 s, reinicialização falhada aos 11 s. LED vermelho lento. Ao ligar o SDA o LED passou logo a verde. O oplog tem "DHT20 sem resposta no arranque" (643 ms) e "sensor recuperado" (60849 ms). Ficheiros: `RF1/sensor_ausente_arranque.log` e `RF1/oplog_sensor_recuperado.txt`. A linha "sensor recuperado" não ficou no log série: a captura começou depois de o SDA estar ligado. Antes disso, 27/11, sem querer (a placa reiniciou com o SDA solto): "DHT20 sem resposta no arranque" aos 0,9 s, reinicialização falhada aos 11 s, "sensor recuperado" aos 16 s; MQTT com `sensor_status` 1 nos seq 0–2 e 0 a partir do 3. Falta ver o LED e o `oplog.txt`. Log: `planeamento/logs/b4_serie.log` |
| F.5a | MB com o `config.json` **corrompido** (apagar uma `}` no PC) | Ligar | Vermelho **rápido** (~4 Hz, forte/fraco), não azul | Vídeo de 5 s + linha "config.json invalido" do log série | OK (27/11) | Vermelho rápido, não azul; "config.json invalido... A usar valores por omissao". Evidências: `docs/evidences/RF3/config_corrompido_led.gif` e `config_corrompido.log` |
| F.5b | MB **sem** `config.json` no cartão | Ligar | Azul fixo (provisionamento), **não** vermelho | Foto + linha "config.json em falta" do log série | OK (27/11) | Azul fixo, "config.json em falta... A usar valores por omissao", ecrã com "30 s" e SD OK. Evidências: `docs/evidences/RF3/config_em_falta_led_azul.jpg` e `config_em_falta.log` |
| F.5c | MB com um `config.json` **vazio** (0 bytes) | Ligar | Vermelho **rápido** (~4 Hz, forte/fraco), não azul: um ficheiro vazio conta como inválido | Vídeo de 5 s + linha do log série com o erro de tamanho | OK (27/11) | Vermelho rápido; "config.json vazio ou maior do que 2048 bytes... A usar valores por omissao". Log: `docs/evidences/RF3/config_vazio.log` |
| F.5d | MB com um `config.json` **maior do que 2048 bytes** (acrescentar espaços no fim no PC) | Ligar | Vermelho **rápido**, como no F.5c | Vídeo de 5 s + linha do log série com o erro de tamanho | OK | 27/11: config de 2100 B → "vazio ou maior do que 2048 bytes", valores por omissão, LED vermelho rápido. Log em `RF3/config_grande.log` (sem vídeo) |

---

## Bloco G — Potenciómetro e brilho do ecrã (RF6, semana 6, executado pelo Tiago)
**Requer:** tarefa do brilho no `display.c` (ADC oneshot no GPIO3, LEDC no Lite/GPIO11), Bloco E do ecrã feito.
**Montagem (MG):** a ME do ecrã, com o **Lite no GPIO11 ligado** e o potenciómetro com o cursor no GPIO3 e os extremos no 3V3 e no GND. Cartão com `config.json` válido e `sample_period_s` = **5**, broker no PC (`192.168.1.207`).
**Captura:** `cap.sh <s> <log> --reset` em paralelo com `mosquitto_sub.exe -h 192.168.1.207 -t "econode/1019/#" -v` (não `localhost`: há dois mosquitto no PC e a placa liga-se ao que escuta em `0.0.0.0`).
**Evidência:** `docs/evidences/RF6/` com o ID no nome: vídeo do ecrã a mexer no pot (`G.x.mp4`), log série (`G.x.log`) e saída do `mosquitto_sub` (`G.x_mqtt.txt`).

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| G.1 | MG | Rodar o pot de ponta a ponta 30 vezes em 60 s | O brilho acompanha a rotação, de forma contínua, sem saltos nem atraso visível | Vídeo de 60 s + log série | OK (03/12) | À 4.ª ronda. 1.ª ronda falhou: atraso de ~1 s (EMA com alfa 1/4), pouca diferença mín./máx. (o raw só chega a ~3100–3200, não a 4095, e o duty ficava em 62 %) e sentido trocado. Corrigido: alfa 1/2, `BRIGHT_RAW_MAX` 3100, fios do pot trocados. Final: acompanha sem atraso notório. Evidências: `RF6/G.1-G.2.mp4`, `RF6/G.1-G.3.log`; afinação em `planeamento/logs/rf6_afinacao/` |
| G.2 | MG | Deixar o pot parado 30 s (a meio do curso) | O brilho fica estável, sem tremer nem cintilar | Vídeo de 30 s | OK (03/12) | Não treme. Com o log de diagnóstico: raw parado com ruído de ~±30, só 3 escritas no LEDC em 40 s (banda morta de 32). Evidência: `RF6/G.1-G.2.mp4` |
| G.3 | Durante G.1 e G.2 | Comparar o `mosquitto_sub` com o log série | `seq` contínuo, Δ`timestamp_ms` = 5000 ± 50 ms, `sensor_status` 0: a tarefa do brilho não atrasa a aquisição nem a telemetria | Saída do `mosquitto_sub` + contagem de mensagens e do pior Δ | OK (03/12) | Final: 20 mensagens, seq 0→19 sem buracos, todos os Δ a 5000 ms, `sensor_status` 0, `pending` 0, sem erros nem avisos no log. Numa ronda intermédia o 1.º intervalo depois do arranque (seq 0→1) deu 4940 ms; também aparece sem o pot (4975/4980 nas capturas do passo 0), é do arranque e não do brilho. Evidência: `RF6/G.1-G.3_mqtt.txt` |
| G.4 | MG | Levar o pot ao mínimo e esperar 5 s; depois ao máximo e esperar 5 s | No mínimo o ecrã fica escuro mas **legível** (~5 %, nunca apaga); no máximo, brilho total. Nenhum erro por tratar no log (ADC, LEDC) | Fotos dos dois extremos + log série | OK (03/12) | À 5.ª ronda. O mínimo a 5 % parecia claro demais. Parado no mínimo o raw fica em ~150–320 (a rodar desce a ~11), por isso o mínimo nunca se atingia: criado `BRIGHT_RAW_MIN` 350. `BRIGHT_DUTY_MIN` baixado pelo Tiago até duty 1 (~0,1 %), que ainda se vê. Final: duty 1–1023, saltos estáveis em < 1 s, sem erros. Log (com o diagnóstico): `RF6/G.4.log`. Sem fotos |

**Folga da stack da tarefa do brilho (03/12):** medida com `uxTaskGetStackHighWaterMark` (em bytes no IDF) durante 70 s a rodar o pot de ponta a ponta, extremos incluídos. Com 2560 B: folga mínima de 1928 B (uso ~630 B). Reduzida para 2048 B: folga mínima de 1412 B. Os dois valores já incluem um `ESP_LOGI` com formatação, que é o que pesa nos caminhos de erro. Logs: `planeamento/logs/s6_rf6_stack.log` e `s6_rf6_stack_2048.log`. Log temporário retirado (commit `ed718d4`).

---

## Bloco H — Recuperação do ecrã depois de repor o cartão (RF2, semana 6, executado pelo Tiago)
**Requer:** reinício do ST7735 na transição `sd_card_error` true → false (`display.c`), Bloco E do ecrã e Bloco F feitos.
**Montagem (MH):** a MG do Bloco G (ecrã, pot, DHT20, cartão com `config.json` válido e `sample_period_s` = **5**), broker no PC.
**Captura:** `cap.sh <s> <log> --reset` em paralelo com `mosquitto_sub.exe -h 192.168.1.207 -t "econode/1019/#" -v`. O tempo até à recuperação mede-se no log série, entre "cartao remontado" e a linha do reinício do ecrã, e no vídeo, desde que o cartão entra.
**Evidência:** `docs/evidences/RF2/remontagem/` com o ID no nome (`H.1.log`, `H.1_mqtt.txt`, `H.1.mp4`).

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| H.1 | MH, sem condensadores | 20 ciclos: tirar o cartão, esperar que "SD" fique vermelho (≤ 5 s), repor, esperar que o ecrã volte | Em 20/20 o ecrã volta com as medidas em ≤ 6 s depois de repor o cartão. Sem reboot. `seq` contínuo no `mosquitto_sub` | Log série + `mosquitto_sub` + vídeo; nas Notas, quantas vezes o ecrã apagou e o pior tempo de recuperação | OK com 9/20 (03/12) | Feitos 9 ciclos, não 20 (o Tiago parou: o comportamento era o esperado). Nos 9: "SD" vermelho ao tirar; ao repor, o ecrã reinicia e volta com as medidas. Pelo log, o reinício vem sempre 1,36 s depois de "cartao remontado" (9/9). Sem reboot. MQTT: seq 0→106 sem buracos, Δ 4974–5000 ms, `sensor_status` 0. Num dos ciclos (181 s) houve um `data CRC failed` (0x109) logo a seguir à remontagem, sem consequências visíveis. Pelos frames do vídeo (4/s à volta de cada remontagem): o ecrã **nunca** ficou preto no momento da inserção (0/9). Continua a mostrar os valores depois de o cartão entrar (no 1.º ciclo vê-se a mão a meter o cartão e os valores logo a seguir), e o único preto é o do reinício por software, ~0,75–1 s, quando o cartão remonta. É esse o preto que o Tiago viu em todos os ciclos. Para o H.2 isto quer dizer que contar "vezes que apagou" não distingue os condensadores: o reinício apaga sempre. **Revisto a 04/12 com os critérios do H.2:** (4) no `datalog.csv` faltam 19 linhas, todas dentro das janelas de ausência; as seq 36/37 do ciclo do CRC estão lá. (5) No `oplog.txt` falta 1 das 9 entradas "cartao remontado", precisamente a do ciclo do CRC (hipótese: a escrita da entrada apanhou a leitura falhada e perdeu-se sem log de erro; não confirmado). (2) Recontado no log: além do CRC, houve 3 × `sdmmc_read_blocks failed (0x108)` + `failed to mount card` na montagem (96, 136 e 176 s), que atrasaram essas remontagens 5 s. Ao todo, 3/9 ciclos com erro do SD ao repor (ciclos 5, 7 e 9) e 0 reboots. Evidências: `RF2/remontagem/H.1.log`, `H.1_mqtt.txt`, `H.1.mp4` |
| H.2 | MH **com** 100 µF/50 V + 100 nF ("104") entre o Vin do TFT (5 V) e o GND (A3) | Repetir o H.1: ≥ 9 ciclos (tirar, esperar "SD" vermelho, repor, esperar que o ecrã volte, ~10 s) | Comparar com o H.1 critério a critério: (1) ecrã preto/lixo **entre a inserção e "cartao remontado"** (vídeo); H.1: 0/9. (2) Erros do SD (`data CRC failed`, `sdmmc_read/write failed`, 0x108/0x109) e reboots/brownout (`rst:`) no log série; H.1: 3/9 ciclos, 0 reboots. (3) `seq` no MQTT sem buracos nem repetições; H.1: 0→106. (4) Linhas em falta no `datalog.csv` **fora** das janelas de ausência (dentro perdem-se por desenho, RNF2); H.1: 0 (19, todas dentro). (5) Entradas "cartao remontado" em falta no `oplog.txt`; H.1: 1/9 | Log série + `mosquitto_sub` + vídeo + `datalog.csv` e `oplog.txt` do cartão + foto da montagem | **FALHA no critério 1** (3/17); 2–5 OK (04/12) | 17 remontagens no log (o Tiago fez ciclos curtos, de 15 a 25 s, com ausências de 5 a 15 s) e uma 18.ª às ~306 s, já depois do fim da captura (está no oplog e no vídeo). Vídeo alinhado com o log pela cor do LED: `t_video ≈ t_serie − 1,3 s`. **(1)** 3/17, os três entre os 9 primeiros (ciclos 2, 4 e 6): o ecrã fica cinzento-escuro (retroiluminação acesa, sem imagem) com o cartão ainda fora para o firmware ("SD" vermelho) e sem atividade do SD no log nesse instante. Fica assim até ao reinício por software. Preto: ciclo 2 de ~30,9 a 41,0 s no vídeo (~10 s), ciclo 4 de ~66,9 a 71,25 s (~4,3 s), ciclo 6 de ~106,0 a 111,0 s (~5 s). O Tiago viu o ecrã "desligar" no momento da inserção em 2 ciclos; os frames mostram 3. Nos outros 14, o único preto é o do reinício: 0,5–0,75 s, 0,25–0,5 s depois de "cartao remontado", e as medidas voltam ≤ 1,25 s depois da remontagem. Pior tempo até o ecrã voltar com as medidas: ~10 s (ciclo 2). O sintoma é o de 27/11 (ecrã a apagar ao inserir o cartão com o Vin nos 3,3 V). **(2)** 0/17: nenhum CRC, 0x108/0x109 nem `failed to mount card`. Há `sdmmc_card_init failed (0x107)` com o cartão fora (esperado) e 8 × `sdmmc_read_blocks failed (0x107)`, ver (4). Só o `rst:` POWERON do reset do `cap.sh`, sem brownout. **(3)** seq 0→60 (61 mensagens), sem buracos nem repetições; `timestamp_ms` igual ao do datalog em todas as seq comuns. **(4)** Sessão do H.2 = 3.ª do `datalog.csv` (seq 0→104, timestamps em …749 ms; as duas primeiras são de tentativas anteriores). Faltam 33 linhas, todas dentro das janelas de ausência pelo log série (do 1.º erro do SD até "cartao remontado"). 25 caem também nas janelas do oplog ("ausente desde" → remontado). As outras 8 (seq 12, 19, 28, 31, 41, 50, 53, 56) coincidem ao ms com os 8 `sdmmc_read_blocks failed (0x107)` (61,2 / 96,2 / 141,2 / 156,2 / 206,2 / 251,2 / 266,2 / 281,2 s), ~5 s depois de uma remontagem: o cartão já estava fora, mas o "ausente desde" do oplog só marca a amostra seguinte. Não aparece nenhum "escrita falhou" no log. O H.1 tem o mesmo padrão (4 × 0x107 na leitura). **(5)** 18/18 entradas "cartao remontado" no oplog (sessão a partir da 2.ª linha "MAIN: cartao montado"), 0 em falta. Comparação e conclusão: ver H.1 vs H.2 abaixo. Evidências: `RF2/remontagem/H.2.log`, `H.2_mqtt.txt`, `H.2.mp4` (720p, sem áudio, a partir do `IMG_3435.MOV`), `H.2_datalog.csv`, `H.2_oplog.txt`, `H.2_montagem.jpg` |
| H.3 | MH com 100 µF + 100 nF entre o pino **3V** do breakout do TFT (saída do LDO de 3,3 V, que também alimenta o microSD) e o GND; Vin **sem** condensadores | Repetir o H.2 (ciclos de ~15 s, ausências de ~5 s) | Os mesmos 5 critérios do H.2; base do critério 1: H.2 3/17 | Log série + `mosquitto_sub` + vídeo + `datalog.csv` e `oplog.txt` do cartão + fotos da montagem | **OK nos 5 critérios** (04/12); a melhoria do critério 1 **não é conclusiva** | PC Windows, captura no WSL, broker no Windows. 18 ciclos no log (21–291 s), todos visíveis no vídeo. Vídeo alinhado com o log pela cor do LED: `t_video ≈ t_serie − 1,85 s`. **(1)** 0/18. O brilho e o contraste da zona do ecrã foram medidos em todos os frames (10/s): os únicos frames sem imagem são os 18 reinícios por software, que começam ~0,3 s depois de "cartao remontado" e duram 0,6–0,8 s (ecrã claro, sem conteúdo). Nenhum preto nem cinzento entre a inserção e a remontagem; confirmado à vista nas folhas de frames de vários ciclos. Pior tempo até o ecrã voltar com as medidas: ~15 s depois da 1.ª inserção, no ciclo 9 (ver 2), e ~8 s no ciclo 6; nos outros, ≤ ~4 s. **(2)** 1/18 ciclos: no ciclo 9 o cartão foi inserido ~3,7 s antes da tentativa das 146,25 s; o init passou, mas a montagem do FAT falhou (`sdmmc_read_blocks failed (0x108)` + `failed to mount card`). O Tiago voltou a assentar o cartão (vídeo: tirou aos ~151,7 s e repôs aos ~156,1 s, no tempo do log) e montou aos 156,27 s. Sem CRC 0x109 nem reboots (só o POWERON do reset). Esperados com o cartão fora: 12 × `sdmmc_read_blocks failed (0x107)`, 19 × init 0x107 e 1 × `sdmmc_write_blocks failed (0x105)` + "escrita falhou" (86,21 s, escrita apanhada pela remoção). **(3)** seq 0→87 (88 mensagens), sem buracos nem repetições; Δ 4941 ms (1.º intervalo, arranque) a 5000 ms; `sensor_status` 0. A 1.ª linha do ficheiro (seq 44) é de antes do reset. **(4)** Sessão do H.3 = 3.ª do `datalog.csv` (a que começa em `0,778`; as anteriores são das tentativas falhadas). seq 0→92: faltam 34 linhas, todas dentro das janelas de ausência do log (do 1.º erro do SD a "cartao remontado"); 0 fora. **(5)** 18/18 entradas "cartao remontado" no `oplog.txt` (as 18 depois da 3.ª linha "MAIN: cartao montado"). **Latência da deteção (pelo vídeo, ±0,5 s):** inserção → "cartao remontado": 0,2–3,1 s em 16/18 ciclos (a remontagem só se tenta ao ritmo das amostras); 6,7 s no ciclo 6 e ~13,7 s no ciclo 9, porque a tentativa seguinte foi ignorada pelo limite de 5 s entre tentativas (a anterior tinha sido às 86,25 e 146,27 s; a amostra seguinte chega 4,95 s depois, `ESP_ERR_NOT_FINISHED`). Remoção → "SD" vermelho: 0,5–5,1 s em 6/18 ciclos e 5,2–7,5 s nos outros 12. Nesses 12, a 1.ª amostra depois de tirar o cartão dá `sdmmc_read_blocks failed (0x107)`, mas não aparece "escrita falhou", o `sd_card_error` não muda e a amostra perde-se sem registo; o erro só se vê na amostra seguinte. É o atraso de uma ronda que o Tiago viu (ciclo 18: 7,0 s). Causa não confirmada no código. Tentativas falhadas antes: arranque sem cartão, captura sem vídeo (22 remontagens, log em `planeamento/logs/s6_h3_tentativa2_sem_video.log`), captura lançada antes de o Tiago estar pronto. Evidências: `RF2/remontagem/H.3.log`, `H.3_mqtt.txt`, `H.3.mp4` (720p, sem áudio, a partir do `IMG_3444.MOV`), `H.3_datalog.csv`, `H.3_oplog.txt`, `H.3_montagem.jpg`, `H.3_montagem_geral.jpg` |
| H.4 | MH (montagem do H.3), firmware com o ADR 0007, `sample_period_s` = 5 | 5 remoções e reposições (tirar, esperar "SD" vermelho, repor, esperar o ecrã) | Deteção em 5/5: "SD" vermelho ≤ 5 s depois de tirar (na amostra seguinte). Remontagem ≤ 5 s depois de repor. Em cada regresso, uma linha "N amostras não escritas no cartão entre t1 e t2 ms" no `oplog.txt`, com o N igual às linhas em falta no `datalog.csv` nessa janela. Ecrã reposto em cada "montado". Sem reboot | Log série + vídeo + `datalog.csv` e `oplog.txt`; nas Notas, a latência de deteção e de remontagem por ciclo | **OK** | 6 remoções (uma a mais). Deteção 6/6 na escrita seguinte: `0x107` → "escrita falhou" → "cartao em falta" 10 ms depois; pelo vídeo, ~1–3 s depois de tirar. Remontagem 6/6 na 3.ª tentativa, ~15 s depois da falha; pelo vídeo, ≤ ~3 s depois de repor (precisão de ~1 s, câmara à mão). Oplog: 4, 4, 4, 4, 4 e 3 amostras não escritas, igual às linhas em falta no `datalog.csv` (seq 6–9, 12–15, 18–21, 24–27, 29–32, 35–37). Ecrã reposto 6/6 ("ecra reiniciado" ~1 s depois de remontar; o ecrã fica branco ~1 s durante o reinício). Sem reboot. MQTT: seq 0–62 sem buracos; o seq 53 chegou 3× por uma queda do Wi-Fi aos 266 s (o router mudou de canal), alheia ao cartão |
| H.5 | Como o H.4, com `sample_period_s` = **60** | 3 remoções e reposições, cada uma a meio de um período | Deteção ≤ 1 período (60 s) depois de tirar, sem verificações entre amostras (nenhum acesso ao cartão no log entre escritas). Remontagem ≤ 5 s depois de repor. Linha das amostras não escritas no oplog | Log série + vídeo + `oplog.txt`; latências nas Notas | **OK** | 3 remoções a meio do período. Deteção 3/3 na escrita seguinte (121, 241 e 361 s); pelo vídeo, ~29, ~25 e ~14 s depois de tirar (< 60 s). Com o cartão montado não há nenhuma linha do cartão no log entre escritas (só a telemetria, uma vez por minuto). Remontagem 3/3 (136, 266 e 381 s); pelo vídeo, ~2 s depois de repor nas duas primeiras. Na 3.ª o cartão entrou mal encaixado: duas montagens com `0x108` (`status 0xff04`, o cartão responde ao init mas a leitura falha), depois de o empurrar montou à tentativa seguinte, ~1,5 s depois. Oplog: 3 linhas de 1 amostra, igual às linhas em falta (seq 2, 4 e 6). Ecrã reposto 3/3. Sem reboot. MQTT: seq 0–10 sem buracos |
| H.6 | MH, cartão com `config.json` válido **fora** da placa; um 2.º cartão (ou o mesmo, editado no PC) com `config.json` inválido | (a) Arrancar sem cartão (valores por omissão, provisionamento), esperar ~10 s, meter o cartão com o `config.json` válido. (b) Repetir com o `config.json` inválido e esperar ~60 s depois do reinício. (c) Arrancar sem cartão, fazer um `config_set` por BLE (ex.: período) e só depois meter o cartão válido | (a) Monta, regista "B1: config.json encontrado, a reiniciar" no oplog e reinicia uma vez; depois do reinício aplica tudo (período, Wi-Fi, URI e o UUID do BLE, visto no nRF Connect) e liga ao broker do ficheiro. (b) Um só reinício; depois fica nos valores por omissão com o cartão montado e **não** volta a reiniciar. (c) **Não** reinicia; mantém a config feita por BLE | Log série + `mosquitto_sub` + `oplog.txt` + captura do nRF Connect | **OK** (UUID: ver notas) | (a) Montou aos 41 s, "B1: config.json encontrado", `rst:0xc` 500 ms depois; no arranque seguinte "arranque depois de um B1" e mais nenhum reinício. Aplicou o ficheiro: Wi-Fi, broker e período de 3 s (MQTT seq 0–25 a cada 3 s); cliente BLE ligado. O UUID `…07BB` do ficheiro **não** foi aplicado: o `ble_service` e o `display` derivam o UUID do `node_id` e o campo `ble_service_uuid` é lido mas nunca usado (`config_get_uuid` sem chamadas). Não é falha do B1, é decisão pendente do grupo. (b) Montou aos 26 s, um só reinício; no arranque seguinte "config.json invalido... A usar valores por omissao", sem novo reinício até ao fim (120 s). LED vermelho fixo sem cartão e vermelho rápido depois (erro de config); o azul do provisionamento não aparece porque o LED dá prioridade ao erro e o TFT não mostra provisionamento (decisão pendente). (c) 1.ª tentativa inválida: escrevi `7` em vez de `v1|7`, o `ble_service` recusa < 4 bytes sem log e houve B1 (correto, nada mudou em RAM). Repetição com `v1|7`: "Parâmetro 1 recebido via BLE: 7" aos 34 s, cartão aos 61 s, **sem** reinício; `datalog.csv` com seq 3–19 a 7000 ms. O 7 fica só em RAM: ao voltar o cartão não é gravado no `config.json` (decisão pendente). Ciclo (build temporário com a montagem do arranque forçada a falhar, cartão sempre metido): 1.º arranque → tarefa monta aos 1,0 s → B1 → 2.º arranque com "B1 desligado" → tarefa monta aos 1,35 s → "B1 desligado: este arranque ja veio de um B1", sem mais reinícios em 90 s. High water mark da tarefa do sd_card (stack 4096 B): mínimo 2512 B livres (dentro do callback do B1); 2532–2644 B depois de "montado", 3228 B depois de "removido" |
| H.7 | MH, firmware com o ADR 0007 | Repetir o H.3 (~15 ciclos) só pelos critérios 2, 4 e 5 | (2) Erros do SD e reboots como no H.3; (4) 0 linhas em falta fora das janelas de ausência e o N das linhas "amostras não escritas" bate com as linhas em falta; (5) uma entrada de regresso no oplog por remontagem | Log série + `datalog.csv` + `oplog.txt` | **OK** | 18 ciclos, alguns rápidos. (2) Só erros 0x107 de cartão ausente (18 leituras, 26 montagens tentadas sem cartão); nenhum 0x108/0x109 ou CRC, nenhum reboot. (4) 18 linhas "amostras não escritas" que somam 44, igual às 44 linhas em falta no `datalog.csv`; as ausências seguidas juntam-se num só buraco no CSV (seq 20–25 = 1 + 3 + 2; 32–36 = 2 + 3; 53–62 = 2 + 2 + 2 + 4); 0 linhas em falta fora das ausências. (5) 18 linhas de regresso para 18 remontagens. Ecrã reposto 18/18. Numa inserção rápida aos 101 s remontou 70 ms depois da falha. MQTT: seq 0–83 sem buracos nem duplicados |

**H.1 vs H.2 (04/12)**

| Critério | H.1 (sem condensadores, 9 ciclos) | H.2 (com condensadores, 17 ciclos) |
|---|---|---|
| 1. Preto entre a inserção e a remontagem | 0/9 | 3/17 (ciclos 2, 4, 6; pior ~10 s) |
| 2. Erros do SD / reboots | 3/9 ciclos (3 × 0x108 na montagem + 1 CRC 0x109) / 0 | 0/17 / 0 |
| 3. seq no MQTT | 0→106 contínuo | 0→60 contínuo |
| 4. Linhas em falta fora das janelas | 0 (19 em falta, todas dentro) | 0 (33 em falta, todas dentro; 8 no 1.º erro de leitura) |
| 5. "cartao remontado" em falta no oplog | 1/9 | 0/18 |

Conclusão: **não há uma diferença que se possa atribuir aos condensadores.** Os dois critérios que mudam vão em sentidos opostos e os dois têm a técnica de inserção à mão como variável não controlada (no H.2 os ciclos foram mais rápidos):
- O critério 2 melhorou: 3/9 → 0/17 (Fisher unilateral p ≈ 0,03). É sugestivo, mas não chega para prova.
- O critério 1 piorou: 0/9 → 3/17 (p ≈ 0,26). Isto é ruído estatístico, mas o sintoma é real, voltou a aparecer com os condensadores no Vin e fica por explicar.

Os condensadores ficam por precaução. O ecrã apagado ao inserir passa a ser um tópico em aberto.

**H.1 vs H.2 vs H.3 (04/12)**

| Critério | H.1 (sem condensadores, 9 ciclos) | H.2 (no Vin, 17 ciclos) | H.3 (no 3V, 18 ciclos) |
|---|---|---|---|
| 1. Preto entre a inserção e a remontagem | 0/9 | 3/17 (pior ~10 s) | 0/18 |
| 2. Erros do SD / reboots | 3/9 ciclos / 0 | 0/17 / 0 | 1/18 (0x108 na montagem) / 0 |
| 3. seq no MQTT | 0→106 contínuo | 0→60 contínuo | 0→87 contínuo |
| 4. Linhas em falta fora das janelas | 0 | 0 | 0 |
| 5. "cartao remontado" em falta no oplog | 1/9 | 0/18 | 0/18 |
| Onde correu | PC Windows | portátil Ubuntu, hotspot | PC Windows |

Conclusão: **o H.3 é compatível com a hipótese, mas não a prova.**
- Critério 1, H.2 contra H.3: 3/17 contra 0/18 dá Fisher unilateral p ≈ 0,10. É uma evidência fraca. Para chegar a p < 0,05 com 0 apagões seriam precisos ~28 ciclos no H.3 (mais ~10).
- O H.1, sem condensadores nenhuns, também deu 0/9. Juntando o H.1 e o H.3, o H.2 é que fica fora do padrão (3/17 contra 0/27, p ≈ 0,05). Os dados não distinguem entre "os condensadores no 3V resolvem" e "no H.2 houve outra causa".
- No H.2 mudou mais do que os condensadores: correu noutro computador, com outra fonte USB a alimentar a placa. Essa variável não foi controlada.
- Os critérios 2 a 5 estão iguais nos três, dentro do ruído.

Decisão do Tiago (04/12): o H.3 fica com 18 ciclos e a incerteza fica documentada aqui.

---

## Bloco I — Zona fixa, páginas e botão BOOT (RF2, RF18, EXTRAS #13, semana 6, executado pelo Tiago)
**Requer:** layout do `planeamento/LAYOUT_ECRA.md` no `display.c` (barras, página 1, página 2, BOOT no GPIO9), Blocos G e H feitos.
**Montagem (MI):** a MH do Bloco H (ecrã, pot, DHT20, cartão com `config.json` válido e `sample_period_s` = **5**), broker no PC. O BOOT é o botão da própria placa (GPIO9).
**Captura:** `cap.sh <s> <log> --reset` em paralelo com `mosquitto_sub.exe -h 192.168.1.207 -t "econode/1019/#" -v`.
**Evidência:** `docs/evidences/RF2/paginas/` com o ID no nome (`I.x.log`, `I.x_mqtt.txt`, `I.x.mp4`, fotos).

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| I.1 | MI | Reset e fotografar o ecrã de arranque | Bate certo com o LAYOUT_ECRA.md: "EcoNode" ciano, "NODE" verde + "1019 (0x03FB)", "UUID" azul + as duas linhas, "v2.0" em baixo à direita, sem barras. ~3 s depois, página 1 com as duas barras | Foto do arranque + foto da página 1 | OK (04/12) | Arranque igual ao layout (EcoNode, NODE 1019 (0x03FB), UUID em duas linhas, v2.0, sem barras); página 1 com as barras, TEMP/HUM, "--:--" e "--/--/----". Fotos tiradas do vídeo: `RF2/paginas/I.1_arranque.jpg`, `I.7_pagina1.jpg` |
| I.2 | MI | 50 toques rápidos no BOOT (cerca de 2 por segundo), a filmar | Cada toque muda uma só página (1 → 2 → 1 …), nunca salta duas. Sem crash nem reboot | Vídeo + log série | OK (04/12) | 50 toques contados pelo Tiago = 50 linhas "pagina N" no log (7,3–23,3 s), sempre alternadas 2→1→2, sem nenhum salto. Um só arranque, sem erros. A 1.ª tentativa falhou porque se carregou no RST em vez do BOOT (169 resets `POWERON`, log em `planeamento/logs/s6_paginas_botao_rst.log`). Evidências: `RF2/paginas/I.1-I.5.log`, `I.1-I.5.mp4` |
| I.3 | Durante o I.2 | Comparar o `mosquitto_sub` com o log série | `seq` contínuo, Δ`timestamp_ms` = 5000 ± 50 ms (RNF1): o botão não atrasa a aquisição | Saída do `mosquitto_sub` + pior Δ | OK (04/12) | 24 mensagens, seq 0→23 sem buracos, todos os Δ a 5000 ms, `sensor_status` 0. Evidência: `RF2/paginas/I.1-I.5_mqtt.txt` |
| I.4 | MI | Ir à página 2 e não tocar em nada durante 35 s | Volta sozinha à página 1 ao fim de ~30 s | Vídeo com o tempo + log série | OK (04/12) | Toque aos 36,6 s (página 2), volta sozinha à página 1 aos 66,6 s (30,0 s). No I.6 também: 14,0 s → 44,4 s |
| I.5 | MI | Manter o BOOT carregado ≥ 1 s e largar | Não muda de página (pressão longa reservada) | Vídeo | OK (04/12) | Pressão longa entre os toques do I.2 e o do I.4: nenhuma linha "pagina" no log nesse intervalo (23,3–36,6 s) |
| I.6 | MI, na página 2 | Tirar o cartão, esperar "SD" vermelho, repor | O ecrã recupera **na página 2** (não volta à 1) e as barras reaparecem | Vídeo + linhas "cartao remontado" e "ecra reiniciado" do log | OK (04/12) | Página 2 aos 14,0 s, "cartao remontado" aos 36,3 s, "ecra reiniciado" aos 37,4 s: voltou na página 2 com as barras (visto pelo Tiago). Evidências: `RF2/paginas/I.6.log`, `I.6.mp4` |
| I.7 | Durante todos os anteriores | Olhar para as barras | As linhas cinzentas em y=11 e y=68 e os itens das barras nunca desaparecem nem ficam com restos de texto ao mudar de página | Fotos das duas páginas | OK (04/12) | Barras sempre visíveis, sem restos de texto ao mudar de página (visto pelo Tiago e nas fotos). Fotos: `RF2/paginas/I.7_pagina1.jpg`, `I.7_pagina2.jpg` |

---

## Bloco J — Alterações por BLE sem cartão, UUID e provisionamento no LED e no TFT (RF2, RF3, RF7, RF10, semana 8, executado pelo Tiago)
**Requer:** `config.c` fases 4 e 5 (máscara `ram_changed` e junção com o `config.json`, UUID contra o `node_id`), `led.c` com os padrões de provisionamento, `display.c` fase 6 ("PROV").
**Montagem (MJ):** a MI do Bloco I, sem broker (o MQTT a falhar não interessa aqui). Escritas BLE com o nRF Connect na característica do período (`E0C0DE01`, formato `v1|<valor>`). O `config.json` final é verificado pelo Tiago no PC (o Claude não o lê).
**Captura:** `cap.sh <s> <log> --reset`.
**Evidência:** `docs/evidences/RF7/juncao_ble/`, `RF7/J.5_uuid_errado.log`, `RF2/J.6_prov_pagina1.jpg`, `RF3/J.7_*.mp4`.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| J.1 | MJ, sem cartão | Arrancar sem cartão, `v1\|10`, meter o cartão, `v1\|5` | É o cenário do bug: o ficheiro fica com o período em 5 e o SSID e a password intactos; o Wi-Fi liga ao meter o cartão | Log série + `config.json` no PC | OK (05/12) | `v1\|10` sem cartão fica só em RAM. Ao meter o cartão: "alteracoes feitas sem cartao gravadas no config.json", SSID e password adotados do ficheiro, Wi-Fi ligado 3,7 s depois. `v1\|5` gravado. Ficheiro confirmado no PC. O `wifi_manager` reinicia a ligação duas vezes (um aviso por SSID e outro por password): dois "sta is connecting, cannot set config", sem efeito. Commit 9a02baa |
| J.2 | MJ, cartão sem `config.json` | Arrancar, `v1\|5` | Sem ficheiro válido grava-se a RAM inteira: `config.json` novo, período 5, SSID vazio | Log série + `config.json` no PC | OK (05/12) | "config.json em falta", `v1\|5` gravado; ficheiro novo com o período em 5 e sem SSID nem password (confirmado no PC). O log tem dois arranques (o 1.º sem o cartão metido) |
| J.3 | MJ, cartão com `config.json` | Arrancar, `v1\|10`, `v1\|5` | Caso normal: as duas escritas gravadas, SSID e password intactos | Log série + `config.json` no PC | OK (05/12) | Config lida no arranque, Wi-Fi ligado, as duas escritas sem aviso de falha; ficheiro confirmado no PC |
| J.4 | MJ, sem cartão, `config.json` só com `{` | Arrancar, meter o cartão (B1), tirar, repor o `config.json` bom no PC, meter, `v1\|5` | Com o cartão montado e a RAM nos valores por omissão (B1 desligado), a escrita junta-se ao ficheiro válido em vez de o apagar | Log série + `config.json` no PC | OK (06/12) | B1 aos 16,1 s; o arranque seguinte tem o B1 desligado e "config.json invalido". O cartão volta aos 86,6 s sem reinício ("B1 desligado"). `v1\|5` aos 107,3 s e Wi-Fi ligado aos 111,3 s com o SSID do ficheiro; ficheiro confirmado no PC |
| J.5 | MJ, `ble_service_uuid` = `...03FC` | Arrancar | Aviso no log e no oplog; usa-se o UUID derivado do `node_id` e a config não é rejeitada | Log série + oplog | OK (06/12) | "ble_service_uuid ...03FC nao bate com o node_id 1019, a usar ...03FB"; Wi-Fi ligado; linha no oplog confirmada pelo Tiago. UUID reposto no fim |
| J.6 | Durante o J.1 | Fotografar a página 1 em provisionamento | "PROV" em azul claro entre TEMP e HUM, legível | Foto | OK (05/12) | `RF2/J.6_prov_pagina1.jpg` |
| J.7 | MJ, três arranques | Filmar o LED: sem cartão; `config.json` só com `{`; cartão sem `config.json` | Azul, azul, pausa, vermelho; azul, pausa, vermelho, vermelho; azul, azul, pausa (ciclo de 2,4 s) | Vídeos | OK (06/12) | `J.7_prov_sem_cartao.mp4`, `J.7_prov_config_invalida.mp4` (commit 09c0afa). `J.7_prov_sem_erro.mp4` e `J.7_prov_sem_cartao_v1.mp4` foram filmados com a versão anterior (ciclo de 2,0 s, um só padrão de erro); o padrão sem erro é igual |

---

## Bloco K — Fila persistente no cartão, `seq` entre arranques e registo com UTC (RF17, RF4′, semana 8, executado pelo Tiago)
**Requer:** `sd_datalog.c` fases 5 e 6 (registo novo, `queue.idx`), `sensor.c` com o `seq` em NVS. K.1 a K.7 não dependem da telemetria. K.4 a K.7 usam um firmware de teste (não vai para o repo): uma tarefa que faz `peek` e `ack` a partir dos 20 s (8 s no K.6 e seguintes) e acerta o relógio aos 30 s, a fazer de telemetria e de SNTP. K.8 a K.10 só se correm quando a telemetria do Dinis usar a fila.
**Montagem (MK):** a MJ. O conteúdo do cartão (`datalog.csv`, `datalog_v1.csv`, `queue.idx`, `oplog.txt`) é verificado pelo Tiago no PC; o `config.json` nunca se copia.
**Captura:** `cap.sh <s> <log> --reset`.
**Evidência:** `docs/evidences/RF4/fila/`.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| K.1 | MK, cartão com o `datalog.csv` antigo (RF4) | Arrancar e deixar 20 s | O ficheiro antigo passa a `datalog_v1.csv`, inteiro; o `datalog.csv` novo começa pelo cabeçalho `seq,utc,uptime_ms,boot_id,...`; aviso no log e no oplog; `queue.idx` criado | Log série + ficheiros no PC | OK (06/12) | Oplog: "datalog.csv de outro formato, guardado como datalog_v1.csv". No cartão: `datalog_v1.csv` com 377 KB e o cabeçalho do RF4, `datalog.csv` novo a começar pelo cabeçalho do RF4′. O arranque em que isto aconteceu (o primeiro depois de gravar) não ficou capturado: a prova é o oplog (`K.1_K.5a_oplog.txt`) |
| K.2 | MK | Três arranques seguidos de 20 s (dois `--reset`), sem ninguém a confirmar | "fila: N por entregar" cresce de arranque para arranque e o cursor não muda: os registos e o cursor sobrevivem ao reinício | Log série | OK (06/12) | "fila: 2 por entregar", depois 7 e 12, sempre "cursor no byte 72" (`K.2_K.3_tres_arranques.log`) |
| K.3 | Os três arranques do K.2 | Ver "seq comeca em" e a coluna `seq` do `datalog.csv` | O `seq` começa em múltiplos de 100, sempre acima do último usado; nenhum `seq` repetido no ficheiro; `boot_id` sobe 1 por arranque | Log série + `datalog.csv` no PC | OK (06/12) | "seq comeca em" 100, 200 e 300. No `K.3_datalog.csv` (317 registos, 51 arranques): nenhum `seq` repetido, sempre crescente, um bloco de 100 por arranque. Dois arranques sem registos (reset antes da primeira amostra) saltam o bloco e o `boot_id` |
| K.4 | MK, firmware de teste | Arrancar e deixar 60 s | Registos com `utc` vazio até aos 30 s e com hora ISO 8601 depois; o `peek` devolve os dois tipos; os `ack` avançam o cursor até a fila ficar vazia | Log série + `datalog.csv` no PC | OK (06/12) | `utc` vazio até aos 30 s e `2026-12-06T15:00:00Z`, `...:05Z`, ... depois (relógio acertado pela tarefa de teste). 41 registos de 5 arranques entregues por ordem de `seq`. Cada `ack` demora 32 a 39 ms (`K.4_utc.log`) |
| K.5 | MK, firmware de teste | (a) apagar o `queue.idx` no PC e arrancar; (b) escrever lixo no `queue.idx` e arrancar; (c) deixar só um `queue.new` válido e arrancar | (a) e (b): aviso "queue.idx em falta ou invalido", a fila recomeça do primeiro registo e nenhum se perde. (c): o `queue.new` é adotado sem aviso | Log série | OK (06/12) | (a) `queue.idx` apagado: aviso no oplog e fila coerente a seguir (o arranque não ficou capturado, `K.1_K.5a_oplog.txt`). (b) lixo no `queue.idx`, cartão metido com a placa ligada: aviso, "fila: 317 por entregar, cursor no byte 72" e os 317 registos entregues por ordem; os `ack` demoraram 32 a 90 ms, com uma série de seis entre 217 e 323 ms (`K.5b_queue_idx_corrompido.log`). (c) `queue.idx` antigo (`13599,5302`) e `queue.new` mais recente (`13744,5307`): sem aviso, "fila: 5 por entregar, cursor no byte 13744", e o arranque seguinte mantém o cursor (`K.5c_queue_new_valido.log`). Os ficheiros foram preparados no PC |
| K.6 | MK, firmware de teste | Reiniciar a placa a meio dos `ack` (25 vezes, por script) e cortar a alimentação (tirar o USB) 3 vezes | Em todos os arranques o cursor é válido (sem recomeçar do início); o primeiro `peek` é o registo seguinte ao último confirmado ou esse mesmo (no máximo um repetido); nunca salta um registo | Log série dos arranques | OK (06/12) | 25 resets pelo EN a meio dos `ack` (script que reinicia 0 a 45 ms depois de ver um `peek`): nunca saltou um registo, 3 repetidos, nenhum cursor inválido (`K.6_resets_nos_acks.log`). Limite: o cartão manteve a alimentação. 3 cortes reais (cabo USB) feitos à mão, sem acertar de propósito na gravação: sem avisos de cursor inválido nem de linha incompleta no oplog |
| K.7 | MK, firmware de teste | Tirar o cartão 20 s e voltar a meter | Com o cartão fora o `peek` devolve "sem cartão" e as amostras contam como não escritas; ao voltar, "fila: N por entregar" com o mesmo cursor de antes | Log série | OK (06/12) | A tarefa de teste a confirmar. Cartão fora aos 22,4 s: foi o `peek` que detetou a falta, e passou a devolver `ESP_ERR_INVALID_STATE`. Cartão de volta aos 67,7 s: "fila: 0 por entregar, cursor no byte 8487", o cursor do último `ack` (`K.7_cartao_fora.log`) |
| K.8 | MK, telemetria com a fila (Dinis) | Desligar o broker 5 min com período de 1 s e voltar a ligar | Todas as amostras chegam por ordem de `seq`, sem buracos dentro do mesmo `boot_id` (mais de 64, o limite da fila em RAM) | Log série + captura do broker | pendente | Só depois da parte do Dinis |
| K.9 | MK, telemetria com a fila (Dinis) | Com o broker desligado, reiniciar o nó e só depois ligar o broker | As amostras de antes do reinício são entregues primeiro; no máximo um duplicado | Log série + captura do broker | pendente | Só depois da parte do Dinis |
| K.10 | MK, telemetria com a fila (Dinis) | Tirar o cartão com o broker desligado 30 s; voltar a meter | Sem cartão as amostras vão para a fila em RAM e as perdas ficam no oplog; ao voltar o cartão, primeiro sai a RAM e depois o cartão | Log série + oplog | pendente | Só depois da parte do Dinis |

---

## Bloco L — Configuração: gravação atómica, `config_apply` e janela de 60 s (RF7′, semana 8, executado pelo Tiago)
**Requer:** `config.c` fases 6 e 7. L.2 a L.4, L.7, L.10 e L.12 usam um firmware de teste (não vai para o repo): a telemetria chama `config_network_confirmed()` quando liga ao broker, que é a linha que o Dinis ainda tem de pôr, e a reversão regista a stack livre da tarefa do `esp_timer`.
**Montagem (ML):** a MK, com o broker de teste a correr no PC (`dashboard/mosquitto.conf`). Escritas BLE com o nRF Connect, formato `v1|<valor>`: período, SSID, password. O `config.json` nunca se copia nem se lê; no L.5 e no L.6 só se renomeia ou se cria o `config.tmp`.
**Captura:** `cap.sh <s> <log> --reset`.
**Evidência:** `docs/evidences/RF7p/`.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| L.1 | ML | `v1\|10` no período | Aplica e grava logo, sem janela; as amostras passam a sair de 10 em 10 s | Log série | OK (06/12) | `v1\|10` aos 39,9 s, sem janela; as amostras passaram a sair de 10 em 10 s (`L.1_L.2_L.7_periodo_reversao_recusa.log`) |
| L.2 | ML, depois de "config_network_confirmed chamada" | SSID `v1\|rede_errada` e password `v1\|12345678` | A escrita do SSID não muda nada; a da password abre a janela ("alteracao de rede em teste durante 60 s") e o Wi-Fi desliga; aos 60 s "revertida" e o Wi-Fi volta a ligar à rede anterior. O `config.json` nunca mudou: o arranque seguinte liga com a rede anterior | Log série | OK (06/12) | SSID aos 71,4 s sem efeito; password aos 83,2 s: "alteracao de rede em teste durante 60 s" e o Wi-Fi cai; aos 143,2 s (60 s exatos) "revertida" e o Wi-Fi volta em 3,7 s. Depois da reversão a tarefa do `esp_timer` ficou com 3080 B de stack livres. O `wifi_manager` reinicia a ligação duas vezes (um aviso por SSID e outro por password) |
| L.3 | ML | SSID e password certos por BLE | Abre a janela, o Wi-Fi e o broker voltam a ligar e sai "alteracao de rede confirmada e gravada" antes dos 60 s | Log série | OK (06/12) | SSID aos 31,9 s fica à espera; password aos 47,9 s abre a janela; Wi-Fi aos 56,6 s, broker aos 58,1 s e "alteracao de rede confirmada e gravada" aos 58,2 s. O arranque seguinte lê a config e liga (`L.4_L.3_reset_na_janela_e_confirmacao.log`) |
| L.4 | ML | Abrir a janela como no L.2 e fazer reset aos 20 s | Arranca com a configuração anterior e liga; não há reversão a fazer | Log série | OK (06/12) | Janela aberta aos 34,9 s, reset aos 60 s; o nó arranca com a configuração anterior e liga ao Wi-Fi e ao broker em 6 s |
| L.5 | ML, cartão no PC: `config.json` renomeado para `config.tmp` | Meter o cartão com a placa ligada; depois um reset | "config.json recuperado do config.tmp"; no reset a config é lida e o nó liga | Log série | OK (06/12) | "config.json recuperado do config.tmp" ao montar o cartão; no reset a config é lida e o nó liga (`L.5_config_tmp_valido.log`). A recuperação correu no caminho da remontagem; no `config_init` é a mesma função, mas esse caminho não ficou exercitado |
| L.6 | ML, cartão no PC: `config.tmp` só com `{` ao lado do `config.json` bom | Meter o cartão com a placa ligada; depois um reset | "config.tmp de uma gravacao interrompida apagado, vale o config.json"; no reset a config é lida e o nó liga | Log série | OK (06/12) | "config.tmp de uma gravacao interrompida apagado, vale o config.json" ao montar o cartão; no reset o nó liga (`L.6_config_tmp_estragado.log`) |
| L.7 | Durante a janela do L.2 | `v1\|7` no período | Recusado: "Valor rejeitado pelo módulo config (err=ESP_ERR_INVALID_STATE)", o período não muda | Log série | OK (06/12) | `v1\|7` aos 102,5 s, dentro da janela: "Valor rejeitado pelo módulo config (err=ESP_ERR_INVALID_STATE)"; o período ficou em 10 |
| L.8 | ML, cartão no PC: `config.json` renomeado para `config.tmp`; placa presa em reset enquanto se mete o cartão | Largar o reset | A placa ARRANCA com o cartão nesse estado: "config.json recuperado do config.tmp" no `config_init`, a config é lida e o nó liga | Log série | OK (06/12) | Placa presa em reset 45 s enquanto se meteu o cartão. No arranque: "cartao montado" aos 636 ms, "config.json recuperado do config.tmp" aos 676 ms, Wi-Fi aos 5,0 s e broker a seguir (`L.8_arranque_config_tmp_valido.log`) |
| L.9 | ML, cartão no PC: `config.tmp` só com `{` ao lado do `config.json`; placa presa em reset enquanto se mete o cartão | Largar o reset | "config.tmp de uma gravacao interrompida apagado, vale o config.json" no `config_init`; a config é lida e o nó liga | Log série | OK (06/12) | No arranque: "config.tmp de uma gravacao interrompida apagado, vale o config.json" aos 656 ms, Wi-Fi aos 4,6 s e broker a seguir (`L.9_arranque_config_tmp_estragado.log`) |
| L.10 | ML, firmware de teste: aos 30 s uma tarefa chama `config_apply` duas vezes | (a) URI `coaps://` com `dtls_psk` vazia no pedido; (b) URI `coaps://` com `dtls_psk` no mesmo pedido | (a) `ESP_ERR_INVALID_ARG`, nada muda. (b) `ESP_OK` e a janela abre; sem servidor DTLS, é revertida aos 60 s e `config_last_revert()` devolve os bits do URI e da PSK (0x18) | Log série | OK (06/12) | (a) "coaps:// recusado: dtls_psk obrigatoria", `ESP_ERR_INVALID_ARG`, janela fechada. (b) `ESP_OK`, janela aberta; reversão aos 60 s exatos, `config_last_revert` = 0x18 e segunda leitura 0. Durante a janela do `coaps://`, sem servidor DTLS, a `telemetry_task` disparou o watchdog de tarefas de 5 em 5 s, dos 69 s até à reversão, sem reiniciar o nó: problema da telemetria, reproduzido em três capturas (`L.10_L.11_coaps_e_ssid_descartado.log`) |
| L.11 | ML | SSID `v1\|outra_rede` por BLE e desligar o nRF Connect sem escrever a password | "SSID escrito por BLE descartado: o cliente desligou sem escrever a password", no log e no oplog; a config fica igual | Log série | OK (06/12) | SSID aos 196,7 s, cliente desligado aos 201,6 s: "SSID escrito por BLE descartado: o cliente desligou sem escrever a password" |
| L.12 | ML, firmware de teste | Repetir o L.2 (SSID e password errados) | Na reversão `config_last_revert()` devolve os bits do SSID e da password (0x06) e a segunda leitura devolve 0 | Log série | OK (06/12) | Password aos 127,6 s abre a janela; "revertida" aos 187,6 s; `config_last_revert` = 0x06 e segunda leitura 0; Wi-Fi de volta 3,7 s depois (`L.12_last_revert.log`). Duas tentativas falhadas antes: uma password recusada como inválida (valor não visível no log) e uma captura sem ligação BLE |

---

## Bloco M — Leituras por confirmar e perdas do cartão no ecrã (RF18, semana 8, executado pelo Tiago)
**Requer:** `system_status` com os contadores, `sd_datalog.c` fases 7 e 8, `display.c` com o `Pend` e o `Perdas SD`. M.2 usa uma linha temporária na telemetria (não vai para o repo) que escreve a fila em RAM no `system_status`; é a chamada que o Dinis ainda tem de pôr.
**O que mudou durante os testes (06/12):** a primeira versão mostrava `Pend` = RAM + cartão e `Fila SD N` na página 2. Como a telemetria ainda não confirma as entregas na fila do cartão, esse número só cresce (4060 no M.2), por isso o Tiago decidiu: o `Pend` mostra só a fila em RAM, e a linha da página 2 passa a `Perdas SD N`, as leituras que não ficaram gravadas no cartão desde o arranque.
**Montagem (MM):** a ML, com o broker de teste a correr no PC. `Pend` está na zona fixa, em baixo à esquerda; `Perdas SD` está na página 2 (um toque no botão BOOT).
**Captura:** `cap.sh <s> <log> --reset`, mais o que o Tiago vê no ecrã.
**Evidência:** `docs/evidences/RF18/`.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| M.1 | MM, firmware do repo (1.ª versão) | Arrancar e ver as duas páginas | `Pend --` (a telemetria ainda não escreve a parte dela); `Fila SD N` na página 2, a subir 1 a cada amostra | Ecrã + log série | OK (06/12) | Visto pelo Tiago: `Pend --` e `Fila SD 3557`; o arranque tinha sido com "fila: 3360 por entregar" cerca de 16 min antes (197 amostras a 5 s). A linha `Fila SD` saiu depois |
| M.2 | MM, linha temporária, broker parado 40 s (1.ª versão) | Ver o `Pend` e voltar a ligar o broker | A fila em RAM sobe 1 a cada amostra com o broker em baixo e volta a 0 quando ele regressa | Ecrã + log série | OK (06/12) | Log: `pending_ram` de 1 a 10 em 46 s, broker de volta aos 47,3 s e as 10 confirmadas em 0,2 s. No ecrã o `Pend` estava nos 4060, por somar a fila do cartão: foi o que levou à mudança (`M.2_broker_parado.log`) |
| M.3 | MM, linha temporária | Tirar o cartão durante 30 s, na página 2 | `Perdas SD 0` antes; com o cartão fora sobe 1 a cada amostra; o `Pend` não muda por causa do cartão | Ecrã + log série | OK (06/12) | Cartão fora dos 21,2 s aos 51,5 s. `Perdas SD` subiu até 7, visto pelo Tiago; bate com as 7 amostras medidas com o cartão fora (21, 26, 31, 36, 41, 46 e 51 s) (`M.3_M.4_perdas_sd.log`) |
| M.4 | Depois do M.3 | Voltar a meter o cartão | O `Perdas SD` fica no valor a que chegou; o oplog regista as mesmas N amostras não escritas | Ecrã + log série | OK (06/12) | Com o cartão de volta o `Perdas SD` ficou em 7, visto pelo Tiago. A fila do cartão foi relida 1,06 s depois da remontagem ("fila: 4418 por entregar"), 4 a mais do que no arranque: nenhuma das amostras medidas com o cartão fora foi gravada |
| M.5 | MM (1.ª versão) | Anotar o `Fila SD`, fazer reset e ver o arranque | A fila do cartão continua do valor anterior (vem do `queue.idx`) | Log série | OK (06/12) | `Fila SD 3557` no ecrã; depois do reset "fila: 3564 por entregar, cursor no byte 13744" (mais 7 amostras em 35 s). Não foi confirmado no ecrã depois do reset |
| M.6 | MM, linha temporária, versão final | Parar o broker 30 s e voltar a ligar | `Pend 0` com rede; sobe 1 a cada amostra com o broker parado; volta a 0 quando o broker regressa | Ecrã + log série | OK (06/12) | Broker parado: `pending_ram` até 13; broker de volta aos 194,0 s e as 13 confirmadas em 0,2 s. O Tiago viu o `Pend` subir e voltar a 0. A captura começou com a fila já em 6, porque o broker parou cerca de 26 s antes (`M.6_M.7_pend_e_reset.log`). Repetido para a foto `M.6_pend_broker_parado.jpg`: `Pend 4` com o `seq` #12726 e o MQTT a cinzento; no log a amostra mais antiga por confirmar era a 12723, por isso as 4 pendentes são da 12723 à 12726 (`M.6_foto_pend_broker_parado.log`) |
| M.7 | MM, depois do M.3 | Reset | `Perdas SD` volta a 0 (conta desde o arranque) | Ecrã | OK (06/12) | Depois do reset o `Perdas SD` voltou a 0, visto pelo Tiago |
| M.8 | MM, firmware final com linhas temporárias (cada acordar da tarefa do `sd_datalog` e a folga da stack) | Tirar o cartão 20 s e voltar a meter | A fila do cartão é relida logo a seguir a "cartao remontado" (medir o intervalo); a tarefa só acorda por amostra ou pelo aviso do cartão, sem acordares periódicos; folga da stack acima de 512 B | Log série | OK (06/12) | Cartão fora dos 21,7 s aos 41,9 s. A tarefa acordou pelo aviso no mesmo milissegundo de "cartao remontado" (41,903 s) e a fila ficou lida aos 42,243 s: 340 ms. Em 62 s acordou 13 vezes por amostra (de 5 em 5 s) e 1 vez pelo aviso, mais nada. Stack livre: 2716 B, e 2640 B no mínimo depois de reler a fila (de 4096); não é preciso aumentar. O reset da captura apanhou a falha intermitente do cartão no arranque (`ESP_ERR_TIMEOUT`); o nó remontou aos 21 s e reiniciou sozinho (B1), por isso o log tem dois arranques e o teste correu no segundo (`M.8_M.9_aviso_do_cartao_e_stack.log`) |
| M.9 | Na mesma captura do M.8 | Ver o `Perdas SD` na página 2 antes, durante e depois | Repetição do M.3 e do M.4 com o firmware final: sobe 1 por amostra com o cartão fora e mantém-se ao voltar | Foto + log série | OK (06/12) | `Perdas SD 5`, visto pelo Tiago, igual às 5 amostras não gravadas (21, 26, 31, 36 e 41 s); manteve-se com o cartão de volta. A fila passou de 4869 para 4873. Foto `perdas_sd_cartao_fora.jpg`: mostra `Perdas SD 7` e o `seq` #12545, por isso foi tirada num outro tirar de cartão, no arranque anterior ao da captura, já com o firmware final |

---

## Bloco N — Corte de energia a meio da gravação do `config.json` (RF7′, semana 8, executado pelo Tiago)
**Requer:** firmware de teste, compilado com `CONFIG_ECONODE_TEST_POWERCUT=y` (`sdkconfig.powercut`) numa pasta de build à parte: grava o `config.json` em ciclo (período a alternar entre 7 e 11 s, uma gravação a cada 400 ms, a primeira 1,5 s depois do arranque), marca cada gravação em dois GPIO e regista o resultado do `config_init` em cada arranque. Script `tools/powercut.py` com o `ppk2-api`, a correr no Windows.
**Montagem (MN):** a MM, com o **USB da placa desligado** durante os cortes (senão alimenta a placa). PPK2 em modo source meter a 5,0 V, com os dois cabos USB ligados ao PC; o cabo de dados tem de ser direto (com um adaptador USB-C só chegavam 32 000 amostras por segundo). O GND de potência é o que fica ao lado do VOUT.

| PPK2 | Placa |
|---|---|
| VOUT | pino 5V |
| GND | GND |
| Porta lógica VCC | 3V3 |
| Porta lógica GND | GND |
| D0 | GPIO2 ("a gravar": a 1 do `fopen` do `config.tmp` ao fim do `rename`) |
| D1 | GPIO1 ("fase": troca de nível em cada passo: fsync, fclose, remove, rename, fim) |

**Passos:**
1. Cartão no PC: cópia dos ficheiros (o `config.json` é copiado pelo Tiago, nunca pelo Claude). Cartão de volta à placa.
2. Gravar o firmware de teste por USB e confirmar no log série que grava em ciclo. Desligar o USB da placa.
3. `powercut.py calibrar --saves 5`: mede quanto dura uma gravação e cada passo.
4. `powercut.py cortar --cycles 50 --lead-ms -6`: em cada ciclo liga a saída, usa a primeira gravação para acertar o relógio e corta na seguinte, com um atraso sorteado que cobre a gravação toda; espera 1 s e volta a ligar. O script vê os dados com cerca de 50 ms de atraso, por isso não consegue cortar dentro da gravação que acabou de ver.
5. Cartão no PC: ler o oplog (uma linha "POWERCUT arranque: ..." por arranque), cruzar com o `cortes.csv` e correr a verificação do sistema de ficheiros só em leitura.
6. Repor o firmware do repo e o período em 5 s.

**Critério:** nos arranques que se seguem aos cortes, nenhum com "SEM CONFIG VALIDA"; todos com o período 7 ou 11. Contam-se à parte os `config.tmp` promovidos, os apagados e as falhas de montagem do cartão no arranque.
**Evidência:** `docs/evidences/RF7p/powercut/`.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| N.1 | MN | Calibração: 5 gravações sem corte | Duração de uma gravação e de cada passo; o D1 troca 5 vezes por gravação | `calibracao.json` | OK (07/12) | 6 gravações sem corte: 37,9 ms cada, uma a cada 430 ms; escrita do tmp 8,2 ms, fsync 9,6 ms, fclose 0,1 ms, remove 9,1 ms, rename 10,2 ms; o D1 trocou 5 vezes em todas. Arranque a frio até à primeira gravação: 2,16 s |
| N.2 | MN | 50 cortes com atraso sorteado | Cortes espalhados pelos passos da gravação; a placa desliga em todos | `cortes.csv`, três traços | OK (07/12) | 50 cortes: 41 a meio de uma gravação (9 escrita do tmp, 11 fsync, 12 remove, 9 rename) e 9 entre gravações. O cartão montou em todos os arranques a frio (2,17 a 2,24 s). Além dos 50 houve 7 cortes de ensaio e 2 de diagnóstico. Traços dos ciclos 1 e 25 |
| N.3 | Cartão no PC | Ler o oplog e cruzar com o `cortes.csv` | 0 arranques sem config válida; período sempre 7 ou 11 | Resumo do oplog | OK (07/12) | Nos 50 arranques seguintes: config sempre válida, período 7 (26) ou 11 (24), 0 "SEM CONFIG VALIDA". Por fase: escrita do tmp → tmp apagado 8, intacto 1; fsync → tmp apagado 11; remove → tmp apagado 5, tmp promovido 7; rename → tmp promovido 7, intacto 2; entre gravações → intacto 9. No total o firmware de teste arrancou 152 vezes neste cartão, todas com config válida (28 tmp apagado, 14 tmp promovido) |
| N.4 | Cartão no PC | Verificação do sistema de ficheiros, só em leitura | Sem ficheiros cruzados; registar os clusters perdidos, se houver | Saída da verificação | OK (07/12) | `chkdsk I:` sem corrigir. Antes: 2 cadeias perdidas (64 KB), de testes anteriores. Depois: 4 cadeias perdidas (128 KB). Sem ficheiros cruzados |

---

## Bloco O — Consumo de referência para o RNF8 (semana 8, executado pelo Tiago)
**Para quê:** o RNF8 pede a corrente média com o período de 60 s e um perfil de consumo com os patamares e o estado do sistema em cada um. Mede-se primeiro a referência (tag `rnf8-ref`, commit d0dc0d0) e repete-se na v2.0 **nas mesmas condições**; a meta da v2.0 é 20 % da média da referência.
**Montagem (MO):** a MN do bloco N. PPK2 em modo source meter a 5,0 V no pino 5V, GND ao lado do VOUT, **USB da placa desligado**, cabo de dados do PPK2 direto (sem adaptador). Os fios da porta lógica ficam ligados como no bloco N (VCC → 3V3, GND, D0 → GPIO2, D1 → GPIO1), tanto na referência como na v2.0, para a carga ser a mesma.

**Condições (têm de ser as mesmas nas duas medições):**

| Condição | Valor |
|---|---|
| Tensão | 5,0 V no pino 5V (PPK2, modo fonte) |
| Transporte | `mqtt://192.168.1.207:1883`, broker do PC a responder |
| Período de amostragem | 60 s |
| Rede Wi-Fi | a de casa, a do `config.json` |
| Posição | placa no mesmo sítio, à mesma distância do router |
| Potenciómetro | no máximo, encostado ao fim |
| Cartão | inserido |
| BLE | a anunciar, sem cliente ligado |
| Duração | 2 min de aquecimento depois da primeira mensagem de telemetria, 30 min medidos |

**Passos:**
1. Com o firmware da v2: `v1|60` por BLE. Cartão no PC: copiar tudo para uma pasta **fora dos repos** (`C:\Users\tiago\Documents\econode_cartao_v2`); o Claude compara por tamanho e hash e deixa no cartão só o `config.json` (a v1.0 escreve o `datalog.csv` no formato antigo e estragava a fila da v2). Na medição da v2.0 este passo não é preciso.
2. Cartão na placa, USB ligado: cópia da partição NVS (`esptool read_flash 0x9000 0x6000`; apagar a cópia no fim, porque guarda as credenciais do Wi-Fi), gravar o firmware a medir **sem apagar a flash** e confirmar no log série que liga ao broker e publica de 60 em 60 s.
3. Desligar o USB da placa, potenciómetro no máximo, sem cliente BLE.
4. `rnf8_measure.py medir --port COM3 --out <pasta>`: liga a placa, espera pela primeira mensagem, aquece 2 min e mede 30 min. Não mexer na placa nem no router.
5. `rnf8_measure.py analisar`: resumo, patamares e gráficos para `docs/evidences/RNF8/<versão>/`.
6. Repor o firmware do master (sem apagar a flash) e os ficheiros do cartão; confirmar os hashes e que o `seq` continua acima do último de antes.

**Evidência:** `docs/evidences/RNF8/v1/` (o reduzido); os ficheiros grandes ficam em `planeamento/logs/s8_O_rnf8/`.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| O.1 | MO, tag `rnf8-ref` | Medição de 30 min | Corrente média, mínimo, máximo e os patamares identificados | `resumo.json`, gráficos, tabela de patamares | OK (07/12) | **82,41 mA** de média em 30 min (180 000 767 amostras, sem perdas), 412 mW a 5,0 V, mínimo 57,1 mA, máximo 437,6 mA, 30 mensagens de telemetria. Meta da v2.0: **16,48 mA**. Patamares: base 74,2 mA (79 % do tempo, 90 % da média); rádio Wi-Fi à escuta a 106 mA, 30 a 50 ms de 102,4 em 102,4 ms (7,8 mA); anúncios BLE com picos de 263 mA de 65,8 em 65,8 ms (0,5 mA); amostra de 60 em 60 s (0,83 mA). Arranque a frio pelo PPK2: a primeira mensagem só chegou aos 104,6 s e a primeira leitura do sensor falhou, as duas fora da janela medida. O sítio da placa e a distância ao router ficam por registar pelo Tiago |
| O.2 | Depois do O.1 | Repor a v2 e o cartão | Hashes do `config.json`, do `datalog.csv` e do `queue.idx` iguais aos de antes; NVS intacta; `seq` acima de 21042 | Log série + hashes | OK (07/12) | Os cinco ficheiros do cartão iguais aos de antes por tamanho e sha256. Master gravado sem apagar a flash (binário de 1 773 456 B): "seq comeca em 21200" (o último de antes era 21042), "fila: 6522 por entregar, cursor no byte 13744", Wi-Fi e broker ligados. A NVS manteve as chaves do `econode`; a v1.0 só mexeu nas entradas do Wi-Fi e do BLE. As cópias da NVS foram apagadas no fim, porque guardam as credenciais do Wi-Fi |
| O.3 | MO, v2.0 | Repetir o O.1 nas mesmas condições | Média até 20 % da do O.1 | `resumo.json`, gráficos | pendente | Só quando a v2.0 estiver fechada |

---

## Bloco P — Noite sem supervisão: arranques a frio, consumo da v2 e resistência (semana 8, executado pelo Tiago)
**Para quê:** ver o nó a trabalhar sozinho, alimentado pelo PPK2: quanto demora a publicar depois de um arranque a frio, quanto gasta a v2 antes da gestão de energia e se aguenta horas sem reiniciar nem perder amostras.
**Montagem (MP):** a MO do bloco O. PPK2 em modo source meter a 5,0 V no pino 5V, **USB da placa desligado** (com o USB ligado o corte do PPK2 não desliga a placa: a primeira tentativa da noite foi anulada por isso), firmware do master (f03e2c1, sem `ECONODE_TEST_POWERCUT`), período de 60 s, broker do PC em 192.168.1.207:1883.
**Montagem com condensadores (07/12, tarde):** a MP com 4 × 100 µF eletrolíticos e 3 × 10 µF em paralelo entre o 5V e o GND da placa, cerca de 430 µF no total. Resultado no Q.8. **Depois do Q.8 o Tiago tirou todos os condensadores (eletrolíticos e cerâmicos): a montagem do PPK2 voltou à da referência v1 (MP sem nada no 5V).**

**Passos:** `night_test.py tudo --port COM3 --out <pasta>` num processo solto da sessão. Corre as três fases de seguida; a fase 3 pára quando existir o ficheiro `PARAR` na pasta. De manhã: cartão no PC e cruzar o `oplog.txt` e o `datalog.csv` com os registos.

**Evidência:** `docs/evidences/arranque-frio/`, `docs/evidences/RNF8/v2-preliminar/` (não é a medição final do RNF8) e `docs/evidences/resistencia/`; os ficheiros grandes e a cópia do cartão ficam em `planeamento/logs/s8_P_noite/`.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| P.1 | MP | 30 arranques a frio: saída desligada 10 s, ligar, 3 min ligado | Primeira mensagem em poucos segundos nos 30 ciclos; sensor bom à primeira | `fase1_arranques.csv`, `datalog.csv` e `oplog.txt` do cartão | **falhou em parte** (07/12) | Ciclos 6 a 30: mínimo 4,50 s, mediana 4,59 s, máximo 16,3 s, um arranque por ciclo, sensor bom à primeira. **Ciclos 1 a 5: 65,5 s, três sem telemetria em 5 min, 172,3 s.** O cartão mostra a placa em ciclo de reinícios: o `boot_id` salta de 326 para 1563 (1236 arranques sem nenhuma amostra, um a cada 0,9 s), com 1304 linhas "cartao montado" aos 120 ms no oplog e mais nada; reinicia depois de montar o cartão e antes da primeira leitura. Corrente do 1.º minuto 94,5 mA em vez de 83,4. Causa por identificar (sem porta série; o oplog não regista o motivo do reset); hipótese: queda de tensão no arranque do rádio com a alimentação pelo PPK2. No O.1 a primeira mensagem também demorou 104,6 s. Ciclo 28: a amostra 23900 chegou 10 vezes ao broker (telemetria do Dinis) **Causa identificada no bloco Q:** brownout na primeira emissão do rádio, pela alimentação do PPK2 |
| P.2 | MP | Consumo da v2 com o protocolo do O.1 (2 min + 30 min) | Igual à referência, por ainda não haver gestão de energia | `resumo.json`, `analise.json`, gráficos | OK (07/12) | **82,80 mA** (referência 82,41), 414 mW, mínimo 57,7 e máximo 447,2 mA, 180 000 767 amostras sem perdas, 30 mensagens. Base 74,69 mA (74,20 na referência), acima da base fora da amostra 7,22 mA (7,38), amostra 0,89 mA (0,83). Está 5,0 vezes acima da meta de 16,48 mA. Não substitui o O.3 |
| P.3 | MP | Resistência, sem desligar, até de manhã | 0 reinícios, 0 amostras perdidas, `pending` a 0 | `fase3_mensagens.csv`, `fase3_horas.csv`, cartão | OK (07/12) | 4 h 54 min (06:21 a 11:15; menos do que as 7 h previstas porque o teste só arrancou às 04:07). 295 mensagens, `seq` 24300 a 24594 seguido, um só `boot_id` (1590), 295 linhas no `datalog.csv`, `pending` sempre 0, sensor sempre bom, 49 ms de atraso acumulado. Corrente por hora entre 82,73 e 83,09 mA. No oplog só a linha da montagem: sem falhas de montagem, do sensor nem do watchdog. O broker nunca falhou, por isso a fila de pendentes não foi exercitada |

---

## Bloco Q — Ciclo de reinícios no arranque a frio: causa e correção (semana 8, executado pelo Tiago)
**Para quê:** perceber porque é que no P.1 a placa reiniciou 1236 vezes sem chegar à primeira amostra, e corrigir.
**Montagem (MQ):** a MP. Firmware 24df84c, que escreve o motivo do reset (`esp_reset_reason()`) e o `boot_id` na série e no `oplog.txt`. Do Q.5 em diante, **3 condensadores eletrolíticos de 10 µF em paralelo entre o pino 5V e o GND**.

**Passos:** `night_test.py fase1` para os ciclos de 3 min (guarda o traço dos primeiros 10 s de cada ciclo); `vsweep.py` para os arranques de 20 s, que conta as calibrações do rádio em 10 s (1 = arranque bom, 9 a 11 = ciclo de reinícios); `cap.sh ... --reset` para os arranques pelo USB.

**Evidência:** `docs/evidences/arranque-frio/`; os traços todos e a cópia do cartão em `planeamento/logs/s8_Q_reset/`.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| Q.1 | MQ sem condensadores | Repetir os 30 arranques a frio do P.1 | Reproduzir a falha e ler o motivo do reset no cartão | `fase1_arranques.csv`, `oplog.txt`, traços | OK, reproduzido (07/12) | 13 ciclos sem telemetria (6 a 17 e 19), 3 lentos (82, 100 e 125 s), 14 normais. `boot_id` de 1593 para 6403. Os 4 arranques que saíram de um ciclo de reinícios registaram `reset BROWNOUT, cartao ESP_OK, config lido`. O reset cai aos 0,87 s, na primeira emissão do rádio a seguir à calibração (menos de 1 ms a cerca de 390 mA), e repete de 0,868 em 0,868 s. **Não é a montagem do cartão nem o B1** |
| Q.2 | MQ sem condensadores | 30 arranques de 20 s a 4,8 V, 5,0 V e 5,2 V, intercalados | Ver se a tensão do PPK2 muda o resultado | `tensoes.csv` | OK (07/12) | 30 em 30 em ciclo de reinícios, 10 a cada tensão. A tensão não pesa |
| Q.3 | MQ, **USB ligado** | 7 resets pelo pino EN, com captura série | Se arrancar bem, a causa é a alimentação | `usb_com_falha.log`, `usb_reset_1..6.log` | OK (07/12) | 7 em 7 bons, sem brownout, `boot_id` 7087 a 7093 seguidos. Em 6 associou-se ao Wi-Fi em 1,1 s; no quinto não associou nos 8 s da captura, mas não reiniciou |
| Q.4 | MQ sem condensadores, USB desligado | 6 arranques de 20 s a 5,0 V | A falha continua ativa pelo PPK2 | `ppk2_depois_do_usb/tensoes.csv` | OK (07/12) | 6 em 6 em ciclo de reinícios. Fecha o A-B-A: **a causa é a alimentação pelo PPK2** |
| Q.5 | MQ com 3 × 10 µF | 6 arranques de 20 s a 5,0 V | Arranques bons | `ppk2_com_30uF/tensoes.csv` | OK (07/12) | 6 em 6 bons. Amostra curta: ver o Q.6 e o Q.7 |
| Q.6 | MQ com 3 × 10 µF | Os 30 arranques a frio do P.1 | 30 em 30 com um arranque por ciclo | `depois/fase1_arranques.csv` | **falhou** (07/12), interrompido ao ciclo 10 | 8 normais e 2 em ciclo de reinícios (primeira mensagem aos 38,3 e aos 80,5 s). Com os condensadores cada arranque do ciclo dura cerca de 1 s e chega a reservar o bloco de `seq`. No ciclo 3 o broker recebeu 4 vezes o `seq` 29400. Interrompido para o Q.7 |
| Q.7 | MQ, **PPK2 alimentado por um carregador de telemóvel** (POWER ONLY) em vez da porta da frente do PC | Sem condensadores: 6 arranques. Com condensadores: mais 6 | Sem condensadores a falha volta; com eles fica bom | `ppk2_no_carregador_sem_condensadores/`, `ppk2_no_carregador_com_30uF/` | **falhou em parte** (07/12) | Sem condensadores: 6 em 6 em ciclo de reinícios (a entrada USB do PPK2 não é a causa). Com condensadores: 2 bons e 4 em ciclo. Total da tarde: 42 em 42 a falhar sem condensadores, 6 em 22 com eles. **Os 30 µF ajudam mas não corrigem** |
| Q.8 | MQ com cerca de 430 µF no 5V (4 × 100 µF + 3 × 10 µF), firmware 9f42961 | 6 arranques a frio de 30 s pelo PPK2 | 6 em 6 bons | `logs/s8_Q_reset/ppk2_com_430uF*/` | NÃO FEITO (07/12) | Só 1 arranque válido: bom, primeira mensagem aos 4,6 s. Ao ligar a saída para o segundo, o PPK2 saiu do USB (erro na COM3). Em mais três tentativas, uma delas depois de religar o USB do PPK2, caiu logo ao ligar a saída. Hipótese, não medida: o pico de carga dos 430 µF reinicia o PPK2. Com esta capacidade não se conseguem fazer arranques a frio pelo PPK2 |

**Decisões (07/12):** sem proteção no firmware contra brownouts seguidos, fica documentado como limitação; sem nova tentativa imediata da montagem do cartão no arranque; a referência do RNF8 **mantém-se** (medida sem condensadores, como a v2 preliminar): o problema só afeta o arranque e os condensadores não o resolvem.
**Por explicar:** o que na saída do PPK2 ou nos fios faz a tensão cair (a tensão no 5V e no 3V3 não foi medida); porque é que a mesma montagem arranca bem de noite (25 em 30) e falha sempre à tarde; porque é que a linha de arranque não fica no `oplog.txt` nos arranques em ciclo.
**A tentar a seguir:** 470 µF ou mais no 5V, ou o PPK2 em modo amperímetro com uma fonte de 5 V externa (cabo USB cortado).


---

## Bloco R — Lote 1 da telemetria: SNTP, `utc` e `boot_id` no payload, confirmação da rede (semana 8, executado pelo Tiago)
**Requer:** commits 1f52e21 (telemetria) e 9f42961 (ble_service).
**Montagem (MR):** placa por USB (PPK2 com a saída desligada), broker de teste no PC, nRF Connect para as escritas BLE (`v1|<valor>`). Logs em `logs/s8_R_lote1/`.

| ID | Montagem | Ação | Esperado | Como se mede | Estado | Resultado |
|---|---|---|---|---|---|---|
| R.1 | MR | Reset e 130 s de captura, com o `mosquitto_sub` a ouvir | A primeira amostra sem `utc`; as seguintes com `utc`; `boot_id` igual ao da linha de arranque | `R1_mqtt.txt`, `R1_arranque.log` | OK (07/12) | seq 31100 aos 5,8 s sem `utc`; 31101 e 31102 com `2026-12-07T17:08:43Z` e `17:09:43Z`; `boot_id` 7571 nos três e em "arranque 7571" |
| R.2 | MR, binário do commit (sem linhas temporárias) | SSID `v1\|rede_errada` e password `v1\|12345678` | A password abre a janela; aos 60 s reverte e volta a ligar | `R2_rede_errada.log` | OK (07/12) | Janela aos 43,097 s; "revertida" aos 103,097 s (60 s exatos); Wi-Fi aos 106,8 s e broker aos 108,3 s. Na reversão o `wifi_manager` recebe dois avisos e o segundo `esp_wifi_set_config` falha ("sta is connecting, cannot set config"); recupera sozinho |
| R.3 | MR, binário do commit | SSID e password certos | Janela, religa e "alteracao de rede confirmada e gravada" antes dos 60 s | `R3_rede_certa.log` | OK (07/12) | Janela aos 48,9 s; Wi-Fi aos 57,6 s; broker aos 59,1 s; confirmada e gravada aos 59,2 s |
| R.4 | MR, firmware de teste (uma tarefa temporária chama `config_set_dtls_psk`; o BLE não tem característica para a PSK) | PSK de teste aos 30 s com o URI em `mqtt://`; PSK original reposta aos 75 s | A janela abre, o transporte religa, confirma e não reverte | `R4_dtls_psk.log` | OK (07/12) | Janela aos 31,387 s; cliente MQTT reiniciado aos 31,447 s; ligado aos 31,457 s; confirmada e gravada aos 31,507 s. Igual ao repor a PSK (76,387 s → 76,447 s). A placa ficou com a PSK original e o firmware do commit |

Por testar: nada. Os erros ATT e a confirmação em CoAP passaram para o bloco S (S.6 e S.5).

---

## Bloco S — Lote 2 da telemetria: fila do cartão (RF17), `pending` (RF18) e robustez do envio (semana 8, executado pelo Tiago)
**Requer:** commits 284f967 (sd_card), 29197c2 (sd_datalog) e f04fc9b (telemetria e ecrã).
**Montagem (MS):** a MR. O broker de teste é parado e arrancado pelo script; servidores CoAP de teste no PC (`tools/coap_tool.py`). Logs em `logs/s8_S_lote2/`.

| ID | Montagem | Ação | Esperado | Como se mede | Estado | Resultado |
|---|---|---|---|---|---|---|
| S.0 | MS | Primeiro arranque com o firmware novo | (não previsto) | `S0_*` | OK (07/12) | O cartão tinha 7109 registos que a versão anterior nunca confirmou. Saíram todos em 12 min 12 s (9,7 por segundo), por ordem e sem repetidos; `pending` de 7109 a 0. Só 44 com `utc` (os antigos foram gravados sem hora e são de outros arranques) |
| S.1 | MS, período 1 s | Broker parado 5 min | Ao voltar chegam todas, por ordem, sem buracos; `Pend` e `pending` descem juntos até 0 | `S1_*`, ecrã | OK (07/12) | 305 pendentes; saíram em 34,6 s. `seq` 32200 a 32617 seguidos no nó. `pending` de 305 a 0. O Tiago viu o `Pend` subir até cerca de 300 e descer a 0. No registo do `mosquitto_sub` faltam o 32205 e o 32206, confirmados pelo nó nos 2 s entre dois arranques do subscritor |
| S.2 | MS, período 1 s | Reset com o broker parado | Depois do arranque a fila sai toda, por ordem | `S2_*` | OK (07/12) | 82 registos do arranque 7583 saíram primeiro, depois os do 7584. O único salto é o do bloco no reinício (32712 → 32800) |
| S.3 | MS, período 1 s | Broker parado; cartão fora dos 39 aos 69 s; broker ligado aos 110 s | Entrega por ordem de `seq`: cartão antigo, RAM, cartão novo | `S3_*` | OK (07/12) | Cartão (32974 a 33037) → RAM (33038 a 33068) → cartão (33069 em diante). 185 amostras, sem buracos. No ecrã o `Pend` caiu para a contagem da RAM ao tirar o cartão e voltou a somar ao repô-lo (é o decidido; ver pergunta em aberto) |
| S.4 | MS, período 1 s, broker parado | URI para `coap://` com 86 pendentes | Nenhum se perde | `S4_*` | OK (07/12) | Saíram todos por CoAP, por ordem. 329 confirmadas no nó, `seq` 33400 a 33728 seguidos; 0 retransmissões e 0 `seq` repetidos nos servidores. A escrita foi gravada sem janela: o broker foi parado antes de o nó ligar neste arranque |
| S.5 | MS | URI para outro `coap://` válido; depois para um host inexistente; depois de volta a `mqtt://` | Confirma; reverte aos 60 s; confirma | `S4_uri_coap.log` | OK (07/12) | Confirmada em 190 ms (primeira resposta 2.xx); revertida aos 60 s exatos (200,797 → 260,797 s); `mqtt://` confirmada em 2 s. A amostra 33609 chegou por CoAP e por MQTT (estava em voo na troca). Sem avisos do watchdog |
| S.6 | MS | `v1\|0` no período; `v1\|5` no período durante uma janela | 0x80 e 0x81 no cliente | `S6_erros_ble.log`, log do nRF Connect | OK (08/12, ver U.9) | O nó recusou as duas (`ESP_ERR_INVALID_ARG` e `ESP_ERR_INVALID_STATE`) e o período não mudou (lido a seguir: `v1\|1`). O log do nRF Connect do iPhone mostra "Wrote" nas duas e não mostra código de erro: o que o cliente recebe ficou por verificar |
| S.7 | MS, período 10 s | Broker parado; tirar o cartão; broker ligado; repor o cartão | A fila do cartão sai logo ao remontar, sem esperar pela amostra seguinte | `S8_cartao_volta.log` | OK (07/12) | Remontado aos 61,587 s; os 4 registos do cartão confirmados dos 61,727 aos 62,037 s; a amostra seguinte só aos 71,4 s. Primeira tentativa (`S7_*`) sem efeito: o cartão saiu com o broker já ligado |
| S.8 | código | O dashboard descarta duplicados pelo `seq` | Sim | `dashboard/app.js:63` | OK (leitura) | Descarta dentro do mesmo `boot_id`. Um duplicado de um arranque antigo que chegue depois de amostras de um arranque novo conta como reinício |

Por testar: PUBACK sem resposta mais de 35 s com a ligação de pé (prazo novo); fila em RAM cheia sem cartão (linhas no oplog); o código ATT visto por um cliente que o mostre.

---

## Bloco T — Lote 3 da telemetria: configuração remota por MQTT, HMAC e `Pend` com o cartão fora (semana 8, executado pelo Tiago)
**Requer:** commits 0e78569 (sd_datalog), 895c50d (config/set e config/status) e daf9638 (HMAC, contador e importação da chave).
**Montagem (MT):** a MR. Pedidos assinados com `tools/cfgset.py` e a chave de teste de `segredos/hmac_key_teste.txt` (fora do git), posta pelo Tiago no `config.json` do cartão. Período 10 s. Logs em `logs/s8_T_lote3/`.

| ID | Montagem | Ação | Esperado | Como se mede | Estado | Resultado |
|---|---|---|---|---|---|---|
| T.0 | MT, sem chave na NVS | Dois pedidos assinados | `err_auth`; aviso uma só vez | `T0_*` | OK (07/12) | `{"counter":0,"result":"err_auth"}` nos dois; uma linha "config/set recusado: nao ha chave HMAC na NVS" |
| T.1 | MT, `hmac_key` no `config.json` | Reset | Chave importada; o campo sai do ficheiro; a chave em nenhum log nem eco | `T1_importacao.log`, `T3_segundo_arranque.log` | OK (07/12) | "chave HMAC importada do config.json" aos 659 ms no arranque 7592; nos arranques 7593 e 7594 não há importação; o Tiago abriu o ficheiro no PC e a linha não existe. 0 ocorrências da chave nos logs T1 a T4 e nos ecos |
| T.2 | MT | Período 15 s | `ok`, gravado | `T2_ecos.txt` (início), `T2_pedido_valido.json` | OK (07/12) | `ok` com `sample_period_s` 15; amostras de 15 em 15 s a seguir |
| T.3 | MT | O mesmo pedido outra vez | `err_replay` | `T2_ecos.txt` 1 | OK (07/12) | `err_replay` com o mesmo `counter`, sem `config` |
| T.4 | MT | Período 0 | `err_validation` | `T2_ecos.txt` 2 | OK (07/12) | `err_validation`, período continua 15 |
| T.5 | MT | Pedido assinado com chave errada | `err_auth` | `T2_ecos.txt` 3 | OK (07/12) | `{"counter":0,"result":"err_auth"}` |
| T.6 | MT | URI para `ws://192.168.1.207:9001` | `pending` e depois `ok` | `T2_ecos.txt` 4, `T2_serie.log` | OK (07/12) | Janela aos 128,749 s; ligado aos 128,929 s; confirmada e gravada aos 128,979 s (230 ms) |
| T.7 | MT | URI para `mqtt://192.168.1.250:1883` (não existe) | `pending`; `reverted` aos 60 s com os campos certos | `T2_ecos.txt` 5 e 7, `T2_serie.log` | OK (07/12) | Janela 153,829 → 213,829 s (60,0 s); religa ao `ws://` em 0,3 s; ecos: estado (`counter` 0) e depois `reverted` com `"fields":["telemetry_uri"]`. As 4 amostras da janela saíram do cartão a seguir |
| T.8 | MT | Pedido durante a janela do T.7; e dois pedidos seguidos (URI + período) | `err_busy` | `T2_ecos.txt` 6 | NÃO PROVOCÁVEL por MQTT | Sem eco: durante a janela o nó não está ligado ao broker. Nos dois pedidos seguidos o segundo perde-se (o nó desliga para mudar de servidor). O `err_busy` só se alcança por BLE (S.6) e pelo recurso CoAP (lote 5) |
| T.9 | MT | Reset; pedido antigo (T.2) e pedido novo (período 10 s) | `err_replay`; `ok` | `T3_ecos.txt` | OK (07/12) | `err_replay` e `ok`: o contador ficou na NVS |
| T.10 | MT, broker parado | Tirar o cartão com registos na fila; repor; ligar o broker | O `Pend` mantém o número do cartão e soma a RAM | ecrã, `T4_pend_cartao_fora.log` | OK (07/12), valores do ecrã incompletos | Cartão fora dos 21 aos 127 s, com 5 na fila. O Tiago viu `Pend` 4 antes e 7 pouco depois (não foi a 0); não anotou os três valores pedidos. Com o broker: 21 amostras por ordem de `seq` (5 cartão, 11 RAM, 5 cartão), `pendentes` de 20 a 0 |
| T.11 | MT, dashboard em `localhost:8093` | Período 12 s pelo diálogo, com a chave de teste | `ok` | `T5_dashboard_mqtt.txt` | OK (07/12) | Pedido e eco `ok` no broker. Antes do pedido a coluna do estado está vazia: o eco não é retido e o dashboard abriu depois de o nó ligar |

Por testar: `pending`/`ok` de uma alteração do Wi-Fi por MQTT (o `pending` não sai, a rede cai dentro do `config_apply`); `"saved": false` (cartão fora no momento do pedido); o `err_busy` pelo canal de telemetria.

Estado da placa no fim: URI `mqtt://192.168.1.207:1883`, período 10 s, chave de teste na NVS.

---

## Bloco U — Lote 4 da telemetria: CoAP robusto, `coaps://` e passkey no TFT (semana 8, executado pelo Tiago)
**Requer:** commits 69a362e (display) e da62d70 (telemetria).
**Montagem (MU):** a MR. Servidor CoAP de teste no PC (`tools/coap_tool.py`, com `--code` e RST ao ping); servidor DTLS `coap-server-openssl` no WSL com `tools/udp_relay.py`; escritas BLE do PC com `tools/blecfg.py` (bleak, adaptador TP-Link UB500). PSK de teste em `segredos/dtls_psk_teste.txt`. Logs em `logs/s8_U_lote4/`.

| ID | Montagem | Ação | Esperado | Como se mede | Estado | Resultado |
|---|---|---|---|---|---|---|
| U.1 | MU, período 300 s, fila vazia | `config/set`: URI para `coap://` | Confirma pelo ping, não reverte | `U1_*` | OK (07/12) | Janela 28,849 s; cliente 29,039 s; "respondeu ao ping" 29,059 s; confirmada 29,099 s. CON vazio no servidor antes de qualquer amostra |
| U.2 | MU, período 10 s | Servidor `coap://` parado 10 min | Espera crescente, sem TWDT, ecrã e LED a atualizar | `U2_coap.log` | OK (07/12), ecrã e LED não observados | 0 `task_wdt`, 1 arranque. Esperas de 2, 4, 8, 16, 32, 60 s; cada tentativa leva 80 a 95 s (retransmissões do libcoap) |
| U.3 | MU | Servidor a responder 4.04, depois normal | Nada se perde, a fila sai | `U2_*` | OK (07/12) | A 36806 repetiu e saiu com a primeira 2.04. Corrigiu-se o servidor, não o URI |
| U.4 | MU | Servidor a responder 5.03, depois normal | O mesmo | `U2_*` | OK (07/12) | A 36883 repetiu com 2, 4, 8, 16, 32, 60 s e saiu. 106 confirmadas no total, `seq` seguidos |
| U.5 | MU, servidor DTLS com a PSK certa | BLE: URI para `coaps://` | Amostras chegam | `U4_coaps.log`, `dtls_ok.log` | OK (08/12) | Handshake em 0,3 s; POST com o JSON e 2.04 no servidor. A confirmação da janela veio pela primeira amostra (9 s), não pelo handshake: corrigido (U.8) |
| U.6 | MU | Servidor DTLS reiniciado com outra PSK | Handshake falha, espera crescente, sem TWDT | `U4_coaps.log`, `dtls_wrong.log` | OK (08/12) | Sessão em baixo detetada (evento 0x0000), cliente recriado, handshake falha (0x0200, NACK razão 3); esperas 2 a 60 s; 0 `task_wdt` |
| U.7 | MU | Servidor DTLS parado; depois de volta com a PSK certa | Sem TWDT; a fila sai | `U4_coaps.log`, `dtls_ok2.log` | OK (08/12) | Handshake esgota em ~31 s, espera 60 s. Ao voltar: 35 pendentes por ordem, 48 POST no servidor |
| U.8 | MU, período 300 s, fila vazia, firmware com a correção | `config/set`: URI para `coaps://` | Confirma pelo handshake, não reverte | `U5_*` | OK (08/12) | Cliente 97,409 s; "Sessao DTLS estabelecida" 97,659 s; confirmada 97,699 s |
| U.9 | MU | BLE do PC: período `v1\|0`; período `v1\|5` durante uma janela | 0x80 e 0x81 no cliente | `U3_passos.txt` | OK (08/12) | "Application-specific Error 0x80" e "0x81". Fecha o S.6 |
| U.10 | código | NACK de uma notificação do Observe com uma amostra em voo | Não faz falhar a amostra | `telemetry.c`, `coap_nack_handler` | NÃO PROVOCADO | Só conta o NACK com o `mid` e o token da amostra em voo. Nos testes U.6 e U.7 os NACK da sessão (mid 0) aparecem como "de outra mensagem: ignorado" |
| U.11 | MU, firmware de teste (chamada temporária) | `display_show_passkey(12345)` 10 s | "BLE PIN" e 012345 em grande; volta ao ecrã normal | foto, `U6_passkey.log` | OK (08/12) | No ecrã aos 15,629 s, retirada aos 25,629 s; o botão BOOT volta a mudar de página. Foto em `docs/evidences/RF9p/passkey_no_tft.jpg` (comprimida, sem metadados). Firmware limpo reposto na placa |

Notas: a primeira tentativa do U.5 a U.7 (`U3_*`) ficou sem efeito porque o WSL reiniciou e os servidores pararam; o nó reverteu sozinho aos 60 s. O `udp_relay.py` teve de passar a abrir um socket por porta de origem. O flash do U.8 falhou à primeira por a porta série estar ocupada por uma captura.

Por testar: linhas do oplog (uma por episódio) lidas do cartão; ecrã e LED durante uma falha longa; servidor que não responde a CON vazios.

Estado da placa no fim: URI `mqtt://192.168.1.207:1883`, período 10 s, `dtls_psk` e `dtls_psk_id` de TESTE (o Tiago repõe as dele).

---

## Bloco V — Lote 5 da telemetria: `/config` em CoAP, URI sem Wi-Fi e arranque do servidor do nó (semana 8, executado pelo Tiago)
**Requer:** commits cb28cfe, 0b459b2, aad9ee6 (lote 5) e e226173, 4d45bca, 971e8f5, 5c5a27e (correções D1, D2, D3, D5).
**Montagem (MV):** a MU, sem o servidor DTLS. Servidor CoAP de teste no PC (`tools/coap_tool.py`); cliente `coap-client-notls` no WSL; pedidos assinados com `tools/cfgset.py` (`--no-send --save-cmd` para os enviar por CoAP); escrita BLE com o nRF Connect no telemóvel emparelhado. Logs em `logs/s8_V_lote5/`.

| ID | Montagem | Ação | Esperado | Como se mede | Estado | Resultado |
|---|---|---|---|---|---|---|
| V.1 | MV, nó em `coap://` | `GET /config` | 2.05 com o último eco | `V3_config_coap_pedidos.txt` | OK (08/12) | 2.05 `ok` |
| V.2 | MV | `POST` período 15; o mesmo outra vez; período 0; HMAC errado | 2.04, 4.03, 4.00, 4.01 | `V3_config_coap_pedidos.txt` | OK (08/12) | 2.04 `ok`, 4.03 `err_replay`, 4.00 `err_validation`, 4.01 `err_auth` |
| V.3 | MV, observador no `/config` | `POST` do URI para um IP que não responde | 2.04 `pending`; o observador recebe `reverted` aos 60 s | `V3_diag2_cliente.txt`, `V3_config_coap_observador.txt` | OK (08/12) | `pending`; `reverted` com `fields:["telemetry_uri"]` 60 s depois; 1 s depois um `ok` com counter 0 |
| V.4 | MV | `POST` durante a janela, sem e com uma amostra em envio | 5.03 | `V3_diag_cliente.txt`, `V3_diag2_cliente.txt` | OK (08/12) | 5.03 `err_busy` nas quatro vezes |
| V.5 | MV, nó em `mqtt://` | `config/set`: URI para `coap://nome-que-nao-existe.invalid` | Servidor do nó a responder; espera crescente; `reverted` para o observador | `V3_dns_*` | OK (08/12) | "Servidor CoAP do no" antes da falha de DNS; tentativas aos 2, 4, 8, 16, 32 s; `GET` 2.05 `pending` na janela; observador recebe `reverted` antes do regresso ao MQTT |
| V.6 | MV, nó em `mqtt://` | `config/set`: `mqtt://IP:1883` → `mqtt://IP` → de volta | Liga logo, sem espera | `V3_mqtt_*` | OK (08/12) | Ligado ao broker 20 ms depois do cliente, nas duas mudanças; `pending` e `ok` no eco |
| V.7 | MV, nó em `coap://` | Servidor `coap://` parado 5 min; o Tiago observa | Relógio e LED a atualizar, 0 `task_wdt`, fila sai no fim | `V4_*` | OK (08/12) | Parado 305 s. Relógio sem saltos, LED amarelo a piscar, `Pend` +1 a cada 10 s. 4 tentativas (69 a 91 s cada), esperas 2, 4, 8, 16 s. Retoma 62 s depois de o servidor voltar; 37 em atraso em 13 s; `seq` 39900 a 39944 seguidos |
| V.8 | MV, nó em `mqtt://`, telemóvel emparelhado | AP sem Wi-Fi; BLE: URI `v1\|coap://...`; Wi-Fi de volta em menos de 60 s | O transporte novo arranca quando a rede volta | `V5b_*` | OK (08/12), à segunda | Wi-Fi fora 60,7 s; escrita 69,2 s; Wi-Fi 89,0 s; cliente CoAP 90,8 s; confirmada 90,96 s; amostras seguidas |
| V.9 | MV | NACK de uma sessão cliente antiga | Ignorado, com aviso | `V3_config_coap_serie.log` | OK (08/12) | "NACK CoAP de outra sessao (reason=0, ...): ignorado" depois de cada reversão |

Notas:
- V.8, primeira tentativa (`V5_*`): a escrita foi recusada ("Formato inválido ... esperado 'v1|<valor>'") porque o valor foi enviado sem o prefixo. O nó ficou em MQTT, como devia.
- V.3/V.4, primeira corrida (`V3_config_coap_pedidos.txt`): o `POST` do URI ficou 12 s sem resposta no cliente (o nó aplicou-o) e o `POST` seguinte recebeu 4.03 em vez de 5.03. Não se repetiu em duas corridas (`V3_diag_*`, `V3_diag2_*`). Causa por identificar; o efeito é o da limitação já documentada (resposta perdida → `err_replay` na retransmissão).
- Os testes do `/config` feitos com o firmware do aad9ee6 (`V2_*`, 08/12 01:33) deram os mesmos códigos.
- A primeira tentativa das regressões V.5/V.6 não arrancou por um erro no script de espera (20 min perdidos, sem efeito na placa).

Por testar: `/config` com a telemetria em `coaps://`; um corte de Wi-Fi com mais de 60 s depois da escrita por BLE (deve reverter); pedido com 768 bytes ou mais (4.13); oplog lido do cartão.

Evidências no repo: `docs/evidences/RF7p/coap/` e `docs/evidences/RF14/servidor-parado-5min/` (sem IDs locais nos nomes).

Estado da placa no fim: firmware do 5c5a27e, URI `mqtt://192.168.1.207:1883`, período 10 s, chave HMAC e `dtls_psk` de TESTE.

---

## Bloco X — Fecho das medições com o PPK2: reset em `coaps://`, `listen_interval`, teste funcional da poupança e medição final (RNF8, RF11, RF15, semana 8, executado pelo Tiago)
**Requer:** commit 2967a8d (`ECONODE_POWER_SAVE`) e, para o X.6, o 890b7aa (opção ligada por omissão).
**Montagem (MX):** a MN (PPK2 em source meter, 5,0 V no pino 5V, USB desligado, 100 µF entre o 5V e o GND e 100 µF entre o 3V e o GND) nas medições; a placa no USB, sem PPK2, no X.2 e no X.4. Logs em `logs/s8_X_fecho_ppk/`; medições em `medicoes/2026-12-08/E_sessao/` e `D2_sessao/`.

| ID | Montagem | Ação | Esperado | Como se mede | Estado | Resultado |
|---|---|---|---|---|---|---|
| X.1 | cartão no PC | Ler no `oplog.txt` o motivo do reset da medição B4 (`coaps://`, luz no máximo, PPK2) | Saber se foi brownout ou panic/watchdog | linhas "arranque N: reset ..." | OK (08/12) | BROWNOUT. O arranque 8229 tem as três mudanças de transporte e o 8230 entra por BROWNOUT. Em todo o oplog: 1108 BROWNOUT, 113 POWERON, nenhum PANIC, WDT ou outro |
| X.2 | USB, 2967a8d sem poupança, potenciómetro no máximo | `coaps://` a 60 s, 5 envios | Sem reset | `X1_coaps_usb_luz_max_serie.log` | OK (08/12) | Sessão DTLS aos 21,4 s; 6 envios confirmados (seq 84301 a 84306), um só arranque. O reset da B4 só acontece com a alimentação do PPK2 |
| X.3 | MX, 2967a8d + `sdkconfig.power` + patch de teste fora do repo (o `listen_interval` muda sozinho aos 750 s e aos 1500 s, com nova associação) | mqtt a 60 s, 1 + 10 min por valor | Escolher o valor | `E_sessao/` | OK (08/12) | 10: 31,12 mA; 3: 33,71 mA; 20: 28,61 mA. Tempo acima de 60 mA: 18 %, 23 %, 17 %. Médias por minuto entre 26 e 43 mA: a diferença entre 10 e 20 está dentro dessa variação. Fica o 10. Sem log série nesta sessão: a troca de valor só se confirma pela fração de tempo com o rádio ligado |
| X.4 | USB, 2967a8d + `sdkconfig.power` (`listen_interval` 10) | Teste funcional: luz apaga aos 30 s; BOOT acende e depois muda de página; brilho pelo potenciómetro; BLE (scan, ligação, passkey, escrita); cartão; MQTT; `config/set`; `coap://` | Tudo a funcionar, nenhum reset | `X3_funcional_power_save_serie.log` + o que o Tiago viu | OK (08/12) | Luz, BOOT, páginas e brilho: ok (Tiago; "pagina 2/1" no log). BLE: ligação cifrada com o bond antigo e escrita `v1\|30` recebida; depois, com o dispositivo esquecido no telemóvel, "bond antigo removido", passkey no TFT aos 596,7 s (a luz acendeu sozinha), ligação cifrada aos 606,1 s e escrita `v1\|60` recebida. Cartão: seq 85200 a 85214 seguidos, todos "cartao". MQTT com PUBACK. `config/set` por MQTT: `ok` (período 20 e 60) e `pending` → confirmada na mudança para `coap://`. 3 envios com CoAP ACK. `POST /config` 2.04 de volta ao MQTT. Um só arranque em 15 min |
| X.5 | — | Build de raiz do 890b7aa nas duas configurações | Compila; por omissão com a opção a `y` | `~/chk-890b7aa-2106/` | OK (08/12) | Por omissão: `CONFIG_ECONODE_POWER_SAVE=y`. Com `sdkconfig.nopower`: opção desligada. Os dois compilam |
| X.6 | MX, binário do build de raiz do 890b7aa | Medição final D2: mqtt a 60 s, potenciómetro no máximo, BLE a anunciar, cartão, 2 + 30 min | Média da v2 para o RNF8 | `D2_sessao/D2_final_v2_power_save_30min/` | OK (08/12) | **30,60 mA** (153 mW), das 21:21:50 às 21:51:50; 180 000 768 amostras. 29 mensagens, seq 85404 a 85432 seguidos, um só `boot_id`. Médias por minuto entre 26,5 e 37,4 mA, com um minuto a ~37 mA de 7 em 7 minutos. Referência v1: 82,41 mA; redução de 62,9 %. A meta escrita na referência (16,48 mA) não é atingida |

Notas:
- X.4: na primeira ligação o telemóvel não pediu passkey porque ainda tinha o bond (`bonded=1` no log). As leituras nunca pedem passkey: só as escritas das características de configuração exigem ligação cifrada e autenticada.
- X.4: o ecrã da passkey é de ecrã inteiro ("BLE PIN" e seis dígitos grandes), diferente do layout da maquete (barras visíveis, símbolo Bluetooth, "Emparelhar BLE", "Confirme no telemovel").
- X.3: o brownout no arranque não aconteceu em nenhuma das duas sessões de hoje com a poupança ligada (arranque com o potenciómetro a meio).
- A captura do X.4 foi lançada três vezes: a primeira foi parada a pedido do Tiago e na segunda ele carregou no RST em vez do BOOT.

Por testar: telemetria pelo hotspot de um telemóvel com a poupança ligada (é a rede da demonstração); `coaps://` e `ws://` com a poupança ligada; consola pela USB-Serial/JTAG.

Estado da placa no fim: firmware do 890b7aa (build de raiz), URI `mqtt://192.168.1.207:1883`, período 60 s, chave HMAC e `dtls_psk` de TESTE.

---

## Bloco Y — Testes à mão do merge do `rnf8-janelas` (janela só em mqtt/ws, sessão MQTT persistente, período pelo `esp_timer`; semana 8, 09/12, executado pelo Tiago)
**Requer:** fb39c69 (build de raiz, `sdkconfig.defaults`, janela ligada), gravado às 10:04. Dashboard a partir do 00bbd31.
**Montagem (MY):** placa no USB, sem PPK2; cartão; broker mosquitto do PC (1883/9001), servidor CoAP 5683 e DTLS 5684 no PC; chave HMAC e `dtls_psk` de TESTE. Logs em `logs/s8_Y_merge/`; telemetria em `medicoes/2026-12-08/noite_mqtt.txt`. Evidências filtradas em `econode/docs/evidences/<RF>/merge-rnf8/` (sem commit).

| ID | Montagem | Ação | Esperado | Como se mede | Estado | Resultado |
|---|---|---|---|---|---|---|
| Y.1 | MY, mqtt 60 s | 6 leituras seguidas | período real de 60 s (RF1) | `timestamp_ms` e `utc` | OK (09/12) | 59 990 a 60 002 ms entre leituras (antes 63 a 65 s). O log série ainda mostra ~56 s: o `esp_log` conta em ticks |
| Y.2 | MY | config/set (QoS 1) 20 s depois de a janela fechar | eco na janela seguinte | `merge_outside.py` | OK (09/12) | enviado 10:10:46, eco `ok` 10:11:26 (39,9 s) |
| Y.3 | MY | broker parado 3 min (RF17) | atrasadas por ordem | `night_rf17.py` | OK (09/12) | RF17_OK, seq 90809 a 90814, primeira chegada 5 s depois de o broker voltar |
| Y.4 | MY, `ws://` | URI para ws e config/set fora da janela | janela em ws; eco na seguinte | `merge_outside.py` | OK (09/12) | eco `ok` 40,0 s depois |
| Y.5 | MY, `coap://` | Observe pelo PC e POST /config | rádio sempre ligado; notificações; 2.04 | `coap_tool.py observe`, `night_coapset.py` | OK (09/12) | nenhuma "Janela Wi-Fi fechada" em CoAP. Observe: 1.ª corrida 1 de 2 NON (perdeu-se a 1.ª depois da troca de URI), 2.ª corrida 4 de 4. POST /config 2.04 `ok` |
| Y.6 | MY, `coaps://` | entrega com DTLS e POST /config | sessão DTLS, CoAP ACK, 2.04 | log série e servidor DTLS | OK (09/12) | DTLS estabelecida, 3 entregas, POST 2.04 `ok`; volta a mqtt com a janela de novo |
| Y.7 | MY + telemóvel (nRF Connect) | ler ESS, 0x180F, config; escrever `v1\|60` | leituras livres; SSID/password/PSK só escrita; escrita com passkey | capturas de ecrã e log | OK (09/12) | 18,70 °C, 67,04 %, bateria 100; …02, …03, …05 só "Write". 3.ª tentativa de emparelhamento passou (duas com status 1281 do lado do telemóvel); `bonded=1` |
| Y.8 | Y.7 + RST | voltar a ligar e escrever | sem passkey (RF9′) | log série | OK (09/12) | arranque 8809, ligação já cifrada com `bonded=1`, escrita `v1\|60` aceite |
| Y.9 | MY | BOOT curto e BOOT longo 3 s | curto acende; longo ignorado | Tiago | OK (09/12) | longo não faz nada (pressão ≥ 1 s reservada, sem ação), sem bloquear; depois dele um toque curto volta a acender o ecrã (confirmado pelo Tiago) |
| Y.10 | MY + dashboard | SSID e password no mesmo pedido | uma reconexão; `ok` | log série e ecos | OK (09/12) | uma só "credenciais detetada"; `pending` 11:12:57, `ok` 11:13:09 |
| Y.11 | MY + dashboard | password errada | reversão aos 60 s | log série e ecos | OK (09/12) | `reverted` (`wifi_password`) às 11:16:05; a janela ficou aberta durante o teste e fechou logo depois da reversão: o eco e a 1.ª leitura saem na janela seguinte |
| Y.12 | MY | tirar o cartão 3 min e voltar a pôr | LED de erro; entregas da RAM | Tiago e telemetria | OK (09/12) | LED vermelho fixo (é o padrão do erro do cartão); seq 90933 a 90941 seguidos; "Perdas SD" 5 (as leituras não gravadas no cartão) |
| Y.13 | MY sem cartão + telemóvel | RST, provisionamento por BLE (SSID, password, URI) | PROV; padrão do LED; sai e entrega | Tiago e log série | OK (09/12) | arranque 8810 com defaults; LED 2 azuis + 1 vermelho; ligou à rede depois do SSID e da password; seq 91003 no broker do PC depois do URI |
| Y.14 | MY + hotspot + portátil | ida pelo dashboard do PC, volta pelo do portátil | confirmação em cada rede | log série e ecos | OK (09/12) | ida confirmada no broker do portátil (`172.20.10.5`); volta: `pending` → rede de casa confirmada e gravada, `ok` no PC às 12:18:57 |
| Y.15 | — | builds de raiz de db65967, 85cb7d3 e fb39c69 nas duas configurações | compilam sem avisos | `~/chk-<hash>/` | OK (09/12) | 6 de 6, 0 avisos |

Notas:
- Y.13: com a configuração por omissão o URI é `mqtt://test.mosquitto.org:1883`. Entre o SSID e o URI, o nó publicou 3 leituras (seq 91000 a 91002) e o eco de estado (com o SSID) nesse broker público, e subscreveu lá o `config/set`. Já era assim antes do merge.
- Y.14: o dashboard do portátil era o antigo (QoS 0): os pedidos fora da janela perdiam-se e a contagem de 60 s acabava sem resposta, porque a confirmação sai no broker novo. A volta passou com o pedido enviado logo a seguir a uma leitura.
- Y.7: as fotos do TFT com a passkey não foram tiradas; o ecrã continua a ser o de ecrã inteiro "BLE PIN" e não o da maquete.
- RNF6′: em todos os logs série e em toda a telemetria do dia, 0 ocorrências da `dtls_psk` e da chave HMAC de teste; o `config/status` leva `sample_period_s`, `wifi_ssid`, `telemetry_uri` e `dtls_psk_id` (nem password nem PSK). O oplog não foi verificado.

Ensaio de 4 h no USB (12:19 a 16:20): OK. 241 leituras, seq 91129 a 91369 sem buracos, boot_id 8811 sempre, período 59 986 a 60 014 ms (média 60 000,0), 0 panic/WDT no log série. Oplog: arranques 8804 a 8811 todos POWERON (último BROWNOUT no 8803, da noite com o PPK2), nenhuma entrada durante o ensaio, 0 ocorrências da `dtls_psk` e da chave HMAC de teste, 0 linhas com valores de password.

## Bloco Z — Depois do merge: 5 commits pós-merge e potenciómetro por metades (semana 8, 09/12, executado pelo Tiago)
**Requer:** merge b2e34f0 no master; d787588 (build de raiz, gravado às 16:35); 4d3e063 (gravado às 18:41). Montagem MY sem o servidor CoAP 5683. Logs em `logs/s8_Z_pos_merge/`.

| ID | Montagem | Ação | Esperado | Como se mede | Estado | Resultado |
|---|---|---|---|---|---|---|
| Z.1 | MY | dois config/set com 2 s de intervalo, fora da janela | o 2.º recebe `err_busy` com o seu counter | `cfgset.py` | OK (09/12) | 1.º `ok`, 2.º `err_busy` (counter do pedido); eco sem SSID |
| Z.2 | MY, sem servidor CoAP | config/set para `coap://` | `pending`, "CoAP" cinzento no TFT, `reverted` aos 60 s | `cfgset.py`, foto | OK (09/12) | `pending` → `reverted` (`telemetry_uri`); foto IMG_3477: "CoAP" cinzento |
| Z.3 | MY sem cartão + telemóvel | RST, SSID só, depois password, depois URI | arranque sem timeout; PROV até haver IP; "Telem --" com URI vazio; telemetria depois do URI | Tiago e log série | OK (09/12) | arranque 8815 em 0,6 s; "URI de telemetria nao configurado"; ao repor o cartão as alterações foram gravadas no config.json |
| Z.4 | MY | ensaio de 1 h no USB (17:42 a 18:40) | sem reinícios nem buracos | `ensaio_check.py` | OK (09/12) | 58 leituras, seq 91712 a 91769, boot_id 8815, período médio 60 000,0 ms, 0 panic/WDT |
| Z.5 | MY, 4d3e063 | mínimo 30 s; máximo > 1 min; mínimo outra vez | apaga; fica acesa; apaga ~30 s depois | Tiago | OK (09/12) | os três como previsto; arranque 8817 sem erros |

Notas:
- Z.3: o Tiago escreveu por engano um valor que não é um URI na característica do URI; foi rejeitado, mas o `ble_service` escreve em claro no log série o valor dos parâmetros 1 e 4. Linha retirada do registo bruto e da evidência. Escreveu também `30` no parâmetro 1 (período), que ficou gravado; reposto a 60 s por config/set.
- Evidências filtradas em `docs/evidences/{RF10,RF7p,RF14}/pos-merge/`, commit `9462c5c`.

---

## RF16 (Dinis)
Latência das confirmações, para a comparação entre transportes. Não condiciona o RF3: o amarelo normal sem piscar já está provado pelo E.7.
**Requer:** a telemetria tem de registar, em cada confirmação, o `msg_id` e a latência envio→PUBACK em ms (guardar o tempo do publish com o `msg_id` e calcular a diferença no `MQTT_EVENT_PUBLISHED`). Hoje só regista "Amostra seq=N confirmada por PUBACK (pendentes=n)".

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| E.10 | MB, broker local e depois um broker remoto na Internet | Deixar correr até haver ≥ 20 confirmações em cada caso | Latências registadas. O máximo com broker local deve ficar bem abaixo de 300 ms (senão avisar o Tiago: o amarelo normal piscaria) | Tabela nas Notas: mínimo, média e máximo para local e remoto + log em `docs/evidences/RF3/E.10.log` | bloqueado (03/12) | A telemetria não regista o `msg_id` nem a latência envio→PUBACK em cada confirmação (só "Amostra seq=N confirmada por PUBACK (pendentes=n)"). É código do Dinis: precisa dessa linha de log antes de se poder medir |

---

## Histórico de execuções
| Data | Commit | Blocos feitos | Quem | Resumo |
|---|---|---|---|---|
| 09/12 | b2e34f0, d787588, 4d3e063 | Y (ensaio), Z | Tiago | Ensaio de 4 h limpo e oplog sem brownout nem segredos; merge; err_busy, CoAP sem servidor revertido, RF10 com URI vazio, ensaio de 1 h e potenciómetro por metades OK |
| 08/12 | 2967a8d, 890b7aa | X | Tiago | Fecho das medições com o PPK2: o reset em `coaps://` da B4 foi brownout e não se repete no USB (6 envios); `listen_interval` 3, 10 e 20 medidos (33,7, 31,1 e 28,6 mA), fica o 10; teste funcional da poupança passou em todos os pontos (hotspot por testar); opção ligada por omissão no 890b7aa; medição final D2 da v2: 30,60 mA em 30 min (v1: 82,41 mA) |
| 08/12 | 69a362e, da62d70 | U | Tiago | Lote 4 da telemetria: CoAP sem watchdog com o servidor parado 10 min, espera crescente de 2 a 60 s, 4.04 e 5.03 sem perdas, `coaps://` com DTLS PSK (certa, errada, servidor parado), confirmação da janela pelo ping e pelo handshake, erros ATT 0x80 e 0x81 vistos no cliente. |
| 07/12 | 0e78569, 895c50d, daf9638 | T | Tiago | Lote 3 da telemetria: `config/set` por MQTT com HMAC e contador (ok, err_validation, err_auth, err_replay, pending → ok, pending → reverted aos 60 s), chave importada do `config.json` e apagada do ficheiro, contador a sobreviver a um reset, pedido pelo dashboard, `Pend` a manter-se com o cartão fora. O `err_busy` não é provocável por MQTT |
| 07/12 | 284f967, 29197c2, f04fc9b | S | Tiago | Lote 2 da telemetria: envio pela fila do cartão por ordem de `seq` (7109 registos antigos escoados sem perdas; broker parado 5 min; reset; cartão fora e de volta), `Pend` e `pending` como soma, troca para `coap://` com 86 pendentes sem perdas, janela de 60 s em CoAP a confirmar e a reverter. O código ATT no cliente ficou por verificar |
| 07/12 | 1f52e21, 9f42961 | R | Tiago | Lote 1 da telemetria: `utc` no payload só depois do SNTP, `boot_id` igual ao do arranque, janela de 60 s a reverter com rede errada e a confirmar com rede certa (sem linhas temporárias), e alteração só da `dtls_psk` com `mqtt://` a confirmar em 120 ms |
| 07/12 | 24df84c | Q | Tiago | Ciclo de reinícios no arranque a frio: é brownout na primeira emissão do rádio, pela alimentação do PPK2 (30 em 30 a falhar pelo PPK2, 7 em 7 bons pelo USB, 6 em 6 a falhar de novo pelo PPK2). Não depende da tensão (4,8 a 5,2 V) nem da porta USB que alimenta o PPK2. Com 3 × 10 µF no 5V falham 6 em 22 em vez de 42 em 42: ajuda, não corrige |
| 07/12 | f03e2c1 | P | Tiago | Noite sem supervisão com o PPK2: resistência de 4 h 54 min sem reinícios nem amostras perdidas; v2 a 82,80 mA, igual à referência; arranque a frio em 4,6 s de mediana nos ciclos 6 a 30, mas nos ciclos 1 a 5 a placa esteve em ciclo de reinícios (1236 arranques sem amostra), causa por identificar |
| 07/12 | tag `rnf8-ref` (d0dc0d0) | O.1, O.2 | Tiago | Consumo de referência do RNF8: 82,41 mA de média em 30 min com o período de 60 s; meta da v2.0 16,48 mA. A v2 e o cartão foram repostos e verificados |
| 07/12 | b0df6c6 (firmware de teste) | N | Tiago | 50 cortes de energia reais com o PPK2 a meio da gravação do `config.json`: 0 configurações corrompidas, 2 cadeias perdidas a mais no cartão. A montagem custou três tentativas: GND do PPK2 mal ligado (corrente a zero), cabo de dados com adaptador (só 32 000 amostras por segundo) e o script a reagir tarde demais (passou a cortar na gravação seguinte, por previsão) |
| 06/12 | 9db7b2a, 9fed744 | M.8, M.9 | Tiago | A fila do cartão é relida 340 ms depois do evento de montagem, por um aviso do `sd_card`, e a tarefa deixou de acordar de segundo a segundo; stack da tarefa com 2640 B livres no pior caso; `Perdas SD` repetido com o firmware final; duas fotos do ecrã |
| 06/12 | 001a665 a 5f4010b | M | Tiago | `Pend` com a fila em RAM da telemetria (sobe com o broker parado, volta a 0) e `Perdas SD` com as leituras não gravadas no cartão (7 em 30 s sem cartão, mantém-se ao repor, 0 depois de um reset). A meio mudou-se o que o ecrã mostra: a soma com a fila do cartão dava 4060 e a linha `Fila SD` saiu. O `Pend` precisa de uma linha na telemetria do Dinis; sem ela fica `Pend --` |
| 06/12 | a49bf61 (build de raiz) | L.2, L.8 | Tiago | Repetidos no binário compilado de raiz: resultados iguais |
| 06/12 | f396e75, 9c99061 | L.8 a L.12 | Tiago | Recuperação do `config.tmp` no arranque OK nos dois casos; `coaps://` recusado sem PSK e aceite com PSK no pedido; SSID pendente descartado ao desligar o BLE; `config_last_revert` devolve os campos revertidos e limpa. Encontrado: com `coaps://` e o servidor DTLS inacessível a `telemetry_task` dispara o watchdog de tarefas de 5 em 5 s |
| 06/12 | 8856d31, eb7ba3c, 5ce6ef4 | L | Tiago | Configuração do RF7′ OK: período aplicado e gravado sem janela; rede errada revertida aos 60 s; rede certa confirmada e gravada; reset a meio da janela arranca com a anterior; pedido durante a janela recusado; `config.tmp` válido promovido e `config.tmp` estragado apagado. A confirmação veio de uma linha de teste na telemetria, que o Dinis ainda tem de pôr |
| 06/12 | fb52a30, 2ec4d8a | K.1 a K.7 | Tiago | Fila persistente no cartão OK: os registos e o cursor sobrevivem a reinícios, o `seq` não se repete, `utc` vazio antes do relógio e ISO 8601 depois, cursor em falta ou corrompido recomeça do início sem perdas, `queue.new` válido adotado, 25 resets a meio dos `ack` sem saltar registos (3 repetidos). K.8 a K.10 à espera da telemetria do Dinis |
| 06/12 | 9a02baa, 09c0afa | J | Tiago | Junção das alterações por BLE com o `config.json` OK nos quatro cenários (o bug de apagar o SSID está corrigido); UUID errado avisado e substituído; "PROV" no TFT; três padrões do LED. O `wifi_manager` reinicia o Wi-Fi duas vezes quando a junção adota o SSID e a password |
| 04/12 | 1bae85d + ADR 0007 (sem commit) | H.5 | Tiago | Período 60 s: deteção na escrita seguinte, sem acessos entre escritas; 0x108 com o cartão mal encaixado, recuperado sozinho |
| 04/12 | 1bae85d + ADR 0007 (sem commit) | H.7 | Tiago | 18 ciclos OK nos critérios 2, 4 e 5; sem 0x108 nem reboots |
| 04/12 | 1bae85d + ADR 0007 (sem commit) | H.4 | Tiago | Deteção e remontagem OK (6/6); N das amostras não escritas igual às linhas em falta |
| 04/12 | 1bae85d + ADR 0007 (sem commit) | H.6 | Tiago | B1 reinicia uma vez e não entra em ciclo (também com a montagem do arranque forçada a falhar); UUID do ficheiro ignorado; HWM mínimo 2512 B |
| 04/12 | e9fb491 | H.3 | Tiago | Condensadores 100 µF + 100 nF no 3V do TFT, Vin sem condensadores. 18 ciclos (PC Windows, captura no WSL). OK nos 5 critérios: 0/18 ecrãs apagados (H.2: 3/17, p ≈ 0,10, não conclusivo), 1/18 erro 0x108 na montagem, seq contínuo, 0 linhas em falta fora das janelas, oplog 18/18. Latência da deteção: remoção 0,5–7,5 s (12/18 com uma ronda de atraso, 1.ª falha de leitura sem erro), inserção 0,2–3,1 s (2 ciclos mais lentos pelo limite de 5 s entre tentativas). Três tentativas falhadas antes: arranque sem cartão, captura sem vídeo, captura lançada cedo demais |
| 04/12 | e9fb491 | H.2 | Tiago | Condensadores 100 µF + 100 nF no Vin do TFT. 17 ciclos (portátil Ubuntu, hotspot do iPhone, broker no portátil). FALHA no critério 1: ecrã apagado ao inserir o cartão em 3/17 (pior ~10 s). Critérios 2–5 OK: 0 erros do SD, seq contínuo, 0 linhas em falta fora das janelas, oplog 18/18. Sem diferença atribuível aos condensadores. Três tentativas falhadas antes: ciclos fora da captura, captura interrompida, hotspot desligado |
| 04/12 | c5fd621 + páginas (sem commit) | I | Tiago | Zona fixa, páginas e BOOT OK (I.1–I.7). 1.ª tentativa com o RST em vez do BOOT |
| 03/12 | 256c5e5 | E.1, E.7, E.8b | Tiago | LED OK nos três. E.8 N/A (sem `tc netem` no Windows). E.10 bloqueado: falta a latência no log da telemetria. Duplicados do seq=5 no E.8b (16×) |
| 03/12 | 5022379 + recuperação do ecrã (sem commit) | H.1 | Tiago | Ecrã recupera depois de repor o cartão (9 ciclos, 9/9). H.2 à espera dos condensadores |
| 03/12 | d0dc0d0 + brilho (sem commit) | G | Tiago | RF6 OK depois de afinar: alfa 1/2, `BRIGHT_RAW_MIN` 350, `BRIGHT_RAW_MAX` 3100, duty mínimo 1, fios do pot trocados. Há dois mosquitto no PC; usar `-h 192.168.1.207` |
| 27/11 | 255c30a + `TFT_REV_B` = 1 | 0 (arranque) | Tiago | Falha 1: cartão com `ESP_ERR_TIMEOUT` no ACMD41 (`send_op_cond` 0x107) e ecrã a apagar ao inserir o cartão. Causa: Vin do TFT nos 3,3 V, a tensão caía com a corrente de arranque do cartão. Correção: Vin nos 5 V e pull-up de 10 kΩ no TFTCS. Falha 2: DHT20 sem resposta (`I2C transaction timeout`). Causa: sensor montado ao contrário. Correção: rodado (VDD na fila 45, GND na 47) |
| 27/11 | 255c30a + `TFT_REV_B` = 1 | A.1, B.1, B.2, E.11, E.12 | Tiago | OK: cartão, config, leituras, telemetria MQTT para o broker no PC (Wi-Fi de casa), ecrã calibrado (Rev B). Falha 3: num arranque o cartão falhou com `send_scr` 0x108; a config ficou nos defaults e o LED ficou azul (provisionamento) mesmo depois de o cartão remontar aos 6 s, porque a config só se lê no arranque. Falha 4: a meio do teste do sensor o cartão passou a dar `data CRC failed` / 0x108 / 0x109 nas leituras e escritas, e as remontagens a cada 5 s falham todas (`send_scr` 0x108). Suspeita: contacto mal feito no SPI ao mexer na breadboard. O script de captura reiniciava a placa ao abrir a porta (corrigido: DTR e RTS ficam ativos) |
