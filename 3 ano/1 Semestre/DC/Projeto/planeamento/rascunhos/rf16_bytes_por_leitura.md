# RF16 — bytes por leitura (parte analítica, rascunho)

Análise feita só por leitura do código (working tree de 07/12/2026), sem build nem captura.
Os números são **previsões**; o RF16 pede medições próprias, por isso esta tabela só serve para comparar com a captura (secção 6).

## 0. O requisito

O RF16 **não está no `projeto_v1.pdf`** (só vai até aos requisitos da 1.ª fase). Está no `projeto_v2.pdf`, secção 2.1:

> RF16. A documentação deve apresentar uma comparação fundamentada, com medições próprias, entre os transportes implementados, considerando no mínimo: número de bytes transmitidos por leitura, comportamento perante perda de ligação, tempo de restabelecimento e energia consumida por leitura reportada.

Na secção 7 do mesmo PDF o RF16 faz parte do "âmbito completo" (valorização adicional). Este rascunho cobre só o primeiro dos quatro pontos (bytes por leitura).

> **Estado deste rascunho (08/12):** as referências `telemetry.c:linha` foram atualizadas para o commit `5c5a27e`. **As contas de bytes ainda são as do payload antigo, de nove campos.** O payload atual tem mais dois (`boot_id` e `utc`, ver `telemetry.c:181-194`), por isso os totais das secções 2, 3 e 5 estão por refazer. O `mqtt_cfg` também passou a definir o `message_retransmit_timeout` (10 s), que não muda os bytes de uma entrega sem falhas.

## 1. O que o código faz (confirmado)

| Facto | Onde |
|---|---|
| `mqtt://` e `ws://` vão os dois para o `esp-mqtt`; `ws://` é **MQTT sobre WebSocket**, não WebSocket direto | `components/telemetry/telemetry.c:1447-1451`; `managed_components/espressif__mqtt/mqtt_client.c:389-402` (subprotocolo `mqtt`, `mqtt_client.h:37`) |
| `coap://` e `coaps://` vão para o libcoap | `telemetry.c:1452-1456` |
| MQTT **3.1.1** (não 5) | `sdkconfig:4480` `CONFIG_MQTT_PROTOCOL_311=y`; esp-mqtt 1.1.0 (`dependencies.lock`) |
| PUBLISH com **QoS 1**, retain 0 | `telemetry.c:579` `esp_mqtt_client_publish(..., 0, 1, 0)` |
| Tópico `econode/1019/telemetry` (22 bytes) | `telemetry.c:553` (`topic_for`, `:400`) + `sdcard/config.json` (`topic_base` = `econode/1019/`) |
| Keepalive MQTT **120 s** (omissão; o `mqtt_cfg` só define URI e `reconnect_timeout_ms`) | `telemetry.c:531-536`; `espressif__mqtt/lib/include/mqtt_config.h:56` |
| PINGREQ sai quando passam **60 s** (keepalive/2) desde o último CONNACK/PINGRESP. Um PUBLISH **não** reinicia o contador | `mqtt_client.c:803`, `:1821`, `:2056` (únicos sítios, além do init, onde `keepalive_tick` é escrito) |
| Client ID `ESP32_xxXXXX` (12 bytes), clean session, sem LWT, sem user/password | `espressif__mqtt/lib/platform_esp32_idf.c:38`; `telemetry.c:531-536` |
| CoAP: **CON POST**, token de **8 bytes** aleatório | `telemetry.c:43`, `:1238`, `:1245-1249` |
| CoAP: uma opção Uri-Path por segmento do path, Content-Format = 50 (`application/json`) | `telemetry.c:1204-1221`, `:1255-1259`; `coap3/coap_pdu.h:127,128,219` |
| CoAP: sem Uri-Host, sem Block (usa `coap_add_data`, PDU < 1152) | `telemetry.c:1261`; `coap_pdu.h:41` |
| Sem TLS no MQTT/WS: `mqtts://` e `wss://` são recusados | `telemetry.c:1447-1460` |
| DTLS só com `coaps://` (PSK). Com `coap://` é UDP simples | `telemetry.c:1098`, `:1161-1175` |
| Sem `TCP_NODELAY` (Nagle ligado), sem TCP timestamps, sem window scale, sem SACK | não há `NODELAY` em `tcp_transport/`, `esp-tls/` nem no esp-mqtt; `sdkconfig:3566`; `CONFIG_LWIP_WND_SCALE` ausente |
| Frame WebSocket do cliente: binário, FIN, **mascarado**, e escrito em **duas** chamadas `esp_transport_write` (cabeçalho, depois dados) | `esp-idf/components/tcp_transport/transport_ws.c:407-470`, `:495` |

