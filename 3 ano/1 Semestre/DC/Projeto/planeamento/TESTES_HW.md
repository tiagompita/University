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
- Potenciómetro no GPIO3.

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
**Para a telemetria (Dinis):** os testes E.7, E.8 e E.10 precisam de uma linha de log por confirmação, com o `msg_id` e o tempo entre o envio e o PUBACK em ms.

| ID | Montagem | Ação | Resultado esperado | Evidência a registar | Resultado | Notas |
|---|---|---|---|---|---|---|
| E.1 | MB | Reset (botão RST) e esperar 20 s | Verde fixo depois de ligar ao Wi-Fi. A cada 5 s um amarelo curto (ver E.7). Nunca vermelho nem azul | Vídeo de 10 s + linhas de arranque do log (cartão montado, config lida, Wi-Fi com IP) | pendente | |
| E.2 | MB **sem cartão** | Tirar o cartão com a placa desligada, ligar | Vermelho **fixo** (não azul, apesar de arrancar em provisionamento) | Foto + linha "sem cartao" do log | OK (27/11) | Vermelho fixo durante os 60 s com o cartão inacessível (ver A.2). Depois de o cartão remontar sozinho passou a azul: a config só se lê no arranque e ficou nos defaults (falha já registada no histórico) |
| E.3 | MB | Com o LED verde, soltar o fio SDA do DHT20 e esperar ~20 s (3 leituras falhadas). Depois voltar a ligar | Ao fim de ~15 s: vermelho **lento** (~1 por segundo) a alternar forte/fraco, **nunca apaga**. Depois de religar, volta a verde na primeira leitura válida (≤ 5 s) | Vídeo da passagem verde → vermelho lento → verde + linhas "sensor sem resposta" e "sensor recuperado" | OK (27/11) | Vermelho lento forte/fraco a partir da 3.ª falha (26 s), nunca apaga; verde de novo na 1.ª leitura válida (41 s). Evidências: `docs/evidences/RF3/sensor_desligado_led_ecra.mp4` + `docs/evidences/RF1/sensor_desligado_serie.log` |
| E.4 | MB com `config.json` **corrompido** (apagar uma `}` no PC) | Ligar | Vermelho **rápido** (~4 por segundo) forte/fraco, nunca apaga. Não azul, apesar dos defaults | Vídeo de 5 s + linha "config.json invalido" | OK (27/11) | Ver F.5a |
| E.5 | MB **sem cartão** e com o SDA do DHT20 solto | Ligar e esperar 20 s | Vermelho **fixo** (o cartão é o erro mais grave) | Foto + linhas "sem cartao" e "sensor" do log | OK | 27/11: `ESP_ERR_TIMEOUT` no cartão com nova tentativa a cada 5 s, config por omissão, "DHT20 sem resposta no arranque". LED vermelho fixo. Log em `RF3/sem_cartao_sem_sensor.log` (sem foto) |
| E.6 | MB com o `config.json` **sem SSID** (ou sem `config.json`) | Ligar. Depois, no nRF Connect, escrever um SSID válido na característica de configuração | Azul fixo (não vermelho: ficheiro em falta não é erro). Depois da escrita do SSID sai do azul e passa a verde | Vídeo azul → verde + screenshot do nRF Connect com a escrita | OK (27/11) | Azul sem `config.json`; SSID escrito na característica E0C0DE02 aos 29,6 s ("[OCULTA POR RNF6]" no log), sai do provisionamento e o LED fica verde (Wi-Fi a tentar ligar, motivo 201). O valor tem de ir como `v1|<ssid>`, senão "Formato inválido". O `config.json` foi gravado no cartão com o SSID novo. Foto azul: `docs/evidences/RF3/config_em_falta_led_azul.jpg`; log: `provisionamento_ssid_ble.log` |
| E.7 | MB (broker local) | Observar 1 min | A cada 5 s, amarelo **fixo** durante ~0,5 s, depois verde. Sem intermitência | Vídeo de 15 s + linhas de log das confirmações (latência baixa) | pendente | |
| E.8 | MB. No PC do broker (Linux): `sudo tc qdisc add dev <interface> root netem delay 1500ms` | Observar 3 envios. No fim: `sudo tc qdisc del dev <interface> root` | Cada envio: amarelo fixo ~0,3 s, depois amarelo **intermitente** forte/fraco até à confirmação (~1,5 s), depois verde | Vídeo de 15 s + linhas de log com latência ~1500 ms | pendente | |
| E.8b | MB. Congelar o broker: `kill -STOP $(pidof mosquitto)` | Esperar 10 s e descongelar: `kill -CONT $(pidof mosquitto)` | Enquanto congelado: amarelo intermitente. Depois de descongelar: chegam as confirmações e volta a verde. (Com o broker **desligado** desde o início não há ligação nem envio, por isso fica verde: não é falha) | Vídeo + linhas de log das confirmações atrasadas | pendente | |
| E.9 | Durante E.3, E.4 e E.8 | Olhar para o LED a ~1 m, com luz normal da sala | Distingue-se bem o forte do fraco e o LED nunca parece apagado. Se não se distinguir, anotar e o Tiago ajusta `LED_LEVEL_STRONG` / `LED_LEVEL_WEAK` | Nota com a impressão (bom / fraco demais / forte demais) | OK | 27/11: no vermelho lento (E.4 e F.4) distingue-se bem o forte do fraco. Os níveis ficam como estão. Não testado com o E.8, que não se aplica |
| E.10 | MB, broker local e depois um broker remoto na Internet | Deixar correr até haver ≥ 20 confirmações em cada caso | Latências registadas. O máximo com broker local deve ficar bem abaixo de 300 ms (senão avisar o Tiago: o amarelo normal piscaria) | Tabela nas Notas: mínimo, média e máximo para local e remoto + log em `docs/evidences/RF3/E.10.log` | pendente | |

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
| E.15 | ME, LED verde | Tirar o cartão com a placa a funcionar. Depois voltar a pô-lo | Em ≤ ~5 s "SD" passa a vermelho; depois de repor volta a verde "OK". O resto do ecrã continua a atualizar | Fotos dos dois estados + linhas "cartao remontado" do log | FALHA (27/11) | Ao tirar: "SD --" a vermelho em ≤ 5 s, resto do ecrã a atualizar (OK). Ao repor: o ecrã fica todo preto com o backlight aceso e não volta, apesar de "cartao remontado" no log e do LED verde. Suspeita: a corrente de arranque do cartão faz cair o 3,3 V do módulo e o controlador ST7735 reinicia (perde a configuração); o display não sabe e não o reinicializa. Evidências: `docs/evidences/RF4/cartao_*.jpg` e `cartao_retirado_serie.log` |
| E.16 | ME | Soltar o fio SDA do DHT20 e esperar ~20 s. Depois voltar a ligar | Temperatura e humidade passam a "--.-". Voltam aos valores na primeira leitura válida | Foto com "--.-" + linhas "sensor sem resposta" e "sensor recuperado" | OK (27/11) | "--.-" logo na 1.ª leitura falhada (antes do LED, que só muda à 3.ª); valores de volta na 1.ª leitura válida. Evidência: `docs/evidences/RF3/sensor_desligado_led_ecra.mp4` |
| E.17 | ME | Deixar correr 5 min com o ecrã ativo. Depois desligar e ler o cartão no PC | O `datalog.csv` tem ~60 linhas novas, sem buracos no `seq` e sem linhas estragadas; o oplog não tem "escrita falhou". O ecrã partilha o SPI sem atrapalhar o cartão | Cópia do CSV para `docs/evidences/RF2/` + contagem das linhas | OK | 27/11: o arranque ficou a correr ~29 min (período de 5 s), não 5 min. 346 linhas (seq 0–345), sem buracos, nenhuma linha estragada, todas com status 0. O log série dos primeiros 310 s não tem erros e o oplog não tem "escrita falhou". Ficheiros em `RF2/datalog_ecra_ligado.csv` e `RF2/ecra_ligado_serie.log` |
| E.18 | ME (TFTCS no GPIO 22, já não em 3,3 V como no lab 4) | Reset 5 vezes seguidas | O cartão monta em todos os arranques ("cartao montado" no log, sem `ESP_ERR_TIMEOUT`). Se falhar, pôr uma pull-up de 10 kΩ no TFTCS (como no SDCS) e repetir | Linhas de arranque das 5 vezes + nota se foi preciso a pull-up | FALHA (3/5) | 27/11, já com a pull-up no TFTCS: resets 3–5 montam à primeira. Reset 1: `data CRC failed` (0x109) no arranque e nas tentativas aos 6 s e 11 s, sem montar. Reset 2: 0x108 no arranque, "cartao remontado" aos 6 s, mas o config já tinha ficado nos valores por omissão. LED: reset 1 vermelho, reset 2 azul (sem SSID, mesmo com o cartão já montado), resets 3–5 verde. Não aparece `ESP_ERR_TIMEOUT`: o erro é de integridade de dados, não de CS. Log em `RF4/resets_seguidos.log` |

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

