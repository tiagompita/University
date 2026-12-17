# Caça a bugs com 4 agentes em paralelo (10/12, só análise, firmware 26c8bfc)

Agentes: pentest estático da config remota, falhas silenciosas, memória/concorrência, testes de
propriedades no PC (remote_config.c real com cJSON real, ASan/UBSan, ~4000 casos aleatórios;
3000 assinaturas do dashboard contra o firmware; ~30 000 execuções do evid_filter).
Nada foi alterado no repo. ✔ = confirmado por mim no código.

## Confirmados e com consequência real
1. ✔ **Dashboard confia no counter do `config/status` (não autenticado)** — `dashboard/app.js:608`.
   Quem tem escrita no broker (sem auth) publica `{"counter":1e300}` em `config/status`; o dashboard
   passa a assinar com esse counter; o nó grava-o na NVS (ver 2) e a configuração remota fica
   bloqueada em `err_replay` para sempre (a NVS não se apaga). Correção pequena: ignorar counters do
   status acima de `Date.now()` + margem. (O dashboard é do Claude, não é matéria da UC.)
2. ✔ **Counter e período convertidos de double sem limite superior** — `remote_config.c:217-218`, `:243`.
   `(uint64_t)1e300` é UB; no C6 provavelmente satura em UINT64_MAX (não confirmado em RISC-V).
   Exige pedido assinado (ou o caminho 1). Correção: recusar counter ≥ 2^53 e período > 3600 antes do cast.
3. **Ciclo de remontagens do cartão se o `queue_load` falhar sempre** (cartão só de leitura/FAT
   cheio) — `sd_datalog.c:587-590`, `sd_card.c:149-177`. Sem backoff: remonta em ciclo e, com a
   janela, abre o rádio a cada ciclo. Certeza média, não testado.
4. ✔ **`queue_ack` com erro ignorado** — `telemetry.c:435`. É intencional ("duplicado aceite,
   ADR 0009"), mas com falha persistente do cursor a mesma amostra é reenviada em ciclo, não só uma vez.

## Já documentados como limitação (nada a fazer)
- Password e PSK em claro no `config/set` / `POST /config` (HMAC autentica, não cifra) — README e ADR 0008.
- `GET /config` e Observe sem autenticação (qualquer host da LAN mantém o nó acordado em CoAP).

## Menores / discutíveis
- Chave HMAC e password na NVS sem cifra (ataque físico; flash encryption desligada). Declarar fora do âmbito?
- Falha do sensor publicada como 0.0 com `sensor_status` de erro — escolha de desenho (`sensor.c:207`).
- seq volta a 0 se a NVS falhar no `seq_reserve` (só oplog avisa) — `sensor.c:77-82`.
- `counter_save` falhado só dá ESP_LOGW: após reinício um pedido antigo volta a ser aceite.
- Perda na RAM cheia sem cartão só vai para o log série.
- `s_win_wake` não limpo no fecho: janela pode reabrir logo a seguir (só consumo).
- `esp_mqtt_client_start` com retorno ignorado; envio MQTT com OOM volta sem espera (ciclo apertado).
- RST CoAP falsificado com o MID do ping confirma uma URI nova (spoofing na LAN, certeza média).
- `\u0000` no cmd: aceite com MAC do prefixo (só maleabilidade, sem ganho para atacante).
- Corrida sem lock em `s_last_ip` no wifi_manager (código do Dinis; corrige-se no DHCP seguinte).
- `evid_filter.py`: SSID com `, aid = `, SSID não-ASCII escapado `é...` e `wifi:BSSID=` passam
  no `check` (não ocorrem nos registos reais atuais).

## Por medir na placa
- High water mark da stack: NimBLE host (4096, escrita BLE → config_apply → save no cartão),
  Tmr Svc (2048, esp_wifi_set_config), tarefa sd_card (4096, merge_on_mount). Escritas BLE com
  cartão correram bem 3× hoje, mas sem medir a margem.

## Verificado sem problemas
Tamanhos de buffers (MQTT, CoAP, BLE, oplog, topic_for), blockwise desligado, HMAC em tempo
constante e antes do parse, replay recusado também depois de reinício, assinatura do dashboard
igual à do firmware em 3000 casos (incluindo unicode), um só cJSON_Delete por caminho, ordem dos
mutexes, segredos apagados dos buffers do pedido, BLE só com ENC+AUTHEN e LE SC, sem format
strings vindas de fora. ASan/UBSan sem erros de memória.

Material dos testes: scratchpad/fuzz/ (fora do repo).