Atenção ao período: o `sdcard/config.json` do repo tem `sample_period_s` = 30. Os 60 s e 5 s da tabela são os pedidos para esta análise.

## 2. Payload JSON

Gerado por cJSON em `serialize_record_json()` (`telemetry.c:167-200`), com `cJSON_PrintUnformatted` (sem espaços). É o mesmo nos três transportes. Nove campos, por esta ordem:

```
{"format_version":2,"sample_version":1,"seq":N,"timestamp_ms":N,"temperature_c":X,"humidity_pct":X,"battery_pct":N,"sensor_status":N,"pending":N}
```

- `format_version` = 2 (`telemetry.h:20`); `sample_version` = 1 (`common` `SAMPLE_FORMAT_VERSION`).
- `seq`, `timestamp_ms`: `uint32_t` (ms desde o arranque, `sensor.c:193`).
- `temperature_c`, `humidity_pct`: centésimas / 100.0. O cJSON 1.7.19 imprime inteiros com `%d` e o resto com `%1.15g` (`cJSON.c:616-623`), por isso **os zeros à direita caem**: 20.90 sai `20.9`, 23.00 sai `23`. O tamanho varia de leitura para leitura.
- `battery_pct`: 0 a 100; `sensor_status`: 0 a 3; `pending`: 0 a 63 (fila RAM de 64, `telemetry.c:33`).

| Caso | Valores | Bytes |
|---|---|---|
| Mínimo plausível | seq 0, ts 1234, `5`, `0`, bat 0, pend 0 | **148** |
| Típico (usado nas contas) | seq 1234, ts 43200000 (12 h), `23.45`, `45.67`, bat 100, pend 0 | **165** |
| Máximo | seq e ts 4294967295, `-12.34`, `99.99`, bat 100, status 3, pend 63 | **175** |

A parte fixa (chaves, aspas, vírgulas) é a maioria do payload: só os nomes dos campos são mais de 100 bytes. A diferença entre transportes vai ser pequena em relação a isto.

Daqui para a frente **P = 165**.

## 3. Bytes por leitura, camada a camada

Contas ao nível IP (campo Total Length do IPv4). IPv4 = 20 bytes sem opções; TCP = 20 bytes sem opções nos segmentos de dados; UDP = 8. Não inclui 802.11/Ethernet (ver secção 5).

### 3.1 `mqtt://` (MQTT 3.1.1 sobre TCP)

PUBLISH (MQTT 3.1.1 §3.3):

| Parte | Bytes |
|---|---|
| Fixed header: 1 byte de tipo/flags (0x32) + Remaining Length | 1 + 2 = 3 |
| Topic Name: 2 de comprimento + 22 | 24 |
| Packet Identifier (QoS 1) | 2 |
| Payload | 165 |
| **Pacote MQTT** | **194** |

Remaining Length = 24 + 2 + 165 = 191, que precisa de 2 bytes (> 127, §2.2.3). Com P ≤ 101 seria 1 byte; não acontece com este JSON.

PUBACK (§3.4): 2 de fixed header + 2 de Packet Identifier = **4**.

| Pacote | Sentido | IP + TCP | MQTT | Total |
|---|---|---|---|---|
| PUBLISH | nó → servidor | 40 | 194 | 234 |
| PUBACK (leva o ACK TCP do PUBLISH) | servidor → nó | 40 | 4 | 44 |
| ACK TCP do PUBACK | nó → servidor | 40 | 0 | 40 |