## Histórico de execuções
| Data | Commit | Blocos feitos | Quem | Resumo |
|---|---|---|---|---|
| 27/11 | 255c30a + `TFT_REV_B` = 1 | 0 (arranque) | Tiago | Falha 1: cartão com `ESP_ERR_TIMEOUT` no ACMD41 (`send_op_cond` 0x107) e ecrã a apagar ao inserir o cartão. Causa: Vin do TFT nos 3,3 V, a tensão caía com a corrente de arranque do cartão. Correção: Vin nos 5 V e pull-up de 10 kΩ no TFTCS. Falha 2: DHT20 sem resposta (`I2C transaction timeout`). Causa: sensor montado ao contrário. Correção: rodado (VDD na fila 45, GND na 47) |
| 27/11 | 255c30a + `TFT_REV_B` = 1 | A.1, B.1, B.2, E.11, E.12 | Tiago | OK: cartão, config, leituras, telemetria MQTT para o broker no PC (Wi-Fi de casa), ecrã calibrado (Rev B). Falha 3: num arranque o cartão falhou com `send_scr` 0x108; a config ficou nos defaults e o LED ficou azul (provisionamento) mesmo depois de o cartão remontar aos 6 s, porque a config só se lê no arranque. Falha 4: a meio do teste do sensor o cartão passou a dar `data CRC failed` / 0x108 / 0x109 nas leituras e escritas, e as remontagens a cada 5 s falham todas (`send_scr` 0x108). Suspeita: contacto mal feito no SPI ao mexer na breadboard. O script de captura reiniciava a placa ao abrir a porta (corrigido: DTR e RTS ficam ativos) |
