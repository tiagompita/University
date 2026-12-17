# Fase 2 do RNF8: Wi-Fi ligado só numa janela por período (por aprovar)

Branch `rnf8-janelas`, a partir do 890b7aa. O master não muda. Tudo atrás de uma opção Kconfig nova, `ECONODE_WIFI_WINDOW` (depende da `ECONODE_POWER_SAVE`); desligada, o firmware é o do 890b7aa.

## Ciclo de uma janela

1. O sensor tira a amostra e o `sd_datalog` grava-a no cartão (como hoje). O aviso da amostra acorda a `telemetry_task`.
2. A `telemetry_task` pede ao `wifi_manager` para ligar o rádio (`esp_wifi_start` + associação, pelo caminho que já existe).
3. Com IP: arranca o transporte configurado (cliente MQTT/WS novo, ou sessão CoAP/DTLS nova).
4. Envia tudo o que está pendente, por ordem de `seq`, cada amostra só depois da confirmação (PUBACK ou ACK), como hoje.
5. Fica N segundos à escuta (N = 2 s para começar) para um `config/set` ou um `POST /config`.
6. Pára o transporte, desassocia e faz `esp_wifi_stop`. Dorme até à amostra seguinte.

Prazo: se em 20 s não houver IP ou o transporte não ligar, a janela fecha e tenta-se na amostra seguinte. As amostras ficam no cartão e saem por ordem na janela em que a rede voltar (RF17).

## O que mantém a janela aberta

- Fila com pendentes e transporte ligado (escoa tudo antes de fechar).
- Janela de 60 s do RF7′ ativa (`config_window_active()`): a rede fica ligada até à confirmação ou à reversão, exatamente como hoje. Uma escrita de rede por BLE abre logo uma janela.
- Mudança de URI por aplicar (`s_uri_reload_pending`) ou confirmação por tratar.
- Primeiro arranque: a primeira janela espera pelo SNTP (no máximo 15 s), para o `utc` existir.

## Efeito em cada requisito

| | Com as janelas |
|---|---|
| RF5′, RF17 | Igual: nada sai do cartão sem confirmação; ordem por `seq` |
| RF7′ | Igual dentro da janela. Um `config/set` só é recebido durante a janela: atraso até um período. O broker não guarda o pedido (QoS 0, sem sessão), por isso quem envia tem de o fazer quando vê chegar a telemetria |
| RF13 | Os quatro transportes passam pela mesma janela. MQTT/WS: ligação nova por janela. CoAP/CoAPS: sessão nova por janela (em `coaps://`, um handshake DTLS por janela) |
| RF14 (Observe) | O servidor CoAP do nó só responde durante a janela; os registos de Observe perdem-se quando o rádio desliga. É a maior perda funcional |
| SNTP | Sincroniza na primeira janela; depois o relógio corre sozinho e acerta quando calhar numa janela |
| RF18 | `Pend` e `seq` no ecrã continuam a contar fora da janela |
| LED e TFT | Fora da janela mostram o último estado conhecido da rede (não passam a "erro" por o rádio estar desligado de propósito) |
| BLE | Sempre a anunciar e descobrível; as escritas funcionam fora da janela |

## Onde se mexe

- `wifi_manager` (do Dinis): duas funções novas, `wifi_manager_radio_on()` e `wifi_manager_radio_off()`, e uma flag para não tentar religar quando o desligar é pedido.
- `telemetry.c`: estado da janela na `telemetry_task` (abrir, prazo, escuta de N s, fechar).
- `Kconfig`: `ECONODE_WIFI_WINDOW` e `ECONODE_WIFI_WINDOW_LISTEN_MS`.

## Estimativa a partir da D2 (30,60 mA)

Na D2 o nó passa 19 % do tempo acima de 60 mA (média 89 mA): é o rádio Wi-Fi, e vale cerca de 17 mA da média. O resto são dois patamares, 10,5 mA (a dormir) e 21 mA (acordado).

Com o Wi-Fi desligado fora da janela ficam o patamar de sono, o anúncio BLE e uma janela de 3 a 4 s a cerca de 90 mA por minuto (4,5 a 6 mA de média). **Espero 16 a 20 mA a 60 s**: a meta de 16,48 mA fica no limite e pode precisar das outras alavancas (tarefas que acordam de 50 e de 100 em 100 ms, potência de TX, N). A 180 s a parte da janela cai para um terço.