Por leitura: nó → servidor **274**, servidor → nó **44**, total **318**.

### 3.2 `ws://` (MQTT 3.1.1 sobre WebSocket sobre TCP)

O pacote MQTT é o mesmo (194). Por cima leva o cabeçalho de frame WebSocket (RFC 6455 §5.2):

| Frame | Cabeçalho |
|---|---|
| Cliente → servidor, 194 bytes de dados | 2 base + 2 de comprimento estendido (≥ 126) + 4 de masking key (§5.3, obrigatória no cliente) = **8** |
| Servidor → cliente, PUBACK de 4 bytes | 2 base, sem máscara = **2** |

O `_ws_write` envia o cabeçalho e os dados em duas escritas no socket (`transport_ws.c:455` e `:463`). Com Nagle ligado, o lwIP manda o cabeçalho sozinho e segura os dados até chegar o ACK desse segmento (`lwip/priv/tcp_priv.h:100`). Resultado esperado: **dois segmentos TCP por PUBLISH** e um ACK puro do servidor pelo meio.

| Pacote | Sentido | IP + TCP | Dados | Total |
|---|---|---|---|---|
| Cabeçalho WS | nó → servidor | 40 | 8 | 48 |
| ACK TCP do cabeçalho | servidor → nó | 40 | 0 | 40 |
| Dados do frame (PUBLISH mascarado) | nó → servidor | 40 | 194 | 234 |
| Frame com o PUBACK | servidor → nó | 40 | 2 + 4 | 46 |
| ACK TCP do PUBACK | nó → servidor | 40 | 0 | 40 |

Por leitura: nó → servidor **322**, servidor → nó **86**, total **408**.

Se a captura mostrar o frame num só segmento, o total desce para 40 + 8 + 194 + 46 + 40 = 328.

Efeito lateral a ver na captura: o segundo segmento só sai depois do ACK do primeiro. Se o PC atrasar esse ACK (delayed ACK), cada leitura por `ws://` fica com o rádio à espera mais tempo. Isto pesa na energia por leitura, que é outro ponto do RF16.

### 3.3 `coap://` (CoAP sobre UDP)

Pedido (RFC 7252 §3), com o path `econode/1019/telemetry` do URI usado nos testes (`coap://<IP>:5683/econode/1019/telemetry`):

| Parte | Bytes |
|---|---|
| Cabeçalho fixo (Ver, T = CON, TKL = 8, Code 0.02 POST, Message ID) | 4 |
| Token | 8 |
| Uri-Path `econode` (opção 11: 1 de delta/comprimento + 7) | 8 |
| Uri-Path `1019` (delta 0: 1 + 4) | 5 |
| Uri-Path `telemetry` (delta 0: 1 + 9) | 10 |
| Content-Format = 50 (opção 12, delta 1: 1 + 1) | 2 |
| Payload marker 0xFF | 1 |
| Payload | 165 |
| **Mensagem CoAP** | **203** |

Todos os deltas e comprimentos são < 13, por isso cada opção tem 1 byte de cabeçalho (§3.1). Sem path no URI, o código usa `topic_base` + `/telemetry` (`telemetry.c:1142`), que dá `econode/1019//telemetry`; o segmento vazio é ignorado (`:1213`), por isso as opções são as mesmas.

Resposta: ACK piggybacked (§5.2.1) com o mesmo Message ID e o mesmo token: 4 + 8 = **12**. É o que o `planeamento/tools/coap_tool.py:125-127` devolve (2.04, sem opções nem payload). O nó aceita qualquer 2.xx com o token certo (`telemetry.c:844-856`).

| Pacote | Sentido | IP + UDP | CoAP | Total |
|---|---|---|---|---|
| CON POST | nó → servidor | 28 | 203 | 231 |
| ACK 2.04 | servidor → nó | 28 | 12 | 40 |

Por leitura: nó → servidor **231**, servidor → nó **40**, total **271**.

