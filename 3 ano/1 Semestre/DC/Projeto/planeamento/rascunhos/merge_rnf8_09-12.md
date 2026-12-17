# Merge do rnf8-janelas: pontos 2 a 6 (rascunho para aprovar)

Base: branch `rnf8-janelas` em f3222b5. Tag local `rnf8-medido` -> f3222b5 (já criada, sem push).
Aplica-se só depois do "aprovo". Três commits, por assunto:
- C1: tuning removido, janela só em mqtt/ws, simplificação do window_step e IP esquecido quando a rede muda (pontos 2, 3 e 6)
- C2: MQTT com sessão persistente + dashboard/cfgset com QoS 1 (ponto 4)
- C3: período do sensor marcado pelo esp_timer (ponto 5)

---

## Diagnóstico do ponto 5 (período de ~65 s)

- Não é um atraso acumulado: o `sensor.c` já usa `xTaskDelayUntil` (linha 251).
- O que falha é a contagem de ticks do FreeRTOS com o light sleep automático. Cada vez que o nó dorme,
  o IDF acerta os ticks pelo tempo que dormiu e perde a fração de tick (10 ms a 100 Hz). Com várias
  idas ao sono por segundo, os ticks ficam ~5 a 8 % atrás do tempo real.
- Prova nos dados: o `timestamp_ms` (vem do `esp_timer`, que é exato) e o `utc` (SNTP) dizem a mesma
  coisa: entre leituras passam 63 a 65 s (seq 90601 -> 90602: 63 402 ms; 90600 -> 90601: 65 496 ms),
  com 60 s pedidos. No master (sem janela) eram 62,4 s.
- Sem a poupança (sem light sleep) o problema não existe; é bug do RF1 em qualquer firmware com
  ECONODE_POWER_SAVE, incluindo o master.
- Correção (C3): a espera do sensor passa a ser marcada por um `esp_timer` de uma só vez, que acorda
  a tarefa. O esp_timer conta em µs pelo relógio que continua a contar durante o sono.

**Impacto declarado:** o período passa de ~65 s reais para 60 s: mais 8 % de leituras por hora.
Estimativa com os números da noite (base 11,53 mA + 0,70 J por leitura a 5,0 V):
65 s -> 11,53 + 2,15 = 13,68 mA (bate com a D4); 60 s -> 11,53 + 2,33 = **~13,86 mA**. Não medido.
Continua abaixo da meta (16,48).

---

## Ponto 2: tabela de parâmetros (prova de que nenhum valor medido muda)

| Parâmetro | f3222b5 + knobs (valor no arranque, que é o medido) | Código final |
|---|---|---|
| Janela do Wi-Fi | `TUNE_WIN` = 1 (de `CONFIG_ECONODE_WIFI_WINDOW=y`) | `CONFIG_ECONODE_WIFI_WINDOW=y` e URI `mqtt://`/`ws://` (ponto 3) |
| Escuta depois do último envio | `TUNE_LISTEN_MS` = 2000 (Kconfig) | `WIN_LISTEN_MS` 2000 (define no telemetry.c; a opção do Kconfig sai) |
| Polling com a janela aberta | `WIN_POLL_MS` 200 | igual |
| Prazo para ligar | `WIN_CONNECT_DEADLINE_MS` 20000 | igual |
| Espera pelo SNTP na 1.ª janela | `WIN_SNTP_WAIT_MS` 15000 | igual |
| IP reutilizado | `TUNE_FASTIP` = 1 | sempre (com a janela compilada) |
| DHCP a cada N ligações | `WIFI_FASTIP_DHCP_EVERY` 60 | igual |
| listen_interval | `TUNE_LI` = 10 | `WIFI_LISTEN_INTERVAL` 10 |
| Modo de poupança do rádio | `TUNE_PS` = 2 -> `WIFI_PS_MAX_MODEM` no init e em cada ligação | `WIFI_PS_MAX_MODEM` no init e em cada ligação |
| Potência TX | `TUNE_TXP` = 0 -> não chama `esp_wifi_set_max_tx_power` | não chama (código sai) |
| Canal da última ligação | `TUNE_FASTCH` = 0 -> não usa | não usa (código sai) |
| Repetição de ligação falhada | 500 ms com `TUNE_WIN`=1 | 500 ms com a janela em uso (`wifi_manager_set_fast_retry`) |
| Espera pela desassociação | `WIFI_OFF_DISCONNECT_WAIT_MS` 300 | igual |
| Anúncio BLE | `TUNE_ADV_MS` = 1000 | `BLE_GAP_ADV_ITVL_MS(1000)`: o `ble_service.c` volta a ser igual ao do master |
| Tarefa do LED | 50 ms / 250 ms com a cor parada | igual (o led.c não usava o tuning) |
| Tarefa do brilho/BOOT | 100 ms / 500 ms às escuras | igual (o display.c não usava o tuning) |
| BOOT como fonte de wake | interrupção de nível + `gpio_wakeup_enable` | igual |

