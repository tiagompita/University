# Depois do merge (09/12): problema 1, problema 5, ideia 6, main.c:125, telemetry.c:1192

Rascunho para aprovar. Aplica-se só depois do merge no master, um commit por assunto, build de raiz
de cada hash. Nenhum mexe no cenário medido (mqtt, 60 s, broker a funcionar, pot a meio às escuras),
salvo onde está dito.

---

## P1 — URI vazio por omissão e SSID fora do `config/status`

### `components/config/config.c`

SUBSTITUI o define (linha 48):

```c
// sem URI o no nao liga a nenhum servidor: so depois de o URI ser escrito (BLE, config.json)
#define DEFAULT_URI         ""
```

Fica igual: a validação dos setters (um URI escrito continua a ter de ter esquema e host), o
`config_is_default()` e a leitura do `config.json`.

### `components/telemetry/remote_config.c`, `build_status()`

SAI (o eco deixa de levar o nome da rede):

```c
            if (config_get_ssid(text, sizeof(text)) == ESP_OK) {
                cJSON_AddStringToObject(cfg, "wifi_ssid", text);
            }
```

e o comentário por cima da função passa a:

```c
// eco: nunca leva o SSID, a password nem a PSK (RNF6'); o SSID saiu depois de ir parar a um broker publico
```

### Fluxo do RF10 com URI vazio (confirmado no código, por testar em hardware)
1. Arranque sem cartão (ou `config.json` sem rede): provisionamento, como hoje. TFT com "PROV",
   transporte "--" a cinzento; LED com o padrão de provisionamento.
2. SSID e password por BLE: o nó liga à rede. Sem URI, o `telemetry_start_configured_transport`
   diz "URI de telemetria nao configurado" e a telemetria espera (com o recuo de 1 s até ao máximo).
   Nada é publicado. O `window_wanted()` devolve false com URI vazio: o rádio fica ligado
   (estado de provisionamento, fora do cenário medido).
3. URI por BLE: `s_uri_reload_pending` arranca o transporte logo; com mqtt/ws a janela volta.

### Dashboard
- `index.html`: SAI a linha `<dt>Rede Wi-Fi</dt><dd data-k="wifi_ssid">--</dd>` do estado atual.
- `README.md` (contrato do eco): o objeto `config` deixa de ter `wifi_ssid`.
- O `app.js` não depende do `wifi_ssid` do eco (só o mostra nessa linha); o formulário continua a
  enviar o SSID.

**Energia no cenário medido:** nenhuma (o eco fica uns 30 bytes mais curto).

**ADR 0008:** o contrato do eco muda; precisa de uma "Atualização" no fim (o ADR é do Tiago).

---

## P5 — `err_busy` a cada `config/set` que chega com outro por tratar

### `components/telemetry/remote_config.h`

NOVO, depois de `remote_config_request`:

```c
/*
	Resposta a um pedido que chegou com outro ainda por tratar: verifica o HMAC, le o counter e
	devolve um eco "err_busy" com esse counter, sem aplicar nada e sem gastar o counter (o pedido
	pode ser repetido). NULL se o pedido nao for autentico ou nao tiver counter. Quem chama
	liberta o texto com cJSON_free.
*/
char *remote_config_busy(const char *payload, size_t len);
```

### `components/telemetry/remote_config.c`

NOVO, depois de `remote_config_request()`:

```c
char *remote_config_busy(const char *payload, size_t len)
{
    char *reply = NULL;
    cJSON *outer = cJSON_ParseWithLength(payload, len);
    cJSON *cmd = cJSON_GetObjectItemCaseSensitive(outer, "cmd");
    cJSON *mac = cJSON_GetObjectItemCaseSensitive(outer, "hmac");
    cJSON *root = NULL;
    cJSON *cnt;

    if (cJSON_IsString(cmd) && cJSON_IsString(mac) && hmac_ok(cmd->valuestring, mac->valuestring)) {
        root = cJSON_Parse(cmd->valuestring);
        cnt = cJSON_GetObjectItemCaseSensitive(root, "counter");
        if (cJSON_IsNumber(cnt) && cnt->valuedouble >= 1.0) {
            reply = build_status((uint64_t)cnt->valuedouble, "err_busy", NULL, 0, false, false);
        }
        // o pedido pode trazer a password ou a PSK: apagadas antes de libertar
        wipe_string(cJSON_GetObjectItemCaseSensitive(root, "set"), "wifi_password");
        wipe_string(cJSON_GetObjectItemCaseSensitive(root, "set"), "dtls_psk");
        cJSON_Delete(root);
    }
    if (cJSON_IsString(cmd)) {
        memset(cmd->valuestring, 0, strlen(cmd->valuestring));
    }
    cJSON_Delete(outer);
    return reply;
}
```

### `components/telemetry/telemetry.c`, `MQTT_EVENT_DATA`

SUBSTITUI o bloco do `xSemaphoreTake(s_cfg_rx_mutex, ...)`:

```c
        if (xSemaphoreTake(s_cfg_rx_mutex, portMAX_DELAY) == pdTRUE) {
            busy = s_cfg_rx_ready;
            if (!busy) {
                memcpy(s_cfg_rx, event->data, event->data_len);
                s_cfg_rx[event->data_len] = '\0';
                s_cfg_rx_ready = true;
            }
            xSemaphoreGive(s_cfg_rx_mutex);
        }
        /*
            com um pedido por tratar o novo nao fica em fila: responde-se ja "err_busy" com o
            counter dele, para quem enviou saber que tem de repetir
        */
        if (busy) {
            char *reply = remote_config_busy(event->data, (size_t)event->data_len);

            if ((reply != NULL) && topic_for("config/status", topic, sizeof(topic))) {
                esp_mqtt_client_publish(event->client, topic, reply, 0, 0, 0);
            }
            cJSON_free(reply);
            break;
        }
```

e NOVO no início do handler, nas variáveis: `bool busy = false;`.

Fica igual: o tratamento do pedido aceite (`service_remote_config`); o `err_busy` que o
`remote_config_request` já dá durante a janela de 60 s do RF7′.

### Dashboard
`RESULTS.err_busy` passa a "O nó está ocupado com outro pedido ou a testar uma alteração de rede.
Tenta de novo depois."

**Energia no cenário medido:** nenhuma (só há trabalho quando chegam dois pedidos seguidos).

---

## Ideia 6 — mexer no potenciómetro acende a luz de fundo

### `components/display/display.c`

NOVO nos defines, depois de `BACKLIGHT_ON_MS`:

```c
// as escuras, uma volta do potenciometro maior do que isto acende a luz (o ruido parado e ~30)
#define POT_WAKE_DELTA          200
```

NOVO antes de `brightness_task()` (dentro do `#if CONFIG_ECONODE_POWER_SAVE`):

```c
// as escuras: o potenciometro saiu do sitio onde estava quando a luz apagou
static bool pot_moved(void) {
    int32_t raw = 0;
    int32_t delta;

    if (!pot_read(&raw)) {
        return false;
    }
    delta = raw - bright.ema;
    if (delta < 0) {
        delta = -delta;
    }
    return delta >= POT_WAKE_DELTA;
}
```

Em `brightness_task()`, SUBSTITUI o bloco do `backlight_wanted()`:

```c
        if (!backlight_wanted()) {
            if (atomic_load(&backlight_lit)) {
                backlight_off();
                atomic_store(&backlight_lit, false);
            }
            // le-se o potenciometro na mesma cadencia de 500 ms: mexer nele abre a janela dos 30 s
            if (!pot_moved()) {
                continue;
            }
            atomic_store(&backlight_wake_tick, (uint_fast32_t)xTaskGetTickCount());
        }
        atomic_store(&backlight_lit, true);
```

Fica igual: o período de 500 ms às escuras, o BOOT, a passkey, o EMA com a luz acesa.