## 4. Custo de ligação e de manutenção (não é por leitura)

### 4.1 Uma vez por ligação

| Passo | `mqtt://` nó→srv | `mqtt://` srv→nó | `ws://` nó→srv | `ws://` srv→nó |
|---|---|---|---|---|
| SYN / SYN-ACK (TCP de 24: opção MSS) | 44 | 44 | 44 | 44 |
| ACK do handshake | 40 | | 40 | |
| HTTP `GET / HTTP/1.1` com Upgrade (223 bytes) | | | 263 | |
| HTTP `101 Switching Protocols` (~159 bytes) | | | | ~199 |
| CONNECT (26 bytes MQTT) | 66 | | 46 + 66 | 40 (ACK do cabeçalho WS) |
| CONNACK (4 bytes MQTT) | | 44 | | 46 |
| ACK do CONNACK | 40 | | 40 | |
| **Total** | **190** | **88** | **499** | **~329** |

- CONNECT (§3.1): fixed header 2 + nome do protocolo 6 (`MQTT`) + nível 1 + flags 1 + keepalive 2 + client ID 2 + 12 = 26.
- O pedido de upgrade vem do `snprintf` de `transport_ws.c:204-210`, mais `Sec-WebSocket-Protocol: mqtt` (`:220`) e a linha vazia (`:247`). Os 223 bytes são para `Host: 192.168.1.207:9001` e path `/`; mudam com o comprimento do IP e do porto.
- Total: `mqtt://` **278** bytes, `ws://` **~828** bytes. Amortizado em N leituras é 278/N e 828/N. Numa hora sem quedas a 60 s dá 4,6 e 13,8 bytes por leitura; a 5 s dá 0,4 e 1,2.
- `coap://`: **0**. Não há handshake e o libcoap não tem keepalive ativo em UDP (o código não chama `coap_context_set_keepalive`).
- Não contado em nenhum: DNS (os testes usam IP literal), ARP, DHCP, fecho da ligação (FIN ou RST).

### 4.2 Keepalive MQTT (por tempo, não por leitura)

Um PINGREQ a cada ~60 s (secção 1), com ou sem publicações. No máximo 60 por hora.

| | nó → servidor | servidor → nó | Total |
|---|---|---|---|
| `mqtt://`: PINGREQ (40 + 2), PINGRESP (40 + 2), ACK (40) | 82 | 42 | **124** |
| `ws://`: cabeçalho WS (40 + 6), ACK (40), dados (40 + 2), PINGRESP (40 + 2 + 2), ACK (40) | 128 | 84 | **212** |

Por hora: `mqtt://` 60 × 124 = **7440**; `ws://` 60 × 212 = **12720**. No período de 60 s isto é quase uma leitura extra por cada leitura, em pacotes.

### 4.3 TLS / DTLS

- `mqtt://` e `ws://`: sem TLS. O código não aceita `mqtts://` nem `wss://`.
- `coap://`: sem DTLS. O DTLS com PSK existe no código para `coaps://` (RF15), que não é um dos três transportes desta comparação. O custo do DTLS não foi calculado aqui.

### 4.4 CoAP: a tarefa acorda de 1 em 1 s (custo em tempo de processador, não em bytes)

Em `coap://` e `coaps://` o nó também é servidor (recursos `telemetry` e `config`), e o libcoap só lê o socket quando a tarefa da telemetria o chama. Por isso, com o contexto CoAP criado, a tarefa deixa de dormir até ser acordada:

| Situação | Espera da tarefa | Onde |
|---|---|---|
| `mqtt://` e `ws://` | sem prazo (`portMAX_DELAY`), acorda com uma amostra ou um evento | `telemetry.c:1608` |
| CoAP, sem observadores | 1 s (`COAP_IDLE_POLL_MS`) | `telemetry.c:54`, `:1610-1614` |
| CoAP, com observadores, ou à espera do ping ou do handshake | 100 ms (`COAP_IO_STEP_MS`) | `telemetry.c:40`, `:1610-1614` |