O que muda fora desta tabela, no cenário medido (mqtt, 60 s, broker a funcionar):
- C2: o CONNECT leva um client_id fixo e `clean session = 0`, e a subscrição é QoS 1 (um SUBACK igual).
  Sem pedidos guardados, o broker não manda nada a mais. Efeito em energia: desprezável, não medido.
- C3: o período real passa a 60 s (ver acima).
- A deteção do esquema do URI (ponto 3) lê a config a cada volta da tarefa (uma cópia de 129 bytes).

`remote_config.c` e `ble_service.c` ficam iguais aos do master (890b7aa).

---

## C1 — `components/tuning/` SAI (pasta inteira) e `sdkconfig.knobs` SAI

## C1 — `components/config/Kconfig`

SUBSTITUI o bloco das três opções novas por:

```
    config ECONODE_WIFI_WINDOW
        bool "Wi-Fi ligado so numa janela por leitura (RNF8, fase 2)"
        depends on ECONODE_POWER_SAVE
        default n
        help
            Com telemetria em mqtt:// ou ws:// o radio Wi-Fi so liga para entregar as
            leituras pendentes e ouvir pedidos de configuracao durante 2 s; depois desliga
            ate a leitura seguinte. Um config/set enviado com o radio desligado fica no
            broker (sessao persistente, QoS 1) e chega na janela seguinte.
            Em coap:// e coaps:// o Wi-Fi fica sempre ligado, para manter o Observe e o
            POST /config. O BLE continua sempre a anunciar.
```

SAI: `ECONODE_WIFI_WINDOW_LISTEN_MS` e `ECONODE_TEST_KNOBS`.

## C1 — CMakeLists

- `components/ble_service/CMakeLists.txt`: `REQUIRES bt nvs_flash system_status` (sai `tuning`, igual ao master).
- `components/wifi_manager/CMakeLists.txt`: sai `tuning`.
- `components/telemetry/CMakeLists.txt`: sai `tuning`.

## C1 — `components/ble_service/ble_service.c`

Volta ao do 890b7aa (`git checkout 890b7aa -- components/ble_service`): sai o `#include "tuning.h"`,
o `on_tuning_changed` e o registo do callback; o intervalo volta a `BLE_GAP_ADV_ITVL_MS(1000)`.

## C1 — `components/telemetry/remote_config.c`

Volta ao do 890b7aa: sai o `#include "tuning.h"` e o bloco `#if CONFIG_ECONODE_TEST_KNOBS` do campo `"x"`.

## C1 — `components/wifi_manager/include/wifi_manager.h`

SUBSTITUI o bloco `#if CONFIG_ECONODE_POWER_SAVE ... #endif` por:

```c
#if CONFIG_ECONODE_WIFI_WINDOW
/* Desliga o rádio Wi-Fi de propósito (RNF8): sem tentativas de religar até ao radio_on */
esp_err_t wifi_manager_radio_off(void);

/* Volta a ligar o rádio; a associação segue o caminho normal do arranque */
esp_err_t wifi_manager_radio_on(void);

/* Com a janela em uso uma ligação falhada repete-se ao fim de 0,5 s em vez de 5 s */
void wifi_manager_set_fast_retry(bool on);
#endif
```

## C1 — `components/wifi_manager/wifi_manager.c`

SAI: `#include "tuning.h"`.

SUBSTITUI os defines da janela (depois de `WIFI_RECONFIG_DEBOUNCE_MS`):

