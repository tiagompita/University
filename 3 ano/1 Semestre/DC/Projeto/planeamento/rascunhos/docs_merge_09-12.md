# Documentação do merge da fase 2 (rascunho para aprovar, 09/12)

As justificações propostas estão dentro de `<!-- -->`: ficam assim até o Tiago as aprovar ou
reescrever. Nada disto é commitado com marcadores. Os números vêm de ficheiros indicados ao lado;
o que é estimativa diz ESTIMATIVA.

---

## A. README — tabela de requisitos (linhas que mudam)

| Req. | Descrição abreviada | Estado | Evidência de validação |
|---|---|---|---|
| RF1 | Aquisição periódica DHT20 (1 s – 3600 s) | validado (com a poupança ligada o período passou a ser marcado pelo `esp_timer`: 60 000 ms ±10 entre leituras; antes eram 63 a 65 s, porque os ticks do FreeRTOS se atrasam no light sleep) | [RF1](docs/evidences/RF1/), [período a 60 s](docs/evidences/RF1/merge-rnf8/) |
| RF5 | Publicação de telemetria com visualização em tempo real | validado (MQTT e WebSocket com QoS 1, dashboard web em tempo real) | [dashboard](docs/evidences/RF5/merge-rnf8/dashboard_tempo_real.png), [ws://](docs/evidences/RF5/merge-rnf8/), [payload](docs/evidences/RF4p/) |
| RF9′ | Emparelhamento BLE *LE Secure Connections* com *passkey* no TFT | validado (passkey no TFT; escritas só com ligação cifrada e autenticada; o bond fica depois de um reinício) | [RF9′](docs/evidences/RF9p/), [emparelhamento e bond](docs/evidences/RF9p/merge-rnf8/) |
| RF10 | Provisionamento em campo por BLE | validado (sem cartão: PROV no TFT, padrão do LED, SSID, password e URI por BLE) | [RF10](docs/evidences/RF10/merge-rnf8/) |
| RF11 | Estratégia de redução de consumo | funcional (light sleep automático com DFS, Wi-Fi em modem sleep e ligado só numa janela por leitura em `mqtt://` e `ws://`, anúncio BLE a 1 s, luz de fundo com janela de 30 s, tarefas mais lentas em repouso; ver RNF8) | [RNF8 v2](docs/evidences/RNF8/v2/) |
| RF16 | Comparação fundamentada entre transportes (bytes, falhas, tempo e energia) | funcional (bytes calculados, falhas e recuperação das evidências RF14 e RF17, energia por leitura medida; ver [`docs/rf16-transportes.md`](docs/rf16-transportes.md)) | [RF16](docs/rf16-transportes.md) |
| RF19 | Nível de carga da bateria no *Battery Service* BLE (0x180F) e na telemetria | validado | [RF19](docs/evidences/RF19/), [0x180F no nRF Connect](docs/evidences/RF19/merge-rnf8/) |
| RNF3 | Tempo de resposta adequado | funcional (ecrã e LED reagem ao BOOT, que acorda o nó do light sleep; um `config/set` chega no máximo um período depois, ver limitações) | |
| RNF6′ | Chave PSK de DTLS e credenciais de rede ilegíveis por qualquer interface | validado (SSID, password e PSK só com escrita no BLE; o eco `config/status` não leva SSID, password nem PSK; 0 ocorrências da PSK e da chave HMAC de teste nos logs série, na telemetria e no oplog) | [características BLE](docs/evidences/RF9/merge-rnf8/), [verificação dos logs](docs/evidences/RF7p/merge-rnf8/) |
| RNF8 | Orçamento energético (comparação de corrente média v1.0 vs. v2.0) | validado: 82,41 mA na v1, **13,68 mA** na v2 medida (−83,4 %, meta 16,48 mA). O binário entregue difere do medido (ver RNF8) | [v1](docs/evidences/RNF8/v1/), [v2](docs/evidences/RNF8/v2/) |

Notas para a tabela:
- RNF6′ só passa a validado depois de o P1 (SSID fora do eco) estar aplicado e de o oplog ser verificado.
- RNF3 sem evidência própria: TODO: decidir se se junta a do BOOT (Y.9) ou se fica sem link.

---

## B. Secção 5 da v2 (arquitetura: sinalização e gestão de energia)

### Sinalizar um evento vs. transportar os dados

A amostra viaja por canais que transportam dados: o Message Buffer do `sample_bus` (sensor →
consumidores, 16 B por amostra, ADR 0001/0002) e a fila persistente no cartão (`sd_datalog`,
ADR 0009). A tarefa da telemetria não recebe a amostra por nenhum destes canais: é **acordada** por
uma *task notification* (`xTaskNotifyGive` / `ulTaskNotifyTake`) e vai buscar os dados à fila
(`tx_next`). Os avisos que a acordam são: amostra nova (callback do `sd_datalog`), cartão montado,
IP obtido, eventos do MQTT (ligado, PUBACK, pedido de configuração) e alterações de configuração.

<!-- proposta de justificação: a notificação é só um contador de 32 bits no TCB da tarefa, sem
memória nem cópia. Vários avisos seguidos fundem-se num só acordar, e isso basta porque a tarefa
relê sempre o estado completo (pendentes, fila do cartão, pedidos) quando acorda. Uma queue com os
dados obrigava a dimensioná-la para o pior caso (rede em baixo horas seguidas) e duplicava o que já
está no cartão; com a notificação, a fonte de verdade é a fila persistente e o aviso só diz "há
trabalho". -->

O mesmo padrão aparece no ecrã (o BOOT e a passkey acordam a `display_task`), no cartão (o aviso de
montagem acorda a tarefa `sd`) e, desde o merge, no sensor (o `esp_timer` do período acorda a
`sensor_task`).

### Interfaces de gestão de energia usadas (ESP-IDF v6.1, esp32c6)

| Interface | Onde | O que faz |
|---|---|---|
| `CONFIG_PM_ENABLE` + `CONFIG_FREERTOS_USE_TICKLESS_IDLE` (selecionadas pela opção `ECONODE_POWER_SAVE`) | `components/config/Kconfig` | Ativam a gestão de energia e o tickless idle, sem os quais o light sleep automático não existe |
| `esp_pm_configure()` com `esp_pm_config_t { .max_freq_mhz, .min_freq_mhz = 40, .light_sleep_enable = true }` | `main/main.c` | DFS entre 160 e 40 MHz e light sleep automático quando todas as tarefas estão bloqueadas |
| `gpio_sleep_sel_dis()` | `main/main.c` | Os CS do cartão e do TFT mantêm o nível no sono (no C6 o tickless isola os GPIO) |
| `esp_wifi_set_ps(WIFI_PS_MAX_MODEM)` + `wifi_config_t.sta.listen_interval = 10` | `wifi_manager.c` | Modem sleep máximo: o rádio só acorda de 10 em 10 beacons |
| `esp_wifi_stop()` / `esp_wifi_start()` (`wifi_manager_radio_off` / `_on`) | `wifi_manager.c`, chamadas pela `telemetry.c` | Janela do Wi-Fi: o rádio só liga para entregar as leituras e ouvir pedidos 2 s (só `mqtt://` e `ws://`) |
| `gpio_wakeup_enable(PIN_BOOT, GPIO_INTR_LOW_LEVEL)` + `esp_sleep_enable_gpio_wakeup()` | `display.c` | O BOOT acorda o nó do light sleep (interrupção de nível, desligada enquanto o botão está em baixo) |
| Intervalo de anúncio BLE 1 s (`BLE_GAP_ADV_ITVL_MS(1000)`) | `ble_service.c` | O controlador BLE dorme entre anúncios |
| LEDC com a luz de fundo apagada 30 s depois do último toque | `display.c` | O maior consumidor fixo da v1 deixa de estar sempre aceso |
| `esp_timer_start_once()` no período do sensor | `sensor.c` | O período conta em tempo real; os ticks do FreeRTOS atrasam-se no light sleep |

<!-- proposta de justificação da escolha (vs. deep sleep): o nó tem de continuar a anunciar BLE,
aceitar emparelhamento e escritas, mostrar o ecrã com o BOOT e guardar a fila em RAM; o deep sleep
reinicia o CPU e perde tudo isso. O light sleep automático mantém a RAM e os periféricos e só
precisa de as tarefas bloquearem. -->

Documentação: [Power Management](https://docs.espressif.com/projects/esp-idf/en/v6.1/esp32c6/api-reference/system/power_management.html),
[Sleep Modes](https://docs.espressif.com/projects/esp-idf/en/v6.1/esp32c6/api-reference/system/sleep_modes.html),
[Low Power Mode (SoC)](https://docs.espressif.com/projects/esp-idf/en/v6.1/esp32c6/api-guides/low-power-mode/low-power-mode-soc.html).

---

## C. `docs/evidences/RNF8/v2/README.md` (os gráficos e o `analise.json` já estão gerados na pasta, sem commit)

# RNF8: consumo da v2 (fase 2, janela do Wi-Fi)

| Grandeza | v1 (referência) | v2 medida (D4) |
|---|---|---|
| Corrente média em 30 min | 82,41 mA | **13,68 mA** |
| Potência média a 5,0 V | 412 mW | 68,4 mW |
| Redução | — | −83,4 % (meta: 16,48 mA, 20 % da v1) |
| Mínimo e máximo instantâneos | 57,1 e 437,6 mA | 7,5 e 388,2 mA |
| Mensagens de telemetria | 30 | 29 (período real ~65 s nesta versão, ver abaixo) |

Repetições do mesmo binário: D4b 13,59 mA (30 min); captura de 10 min na app da Nordic 14,38 mA
(14,12 mA sem o primeiro minuto, que apanha o arranque). A 180 s: 12,12 mA (D5, 30 min).
Com a janela noutros transportes (5 min cada): `ws://` 13,81, `coap://` 13,37, `coaps://` 13,49 mA.

### Hash medido vs. hash entregue
- Medido: tag `rnf8-medido` = f3222b5, compilado com `sdkconfig.knobs` (parâmetros de teste nos
  valores da entrega).
- Entregue: o merge no master (hash a preencher). Diferenças: o componente de parâmetros de teste
  saiu sem mudar nenhum valor (tabela no ponto 2 do merge), sessão MQTT persistente (CONNECT com
  client_id fixo e subscrição QoS 1), janela só em `mqtt://` e `ws://`, e o período do sensor pelo
  `esp_timer`.
- **ESTIMATIVA:** com o período real a 60 s em vez de ~65 s há mais 8 % de leituras por hora:
  11,53 mA (base sem leituras) + 0,70 J / (5,0 V × 60 s) = **~13,86 mA**. Não medido (o PPK2 foi
  devolvido).

### Condições
| Condição | Valor |
|---|---|
| Tensão | 5,0 V no pino 5V, PPK2 em modo fonte, USB da placa desligado |
| Condensadores | 100 µF entre o 5V e o GND e 100 µF entre o 3V e o GND |
| Transporte | `mqtt://` para o broker no PC, QoS 1, broker a responder |
| Período | 60 s configurados (~65 s reais nesta versão) |
| Potenciómetro | a meio; a luz de fundo apaga 30 s depois do arranque e fica apagada |
| BLE | a anunciar de 1 em 1 s, sem cliente |
| Cartão | inserido |
| Duração | 2 min de estabilização + 30 min, 100 kHz (traço bruto guardado fora do repo, 720 MB) |

### Patamares (série a 1 kHz dos 30 min e uma janela a 100 kHz)
| Patamar | Nível | Tempo | Estado do sistema |
|---|---|---|---|
| Base | 10,6 mA (mediana) | 87,6 % | Light sleep com o Wi-Fi desligado, controlador BLE a dormir entre anúncios, luz de fundo apagada, LED verde fixo, cartão e sensor parados |
| CPU acordado | ~20,8 mA | 7,0 % | Tarefas periódicas acordadas (LED de 250 em 250 ms com a cor parada, brilho/BOOT de 500 em 500 ms, temporizadores do NimBLE): hipótese pelas periodicidades de 251 ms, 201 ms e 1008 ms no espectro |
| Anúncios BLE | picos até ~130 mA | < 1 % | um anúncio por segundo nos três canais (periodicidade de 1008 ms) |
| Janela do Wi-Fi | 85 a 100 mA com picos de emissão até ~330 mA | ~4,5 s por leitura | arranque do rádio, associação, IP reutilizado, MQTT (CONNECT, SUBSCRIBE, PUBLISH, PUBACK), escuta de 2 s, desassociação e paragem |

Carga acima da base por leitura (alinhada pela publicação, 29 leituras): 111 mC, 1,85 mA na média.
Por leitura, contando tudo o que não é a base dos minutos sem leitura (11,53 mA, D5): 140 mC =
0,70 J a 5,0 V.

Gráficos: [30min.png](30min.png), [periodo_60s.png](periodo_60s.png), [amostra_2s.png](amostra_2s.png),
[amostra_zoom.png](amostra_zoom.png), [repouso_300ms.png](repouso_300ms.png),
[amostra_media.png](amostra_media.png).

O que não foi medido: o firmware entregue (ver estimativa), o potenciómetro que acende a luz (se
for aplicado), `coap://`/`coaps://` sem janela no binário final (medidos no f3222b5 sem janela:
29,22 e 30,11 mA, R3/R4).

---

## D. `docs/rf16-transportes.md`

# RF16: comparação entre transportes

Leitura de referência: payload JSON de 206 a 209 bytes (média 208,5 em 66 leituras de 09/12).

### Bytes por leitura (calculados a partir do payload real; não capturados na rede)
| | MQTT (`mqtt://`) | WebSocket (`ws://`) | CoAP (`coap://`) | CoAPS (`coaps://`) |
|---|---|---|---|---|
| Dados da leitura (aplicação) | PUBLISH 2 + 2 + 22 (tópico) + 2 (id) + 208 = 236 B; PUBACK 4 B | igual + cabeçalho WS (2 a 4 B) e máscara de 4 B do cliente | CON 4 + 8 (token) + ~25 (Uri-Path) + 1 + 208 = ~246 B; ACK 4 + 8 = 12 B | o de CoAP + registo DTLS 13 B + 8 (nonce) + 8 (tag CCM-8) = ~275 B; ACK ~41 B |
| Por pacote IP | TCP/IPv4 40 B por segmento | idem | UDP/IPv4 28 B | idem |
| Ligação por janela (só com a janela) | TCP 3 pacotes, CONNECT ~30 B, CONNACK 4, SUBSCRIBE ~30, SUBACK 5, eco `config/status` ~157 B, fecho | o mesmo + pedido HTTP de upgrade (~200 B) e resposta (~130 B) | não há janela em CoAP | não há janela; handshake DTLS só quando a sessão é nova |

TODO: confirmar os bytes com uma captura no broker/servidor ou no Wireshark depois do merge (a
placa no USB, 5 leituras por transporte).

### Falhas e restabelecimento (das evidências existentes)
| | Comportamento | Restabelecimento | Evidência |
|---|---|---|---|
| MQTT/WS com janela | broker parado 3 min: as leituras ficam no cartão; cada janela tenta 20 s e fecha | 1.ª chegada 5 s depois de o broker voltar; as 6 atrasadas por ordem | [RF17/merge-rnf8](evidences/RF17/merge-rnf8/) |
| CoAP | servidor parado 305 s: esperas de 2, 4, 8 e 16 s entre tentativas, sem perdas | entrega retomada 62 s depois; 37 amostras em 13 s, por ordem | [RF14/servidor-parado-5min](evidences/RF14/servidor-parado-5min/) |
| CoAPS | igual ao CoAP mais o handshake; PSK errada é recusada | handshake de ~180 ms no servidor | [RF15](evidences/RF15/) |

### Energia por leitura (medida com o PPK2)
| | Com a janela (f3222b5, mqtt 30 min, os outros 5 min) | Sem janela (f3222b5, 10 min cada) |
|---|---|---|
| `mqtt://` | 0,70 J (n = 29 leituras, D4) | média 30,99 mA → 9,30 J por período de 60 s (n = 10) |
| `ws://` | 0,74 J (n ≈ 5, T1) | 29,12 mA → 8,74 J (n = 9) |
| `coap://` | 0,60 J (n ≈ 5, T2) | 29,22 mA → 8,77 J (n = 9) |
| `coaps://` | 0,64 J (n ≈ 5, T3; um handshake por janela) | 30,11 mA → 9,03 J (n = 9) |
| Handshake DTLS isolado | ~55 mJ (n = 1) | |

Como se calcula: com a janela, (média − 11,53 mA de base sem leituras) × 5,0 V × período real
(~65 s); sem a janela, média × 5,0 V × 60 s (a energia por leitura isolada não se separa do ruído
do rádio sempre associado: desvio-padrão quase do tamanho do valor). Incerteza: os valores de 5 min
(n ≈ 5) têm erro grande; a diferença entre `ws://` e `mqtt://` (0,04 J) e entre `coap://` e
`coaps://` (0,04 J) está dentro dela. Só a ordem "CoAP gasta menos por leitura que MQTT" se repete
nas duas condições.

No firmware entregue, `coap://` e `coaps://` não usam a janela (Observe e `POST /config` precisam
do rádio ligado): a coluna "com a janela" de CoAP é a medida do branch e serve só para a comparação.

<!-- proposta de conclusão: para o EcoNode, MQTT com a janela é o melhor compromisso: entrega
confirmada, configuração remota pelo broker sem o nó estar ligado (sessão persistente) e 0,70 J por
leitura. O CoAP gasta ~15 % menos por leitura, mas obriga a ter o rádio ligado para ser servidor
(Observe, /config), o que dá ~29 mA em vez de ~14 mA. -->

---

## E. ADR — secções "Atualização" (no fim de cada um)

### 0002 (aceite) — acrescentar à "Atualização para a v2"
- **Período do sensor pelo `esp_timer` (09/12):** a `sensor_task` deixou de usar o
  `xTaskDelayUntil`: um `esp_timer` de uma só vez acorda-a no fim de cada período. As prioridades e
  as stacks não mudam.
  <!-- proposta: com o light sleep automático os ticks do FreeRTOS atrasam-se 5 a 8 % (perde-se a
  fração de tick em cada sono) e 60 s davam 63 a 65 s; o esp_timer conta pelo relógio que continua
  durante o sono. -->

### 0003 (aceite) — acrescentar à "Atualização para a v2"
- **Estado da telemetria com o rádio desligado (09/12):** quando a janela do Wi-Fi fecha, o
  `system_status` fica com o último estado da telemetria (o ecrã e o LED não mostram "desligado"
  entre leituras).
  <!-- proposta: o rádio desligado de propósito não é uma falha; mostrar "desligado" de minuto a
  minuto enganava o utilizador. -->

### 0008 (proposto) — "Atualização (09/12)"
- `config/set` subscrito com QoS 1 numa sessão persistente (client_id `econode-<node_id>`): com a
  janela do Wi-Fi o pedido espera no broker e chega na janela seguinte (atraso máximo de um período).
- O eco `config/status` deixa de levar o `wifi_ssid` (se o P1 for aplicado).
- Um `config/set` que chega com outro por tratar recebe `err_busy` com o counter dele (se o P5 for
  aplicado).
  <!-- proposta: sem sessão persistente o pedido perdia-se sempre que o nó estava com o rádio
  desligado, ou seja, quase sempre. -->

### 0009 e 0010 (propostos)
- 0009: a entrega pela fila do cartão faz-se por janelas em `mqtt://`/`ws://`; nada muda na fila.
- 0010: em `coap://`/`coaps://` não há janela; o comportamento do ADR fica igual.

---

## F. Limitações (secção nova no README, "Limitações conhecidas")

- Com a janela do Wi-Fi (`mqtt://` e `ws://`) um `config/set` chega no máximo um período depois de
  enviado; o dashboard avisa e espera um período + 30 s.
- Um `config/set` enviado com outro ainda por tratar recebe `err_busy` e tem de ser repetido.
- Depois de uma reversão do RF7′, o eco `reverted` e a primeira leitura saem na janela seguinte
  (sem perdas).
- Com a janela o nó publica um eco de estado em cada ligação (de minuto a minuto); já está incluído
  no consumo medido.
- Observe (CoAP): a primeira notificação NON logo a seguir a uma troca de URI pode perder-se (é NON,
  sem confirmação); as seguintes chegam.
- Com a janela o Observe e o `POST /config` só existem em CoAP, onde o rádio fica ligado.
- O ecrã de emparelhamento é de ecrã inteiro ("BLE PIN"), diferente do da maquete.
- O consumo medido é o do binário da tag `rnf8-medido`; o do binário entregue é uma estimativa.