- **Bytes: 0.** Sem pedidos de fora, o `coap_io_process(..., COAP_IO_NO_WAIT)` (`telemetry.c:1620`) não envia nada: o código não ativa keepalive no libcoap. As contas da secção 3.3 não mudam.
- **Acordares: 3600 por hora** sem observadores, 36000 com observadores, contra os acordares por amostra do MQTT (60 por hora a 60 s). O MQTT, em troca, tem os 60 PINGREQ por hora da secção 4.2, que ligam o rádio; os acordares do CoAP não transmitem.
- **Energia: por medir.** Hoje o nó não tem gestão de energia (RF11 em curso), por isso a diferença não se vê na corrente média. Com light sleep automático, o CoAP limita cada período de sono a 1 s (100 ms com observadores), o que pesa na comparação de energia do RF16 e na medição final do RNF8.
- Efeito no tempo de resposta: um pedido ao `config` ou um registo de Observe espera no máximo 1 s pela tarefa, abaixo dos 2 s da primeira retransmissão de um cliente CoAP.

## 5. Tabela final

P = 165 bytes. Bytes ao nível IP. Uma leitura = um PUBLISH/POST confirmado à primeira, sem retransmissões.

| | `mqtt://` | `ws://` | `coap://` |
|---|---|---|---|
| Payload | 165 | 165 | 165 |
| Cabeçalho de aplicação, nó → servidor | 29 (MQTT) | 29 (MQTT) + 8 (WS) = 37 | 38 (CoAP) |
| Confirmação de aplicação, servidor → nó | 4 (PUBACK) | 4 + 2 (WS) = 6 | 12 (ACK 2.04) |
| Pacotes IP por leitura | 3 | 5 | 2 |
| **Nó → servidor por leitura** | **274** | **322** | **231** |
| **Servidor → nó por leitura** | **44** | **86** | **40** |
| **Total por leitura** | **318** | **408** | **271** |
| Relativo ao CoAP | +17 % | +51 % | — |
| Leituras, período 60 s: 60 × total | 19 080 | 24 480 | 16 260 |
| Keepalive por hora | 7 440 | 12 720 | 0 |
| **Total por hora, período 60 s** | **26 520** | **37 200** | **16 260** |
| Leituras, período 5 s: 720 × total | 228 960 | 293 760 | 195 120 |
| **Total por hora, período 5 s** | **236 400** | **306 480** | **195 120** |
| Ligação (uma vez, fora dos totais) | 278 | ~828 | 0 |

Com o payload mínimo (148) ou máximo (175), somar −17 ou +10 a cada linha "por leitura"; os cabeçalhos não mudam.

Leitura dos números:
- A 5 s o que manda é o payload JSON e os 40 bytes de IP + TCP por segmento; o CoAP ganha ~17 % ao MQTT e ~36 % ao WS.
- A 60 s o keepalive do MQTT passa a pesar: `mqtt://` gasta 63 % mais do que o CoAP e `ws://` 129 % mais.
- O `ws://` nunca compensa em bytes. A sua justificação é outra (passar em proxies/browsers).

### Suposições (não saem do código)