```c
#if CONFIG_ECONODE_POWER_SAVE
/* Em modem sleep máximo o rádio só acorda de 10 em 10 beacons (~1 s) */
#define WIFI_LISTEN_INTERVAL        10
#endif
#if CONFIG_ECONODE_WIFI_WINDOW
/* Com a janela do Wi-Fi (RNF8) uma ligação falhada repete-se logo */
#define WIFI_WINDOW_RETRY_MS        500
/* De quantas em quantas ligações com o IP reutilizado se volta a pedir o endereço por DHCP */
#define WIFI_FASTIP_DHCP_EVERY      60
/* Tempo máximo à espera de a desassociação sair antes de parar o rádio */
#define WIFI_OFF_DISCONNECT_WAIT_MS 300
#endif
```

SUBSTITUI as variáveis da janela (sai `s_last_channel`):

```c
#if CONFIG_ECONODE_WIFI_WINDOW
// radio desligado de proposito entre janelas: uma queda de ligacao nao e para religar
static bool s_radio_off = false;
// a telemetria esta a usar a janela: as ligacoes falhadas repetem-se mais depressa
static bool s_fast_retry = true;
// endereco e DNS da ultima ligacao, para a seguinte nao esperar pelo DHCP
static esp_netif_t *s_netif = NULL;
static esp_netif_ip_info_t s_last_ip;
static esp_netif_dns_info_t s_last_dns;
static bool s_have_last_ip = false;
// ligacoes seguidas feitas com o IP reutilizado
static uint32_t s_fastip_uses = 0;
// dado pelo WIFI_EVENT_STA_DISCONNECTED quando o desligar foi pedido pelo radio_off
static SemaphoreHandle_t s_off_sem = NULL;
#endif
```

`s_fast_retry` começa a `true` como no binário medido (lá vinha do `TUNE_WIN`=1 desde o arranque);
em CoAP a telemetria põe-no a `false` na primeira volta da tarefa.

Em `wifi_apply_config_and_connect()`, SUBSTITUI o bloco do listen_interval:

```c
#if CONFIG_ECONODE_POWER_SAVE
    wifi_cfg.sta.listen_interval = WIFI_LISTEN_INTERVAL;
#endif
```

e SUBSTITUI o bloco antes do `esp_wifi_connect()` (sai a potência TX):

```c
#if CONFIG_ECONODE_WIFI_WINDOW
    // depois de um esp_wifi_stop o modo de poupanca volta a ser pedido em cada ligacao
    (void)esp_wifi_set_ps(WIFI_PS_MAX_MODEM);
    if (s_netif != NULL) {
        // de vez em quando pede-se o endereco outra vez, para o router nao dar a concessao por perdida
        if (s_have_last_ip && (s_fastip_uses < WIFI_FASTIP_DHCP_EVERY)) {
            s_fastip_uses++;
            // com o IP posto a mao o IP_EVENT_STA_GOT_IP sai logo a seguir a associacao
            (void)esp_netif_dhcpc_stop(s_netif);
            (void)esp_netif_set_ip_info(s_netif, &s_last_ip);
            (void)esp_netif_set_dns_info(s_netif, ESP_NETIF_DNS_MAIN, &s_last_dns);
        } else {
            s_fastip_uses = 0;
            (void)esp_netif_dhcpc_start(s_netif);
        }
    }
#endif
```

No `WIFI_EVENT_STA_DISCONNECTED`: os dois `#if CONFIG_ECONODE_POWER_SAVE` passam a
`#if CONFIG_ECONODE_WIFI_WINDOW` e a condição do atraso fica:

```c
            if (!reconfig && s_fast_retry) {
                delay_ms = WIFI_WINDOW_RETRY_MS;
            }
```

No `IP_EVENT_STA_GOT_IP`, SUBSTITUI o bloco (sai o canal):

```c
#if CONFIG_ECONODE_WIFI_WINDOW
        s_last_ip = event->ip_info;
        if (s_netif != NULL && esp_netif_get_dns_info(s_netif, ESP_NETIF_DNS_MAIN, &s_last_dns) == ESP_OK) {
            s_have_last_ip = true;
        }
#endif
```

SUBSTITUI `on_config_changed()` (**correção de um bug do branch**: depois de mudar de rede o nó
reutilizava o IP da rede antiga e ficava sem ligação até ao DHCP da 60.ª ligação; afetava o RF7′,
a reversão e o hotspot):