**Energia no cenário medido:** uma leitura do ADC a cada 500 ms às escuras (antes não havia
nenhuma). Não medido; deve ser desprezável (uma conversão oneshot), mas declara-se no README
como não medido. Risco: ruído do ADC acender a luz sozinho; o limiar de 200 (~7 % do curso) fica
bem acima do ruído medido (~30, até ~70 no mínimo). TODO: confirmar em hardware 10 min às escuras
sem acender.

---

## main.c:125-126 — sair do provisionamento só com a rede a funcionar

**O bug como descrito não acontece:** com a rede confirmada o SSID fica pendente, mas no
provisionamento a rede nunca está confirmada (`net_confirmed` só passa a true quando a telemetria
liga ao servidor, e isso precisa de SSID). Há outro problema na mesma linha: **escrever só o SSID
tira logo o nó do provisionamento**, antes da password e antes de haver rede. Se o cliente BLE
desligar a seguir (ou a password estiver errada), o nó fica sem rede mas sem "PROV" no TFT e com o
LED verde.

Correção: o provisionamento acaba quando o nó obtém IP, e não quando chega um SSID.

### `main/main.c`

SUBSTITUI o `case BLE_CFG_PARAM_WIFI_SSID` do `ble_write()`:

```c
        case BLE_CFG_PARAM_WIFI_SSID:       return config_set_ssid(val);
```

NOVO antes de `app_main()`:

```c
// RF10: o provisionamento acaba quando o no obtem IP, nao quando chega o SSID
static void on_got_ip(void *arg, esp_event_base_t base, int32_t id, void *data) {
    (void)arg;
    (void)base;
    (void)id;
    (void)data;
    ble_service_set_provisioning_mode(false);
}
```

NOVO no `app_main()`, logo depois do `wifi_manager_init()` correr bem:

```c
    err = esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_got_ip, NULL);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "registo do GOT_IP falhou: %s", esp_err_to_name(err));
    }
```

Fica igual: o `ble_disconnected()` e o SSID pendente do `config.c`.
`ble_service_set_provisioning_mode(false)` com o nó já fora do provisionamento só volta a pôr
`false` (e chama o `update_system_status`): inofensivo em cada GOT_IP. **PARA O DINIS:** o RF10 e o
`main.c` da rede são dele; a alteração é de 2 linhas no `ble_write` e um handler novo.

**Energia no cenário medido:** nenhuma (um handler por ligação, só atualiza o estado).

---

## telemetry.c:1192 (hoje :1241) — em CoAP o ecrã diz "ligado" antes de qualquer resposta

Confirmado: no `coap_start_client()` a sessão é criada e `system_status_set_telemetry(true)` é
chamado logo, sem nenhum pacote trocado. Com o servidor desligado, o TFT mostra CoAP a verde até ao
primeiro envio falhar.

### `components/telemetry/telemetry.c`, fim do `coap_start_client()`

SUBSTITUI:

```c
    s_transport_connected = true;
    system_status_set_telemetry(true);
```

por:

```c
    // pode enviar, mas so a primeira resposta 2.xx (coap_response_handler) mostra "ligado" no ecra
    s_transport_connected = true;
```

Fica igual: o `coap_response_handler` já faz `system_status_set_telemetry(true)` na primeira
resposta 2.xx; o `coap_nack_handler` e o evento de sessão perdida põem-no a false.

**Energia no cenário medido:** nenhuma (MQTT não passa por aqui).

---

## Testes depois de aplicar (com o Tiago)
- RF10 do zero com URI vazio: PROV até ter IP; transporte "--" sem URI; nada publicado; URI por BLE
  e entrega.
- SSID por BLE e desligar sem password: continua em PROV.
- Dois `config/set` em rajada: o segundo recebe `err_busy` com o counter dele.
- Potenciómetro às escuras: acende; 10 min parado às escuras sem acender.
- CoAP com o servidor desligado: TFT a cinzento até à 1.ª resposta.
- Ensaio de ~1 h no USB (mqtt 60 s): boot_id estável, seq contínuo.