1. **S1.** O servidor junta o ACK TCP ao PUBACK/PINGRESP/CONNACK no mesmo segmento. Se mandar um ACK puro à parte, somar 40 bytes servidor → nó por cada caso.
2. **S2.** O nó responde ao PUBACK/PINGRESP com um ACK TCP puro (não há dados para o levar; o delayed ACK do lwIP expira antes da leitura seguinte).
3. **S3.** Em `ws://`, cabeçalho e dados do frame saem em dois segmentos e o servidor confirma o primeiro com um ACK puro. Decorre do código (duas escritas + Nagle), mas não foi observado.
4. **S4.** O servidor CoAP responde com ACK piggybacked de 12 bytes (verdade para o `coap_tool.py`; outro servidor pode juntar opções ou payload, ou responder em separado com ACK vazio + CON).
5. **S5.** A resposta `101` do mosquitto tem ~159 bytes (estimativa, depende da versão do libwebsockets).
6. **S6.** O servidor não usa opções TCP nos segmentos de dados (o lwIP não oferece timestamps nem SACK no SYN, por isso não devia) e o SYN-ACK só traz MSS.
7. **S7.** Sem retransmissões nem duplicados. O esp-mqtt reenvia um QoS 1 por confirmar ao fim de 1 s (`mqtt_config.h:114`) e o CoAP ao fim de 2 a 3 s (RFC 7252 §4.8). O `CONTEXTO.md` já regista duplicados por retransmissão a ~1 s; se o PUBACK demorar mais de 1 s, os bytes por leitura do MQTT duplicam.
8. **S8.** Ninguém está registado como observador do recurso `/telemetry` (RFC 7641). Com um observador, cada leitura gera ainda uma notificação 2.05 com o JSON completo.
9. **S9.** Ligação estável durante a hora (uma só ligação TCP).
10. **S10.** PINGREQ exatamente 60 por hora; na prática é um pouco menos (60 s + tempo de resposta + latência da tarefa).

### Fora do âmbito

Bytes no ar: cada pacote IP leva ainda o cabeçalho 802.11 (MAC, CCMP, LLC/SNAP, FCS) e cada trama unicast tem um ACK 802.11. Isto é proporcional ao **número de pacotes** (3, 5 e 2 por leitura), o que alarga a diferença a favor do CoAP. Não se vê numa captura feita no PC.

## 6. Plano de confirmação por captura

**Onde:** no PC que corre o mosquitto / `coap_tool.py` (o `192.168.1.207` dos testes), na interface da rede local, com o Wireshark ou o `tcpdump`/`dumpcap`. Uma captura por transporte, cada uma a começar com reset do nó para apanhar a ligação. Deixar correr pelo menos 3 minutos com período de 5 s (36 leituras e 2 ou 3 PINGREQ).

| Transporte | URI no nó | Filtro de captura | Filtro de visualização |
|---|---|---|---|
| `mqtt://` | `mqtt://<PC>:1883` | `host <IP_NO> and tcp port 1883` | `mqtt` ou `tcp.port == 1883` |
| `ws://` | `ws://<PC>:9001/` | `host <IP_NO> and tcp port 9001` | `tcp.port == 9001` (Decode As → HTTP para ver `websocket` e `mqtt`) |
| `coap://` | `coap://<PC>:5683/econode/1019/telemetry` | `host <IP_NO> and udp port 5683` | `coap` |

**O que comparar:**

1. Coluna `ip.len` de cada pacote contra as tabelas da secção 3 (o `frame.len` tem mais 14 bytes de Ethernet). Exemplo: `tshark -r f.pcapng -Y "ip.src == <IP_NO>" -T fields -e frame.time_relative -e ip.len -e tcp.len`.
2. Tamanho do payload: `mqtt.len` / `data.len` do CoAP contra P, para várias leituras (confirma os zeros à direita cortados).
3. Número de pacotes por leitura: 3, 5 e 2. Em `ws://`, ver se há mesmo dois segmentos (S3) e medir o tempo entre o cabeçalho e os dados.
4. ACKs TCP: piggybacked ou puros (S1, S2), e opções TCP nos segmentos (S6).
5. PINGREQ: intervalo real (S10) e se aparece mesmo com publicações a cada 5 s.
6. Ligação: bytes do SYN até ao CONNACK contra a secção 4.1; tamanho real do `101` (S5).
7. CoAP: código e tamanho do ACK (S4), token de 8 bytes, as três opções Uri-Path e o Content-Format 50.
8. Total: Statistics → Conversations dá os bytes A → B e B → A; dividir pelo número de leituras e comparar com a tabela final. Retirar os 14 bytes de Ethernet por pacote, ou comparar já com esse acréscimo.
9. Retransmissões: `tcp.analysis.retransmission`, `mqtt.dupflag == 1` e Message ID repetido no CoAP (S7).

O que a captura medir substitui esta tabela na documentação; a parte analítica fica como explicação das diferenças.