```c
static void on_config_changed(config_param_t param)
{
    if (param == CONFIG_PARAM_SSID || param == CONFIG_PARAM_PASSWORD) {
#if CONFIG_ECONODE_WIFI_WINDOW
        // rede nova: o IP da anterior nao serve, a ligacao seguinte pede um por DHCP
        s_have_last_ip = false;
#endif
        (void)wifi_manager_reconnect();
    }
}
```

No `wifi_manager_init()`, o `#if CONFIG_ECONODE_POWER_SAVE` do `s_netif = ...` passa a
`#if CONFIG_ECONODE_WIFI_WINDOW`.

`wifi_manager_radio_off()` e `wifi_manager_radio_on()`: iguais, só o `#if` passa a
`CONFIG_ECONODE_WIFI_WINDOW`. NOVO depois de `wifi_manager_radio_on()`:

```c
void wifi_manager_set_fast_retry(bool on)
{
    portENTER_CRITICAL(&s_lock);
    s_fast_retry = on;
    portEXIT_CRITICAL(&s_lock);
}
```

Fica igual: tudo o resto (reconnect, timer, retry de 5 s fora da janela, o init com
`esp_wifi_set_ps(WIFI_PS_MAX_MODEM)`).

## C1 — `components/telemetry/telemetry.c`

SAI: `#include "tuning.h"`.

SUBSTITUI os defines da janela (`#if CONFIG_ECONODE_POWER_SAVE` passa a `#if CONFIG_ECONODE_WIFI_WINDOW`):

```c
#if CONFIG_ECONODE_WIFI_WINDOW
// janela do Wi-Fi (RNF8): com a janela aberta a tarefa acorda de 200 em 200 ms para ver os prazos
#define WIN_POLL_MS                 200
// depois do ultimo envio o no ainda ouve pedidos durante este tempo antes de desligar o radio
#define WIN_LISTEN_MS               2000
// sem rede ou sem servidor ao fim deste tempo a janela fecha; tenta-se na leitura seguinte
#define WIN_CONNECT_DEADLINE_MS     20000
// a primeira janela espera este tempo pela hora do SNTP
#define WIN_SNTP_WAIT_MS            15000
// antes desta data o relogio ainda nao foi acertado
#define WIN_TIME_VALID              1700000000
#endif
```

SUBSTITUI o bloco das variáveis da janela (`#if` passa a `CONFIG_ECONODE_WIFI_WINDOW`), com uma nova:

```c
#if CONFIG_ECONODE_WIFI_WINDOW
/* Janela do Wi-Fi (RNF8): so a telemetry_task lhes mexe, menos no s_win_wake */
// o URI e mqtt:// ou ws://: o radio so liga por janelas. Em CoAP fica sempre ligado
static bool s_win_enabled = true;
static bool s_win_open = true;              // o radio esta ligado (no arranque liga-o o wifi_manager)
static TickType_t s_win_open_tick = 0;      // quando a janela abriu
static bool s_win_idle = false;             // ja nao ha nada para enviar: corre o tempo de escuta
static TickType_t s_win_idle_tick = 0;
// ha uma leitura nova ou o cartao voltou: motivo para abrir a janela
static volatile bool s_win_wake = false;
// a primeira janela ainda nao fechou: e a unica que espera pela hora do SNTP
static bool s_win_first = true;
#endif
```

Em `on_sample()` e `on_sd_event()`: o `#if CONFIG_ECONODE_POWER_SAVE` à volta de `s_win_wake = true;`
passa a `#if CONFIG_ECONODE_WIFI_WINDOW`.

SUBSTITUI a secção da janela inteira (`window_close`, `window_open`, `window_step`) por:

```c
#if CONFIG_ECONODE_WIFI_WINDOW
/* =========================================================================
 * JANELA DO WI-FI (RNF8, fase 2)
 * ========================================================================= */

// para o transporte e desliga o radio; as leituras ficam no cartao ate a janela seguinte
static void window_close(const char *why)
{
    bool was_connected = s_transport_connected;

    mqtt_stop_client();
    coap_session_stop();
    s_transport = TRANSPORT_NONE;
    // desligado de proposito: o ecra e o LED ficam com o ultimo estado da telemetria
    system_status_set_telemetry(was_connected);
    (void)wifi_manager_radio_off();
    s_win_open = false;
    s_win_idle = false;
    s_win_first = false;
    ESP_LOGI(TAG, "Janela Wi-Fi fechada (%s), %lu ms aberta", why,
             (unsigned long)pdTICKS_TO_MS(xTaskGetTickCount() - s_win_open_tick));
}

static void window_open(void)
{
    s_win_open = true;
    s_win_idle = false;
    s_win_wake = false;
    s_win_open_tick = xTaskGetTickCount();
    (void)wifi_manager_radio_on();
}

// so em mqtt:// e ws://; em CoAP o no e servidor (Observe, POST /config) e precisa do radio ligado
static bool window_wanted(void)
{
    char uri[CONFIG_URI_MAX] = {0};

    if (config_get_uri(uri, sizeof(uri)) != ESP_OK) {
        return false;
    }
    return (strncmp(uri, "mqtt://", 7) == 0) || (strncmp(uri, "ws://", 5) == 0);
}

// coisas que precisam da rede ligada mesmo sem leituras para enviar (RF7')
static bool window_busy(void)
{
    return config_window_active() || s_uri_reload_pending || s_link_confirm_pending || s_cfg_rx_ready;
}

// a primeira janela espera pela hora, para o utc das leituras seguintes existir
static bool window_waiting_for_time(TickType_t now)
{
    return s_win_first && (time(NULL) < WIN_TIME_VALID) &&
           ((now - s_win_open_tick) < pdMS_TO_TICKS(WIN_SNTP_WAIT_MS));
}

/*
    com a janela aberta: fecha quando ja nao ha nada para enviar e passou o tempo de
    escuta, ou quando nao conseguiu ligar dentro do prazo
*/
static bool window_should_close(TickType_t now)
{
    if (window_busy() || (s_transport_connected && (pending_total() > 0))) {
        s_win_idle = false;
        return false;
    }
    if (!s_transport_connected) {
        return (now - s_win_open_tick) >= pdMS_TO_TICKS(WIN_CONNECT_DEADLINE_MS);
    }
    if (!s_win_idle) {
        s_win_idle = true;
        s_win_idle_tick = now;
        return false;
    }
    if ((now - s_win_idle_tick) < pdMS_TO_TICKS(WIN_LISTEN_MS)) {
        return false;
    }
    return !window_waiting_for_time(now);
}

/*
    abre, mantem ou fecha a janela. Devolve false quando o radio esta (ou fica)
    desligado: a tarefa nao tem nada para fazer ate a proxima leitura.
    *transport_started passa a false sempre que o transporte tem de ser recriado.
*/
static bool window_step(bool *transport_started)
{
    TickType_t now = xTaskGetTickCount();
    bool wanted = window_wanted();

    if (wanted != s_win_enabled) {
        s_win_enabled = wanted;
        wifi_manager_set_fast_retry(wanted);
    }

    if (!s_win_open) {
        if (wanted && !s_win_wake && !window_busy()) {
            return false;
        }
        window_open();
        *transport_started = false;
        return true;
    }

    if (!wanted || !window_should_close(now)) {
        return true;
    }
    window_close(s_transport_connected ? "fim da escuta" : "sem rede ou sem servidor");
    *transport_started = false;
    return false;
}
#endif
```

Equivalência com o `window_step` do f3222b5, ramo a ramo:
- `!TUNE_WIN` (abre se estiver fechada, devolve true) = `!wanted`: abre se fechada, e aberta nunca fecha.
- fechada, sem leitura nova e sem `busy` -> false: igual.
- `busy || (have && ligado)` -> `s_win_idle = false`, true: igual (início de `window_should_close`).
- ligado: marca o início da escuta, espera 2 s, espera pelo SNTP na 1.ª janela, fecha "fim da escuta": igual.
- não ligado: espera até aos 20 s e fecha "sem rede ou sem servidor": igual.

No `telemetry_task()`, SUBSTITUI o bloco do `wait_ticks`:

```c
#if CONFIG_ECONODE_WIFI_WINDOW
        if (s_win_enabled) {
            if (!s_win_open) {
                // radio desligado: dorme ate a proxima leitura ou alteracao de configuracao
                wait_ticks = portMAX_DELAY;
            } else if (wait_ticks > pdMS_TO_TICKS(WIN_POLL_MS)) {
                wait_ticks = pdMS_TO_TICKS(WIN_POLL_MS);
            }
        }
#endif
```

e o `#if CONFIG_ECONODE_POWER_SAVE` à volta da chamada ao `window_step` passa a `#if CONFIG_ECONODE_WIFI_WINDOW`.

Fica igual: o resto da tarefa, o `on_sample`, o `on_sd_event`, os transportes.

---

## C2 — `components/telemetry/telemetry.c` (sessão MQTT persistente, ponto 4)

Campos confirmados no `managed_components/espressif__mqtt/include/mqtt_client.h` do repo:
`.credentials.client_id` (por omissão `ESP32_<3 bytes do MAC>`) e `.session.disable_clean_session`
(por omissão a sessão é limpa).

NOVO nos defines, depois de `SNTP_SERVER`:

```c
// client_id fixo: com a sessao persistente o broker guarda o config/set ate o no voltar
#define MQTT_CLIENT_ID_FMT          "econode-%u"
```

SUBSTITUI `mqtt_start_client()`:

```c
static bool mqtt_start_client(const char *uri)
{
    char client_id[24];

    mqtt_stop_client();
    snprintf(client_id, sizeof(client_id), MQTT_CLIENT_ID_FMT, (unsigned)config_get_node_id());

    esp_mqtt_client_config_t mqtt_cfg = {
        .broker.address.uri = uri,
        .credentials.client_id = client_id,
        .network.reconnect_timeout_ms = 5000,
        /*
            sessao persistente: com a janela do Wi-Fi o no passa a maior parte do tempo
            desligado e o broker guarda os config/set (QoS 1) ate a janela seguinte
        */
        .session.disable_clean_session = true,
        // por omissao e 1 s: um PUBACK atrasado dava uma copia por segundo
        .session.message_retransmit_timeout = MQTT_RETRANSMIT_MS,
    };

    s_mqtt_client = esp_mqtt_client_init(&mqtt_cfg);
    if (s_mqtt_client == NULL) {
        ESP_LOGE(TAG, "Falha ao inicializar cliente MQTT");
        return false;
    }

    esp_mqtt_client_register_event(s_mqtt_client, ESP_EVENT_ANY_ID, mqtt_event_handler, NULL);
    esp_mqtt_client_start(s_mqtt_client);
    ESP_LOGI(TAG, "Cliente MQTT/WS iniciado: %s", uri);
    return true;
}
```

(o `esp_mqtt_client_init` copia o client_id, por isso o buffer local chega.)

No `MQTT_EVENT_CONNECTED`, SUBSTITUI a subscrição:

```c
        // QoS 1: o broker guarda os pedidos enquanto o no esta desligado. Repete-se em cada
        // ligacao porque um broker reiniciado perde a sessao
        if (topic_for("config/set", topic, sizeof(topic))) {
            esp_mqtt_client_subscribe_single(event->client, topic, 1);
        }
```

Fica igual: o tratamento do `MQTT_EVENT_DATA` (um pedido de cada vez), o `config/status` a QoS 0.

Interações verificadas no código:
- **Anti-replay:** o QoS 1 pode entregar o mesmo pedido duas vezes (PUBACK perdido ao fechar a janela).
  A segunda cópia tem o mesmo counter e o `remote_config.c` responde `err_replay` sem aplicar nada.
  Um pedido guardado no broker que entretanto ficou velho (outro com counter maior chegou por BLE ou
  CoAP) também é recusado com `err_replay`. O dashboard passa a ignorar um `err_replay` depois do `ok`.
- **RF7′:** um config/set de rede aplica-se, o `config_window_active()` mantém a janela aberta (o
  `window_busy`) até à confirmação ou à reversão dos 60 s. A sessão continua na rede nova (mesmo
  client_id). Com o C1, a rede nova pede IP por DHCP.
- **Vários pedidos guardados:** o broker entrega-os seguidos ao ligar e o nó só guarda um por tratar
  (`s_cfg_rx_ready`): os seguintes perdem-se, e quem os enviou não recebe eco. Já era assim antes;
  com a janela fica mais provável. O dashboard envia um de cada vez e espera pelo eco.
- **Broker reiniciado:** o `mosquitto.conf` do dashboard não tem `persistence`, por isso um pedido
  guardado perde-se se o broker reiniciar. Não muda nada no cenário da demonstração.

## C2 — dashboard e scripts (não é matéria da UC)

- `dashboard/mqtt-ws.js`, `publish()`: passa a QoS 1 (cabeçalho `0x32` mais um packet id de 16 bits que
  vai subindo); o PUBACK que o broker devolve é ignorado no `handle()` (como hoje os tipos desconhecidos).
- `dashboard/app.js`:
  - o aviso "O nó não respondeu em 10 s" passa a esperar um período mais 30 s quando o URI do nó é
    `mqtt://` ou `ws://`, com o texto "O nó só ouve pedidos quando envia uma leitura: a resposta pode
    demorar até um período." (o período vem do `sample_period_s` do último estado);
  - um `err_replay` com o counter de um pedido que já teve resposta é ignorado.
- `tools/cfgset.py` (repo) e `planeamento/tools/cfgset.py` e `night_set.py`: `mosquitto_pub ... -q 1`.

---

## C3 — `components/sensor/sensor.c` (ponto 5)

NOVO nas variáveis, depois de `error_active`:

```c
// acorda a sensor_task no fim de cada periodo; conta em tempo real mesmo com light sleep
static esp_timer_handle_t period_timer = NULL;
static TaskHandle_t sensor_task_handle = NULL;
```

NOVO antes de `sensor_task()`:

```c
// corre na tarefa do esp_timer: so acorda a sensor_task
static void period_timer_cb(void *arg) {
    (void)arg;
    if (sensor_task_handle != NULL) {
        xTaskNotifyGive(sensor_task_handle);
    }
}
```

Em `sensor_task()`:
- SAI: `TickType_t t_ref;`, `BaseType_t delay_check;` e `t_ref = xTaskGetTickCount();`
- NOVO nas variáveis locais: `int64_t next_us;` e `int64_t wait_us;`, e antes do `while`:
  `next_us = esp_timer_get_time();`
- SUBSTITUI as linhas do `xTaskDelayUntil` e do aviso por:

```c
        /*
            o periodo conta pelo esp_timer e nao pelos ticks: com o light sleep os ticks
            atrasam-se (~5 a 8 %) e 60 s passavam a ser 63 a 65 s reais
        */
        next_us += (int64_t)config_get_sample_period_s() * 1000000;
        wait_us = next_us - esp_timer_get_time();
        if (wait_us <= 0) {
            ESP_LOGW(TAG, "periodo excedido");
            next_us = esp_timer_get_time();
        } else if (esp_timer_start_once(period_timer, (uint64_t)wait_us) == ESP_OK) {
            (void)ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
        } else {
            vTaskDelay(pdMS_TO_TICKS(wait_us / 1000));
        }
```

Em `sensor_init()`, NOVO antes do `xTaskCreate`, e o `xTaskCreate` guarda o handle:

```c
    const esp_timer_create_args_t timer_args = {
        .callback = period_timer_cb,
        .arg = NULL,
        .dispatch_method = ESP_TIMER_TASK,
        .name = "sensor_period",
        .skip_unhandled_events = false,
    };

    err = esp_timer_create(&timer_args, &period_timer);
    if (err != ESP_OK) return err;

    // stack e prioridade do ADR 0002
    ok_task = xTaskCreate(sensor_task, "sensor", 3072, NULL, 9, &sensor_task_handle);
```

Diferença de comportamento além do período exato: com o período excedido, o `xTaskDelayUntil`
recuperava as leituras em atraso de seguida; agora recomeça a contar a partir desse momento (sem
rajada). Fica igual: a leitura, o seq, o sample_bus, a recuperação do sensor.

---

## Depois do "aprovo"

1. Aplicar C1, C2, C3 no branch, um commit cada (sem co-autor).
2. Build de raiz de cada hash (`git archive` para uma pasta nova), nas duas configurações
   (`sdkconfig.defaults` e `sdkconfig.defaults;sdkconfig.nowindow`).
3. Comentários finais no código e o plano dos testes à mão (b), agrupados por ações físicas.
