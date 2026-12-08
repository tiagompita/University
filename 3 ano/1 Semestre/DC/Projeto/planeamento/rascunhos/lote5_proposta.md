# Lote 5: código proposto (por aprovar)

Nada disto está aplicado. Cada bloco diz onde entra. O que não aparece fica igual.

---

## Uma alteração de estrutura que a parte A obriga

Hoje, cada vez que o cliente CoAP é recriado (mudança de URI, reversão, sessão em baixo), o **contexto todo** é destruído, e com ele o servidor do nó e os observadores. Assim o "reverted" nunca chegava a quem observa o `/config`: o observador desaparecia na mudança de URI e outra vez na reversão.

Proposta: o contexto, o endpoint e os recursos (`/telemetry` e `/config`) criam-se **uma vez** e ficam enquanto o transporte for CoAP. Recriar o cliente passa a mexer só na **sessão**. O servidor só acaba quando o URI deixa de ser `coap://` ou `coaps://`.

Efeito no lote 4: a decisão 5 ("sessão recriada, os observadores registam-se outra vez") deixa de ser verdade. Os observadores passam a manter-se.

---

## PARTE A — `remote_config.h`

### NOVO, antes dos protótipos

```c
// resultado de um pedido; e por ele que o CoAP escolhe o codigo da resposta
typedef enum {
    REMOTE_CFG_OK = 0,
    REMOTE_CFG_PENDING,
    REMOTE_CFG_ERR_VALIDATION,
    REMOTE_CFG_ERR_BUSY,
    REMOTE_CFG_ERR_AUTH,
    REMOTE_CFG_ERR_REPLAY,
} remote_config_result_t;
```

### SUBSTITUI o protótipo de `remote_config_request` e NOVO `remote_config_state`

```c
// resposta a um pedido (payload terminado em '\0'); result pode ser NULL
char *remote_config_request(const char *payload, remote_config_result_t *result);

// estado atual, para quem pergunta sem ter feito um pedido (GET do recurso CoAP)
char *remote_config_state(void);
```

## PARTE A — `remote_config.c`

### `apply_cmd`: ganha um parâmetro e preenche-o em cada saída

Assinatura nova:

```c
static char *apply_cmd(const char *cmd, remote_config_result_t *res)
```

Nas duas saídas antecipadas:

```c
    if (counter == 0 || !cJSON_IsObject(set)) {
        cJSON_Delete(root);
        *res = REMOTE_CFG_ERR_VALIDATION;
        return build_status(counter, "err_validation", NULL, 0, true, false);
    }
    ...
    if (counter <= s_last_counter) {
        cJSON_Delete(root);
        *res = REMOTE_CFG_ERR_REPLAY;
        return build_status(counter, "err_replay", NULL, 0, false, false);
    }
```

SUBSTITUI o `switch (err)` do fim:

```c
    switch (err) {
    case ESP_OK:
        if (config_window_active()) {
            s_pending_counter = counter;
            *res = REMOTE_CFG_PENDING;
            reply = build_status(counter, "pending", NULL, 0, true, false);
        } else {
            *res = REMOTE_CFG_OK;
            reply = build_status(counter, "ok", NULL, 0, true, false);
        }
        break;
    case CONFIG_ERR_NOT_SAVED:
        // ficou aplicado mas nao gravado: "ok" com "saved": false
        *res = REMOTE_CFG_OK;
        reply = build_status(counter, "ok", NULL, 0, true, true);
        break;
    case ESP_ERR_INVALID_STATE:
        *res = REMOTE_CFG_ERR_BUSY;
        reply = build_status(counter, "err_busy", NULL, 0, true, false);
        break;
    default:
        *res = REMOTE_CFG_ERR_VALIDATION;
        reply = build_status(counter, "err_validation", NULL, 0, true, false);
        break;
    }
    return reply;
```

### SUBSTITUI `remote_config_request`

```c
char *remote_config_request(const char *payload, remote_config_result_t *result)
{
    char *reply;
    remote_config_result_t res = REMOTE_CFG_ERR_VALIDATION;
    cJSON *outer = cJSON_Parse(payload);
    cJSON *cmd = cJSON_GetObjectItemCaseSensitive(outer, "cmd");
    cJSON *mac = cJSON_GetObjectItemCaseSensitive(outer, "hmac");

    if (!cJSON_IsString(cmd) || !cJSON_IsString(mac)) {
        reply = build_status(0, "err_validation", NULL, 0, false, false);
    } else if (!hmac_ok(cmd->valuestring, mac->valuestring)) {
        // sem counter nem config: o cmd so se le depois de autenticado, e nao se responde
        // com dados a quem nao tem a chave
        res = REMOTE_CFG_ERR_AUTH;
        reply = build_status(0, "err_auth", NULL, 0, false, false);
    } else {
        reply = apply_cmd(cmd->valuestring, &res);
    }
    cJSON_Delete(outer);
    if (result != NULL) {
        *result = res;
    }
    return reply;
}
```

### NOVO, depois de `remote_config_changed`

```c
char *remote_config_state(void)
{
    // com a janela de um pedido aberta, o estado e o "pending" desse pedido
    if (s_pending_counter != 0 && config_window_active()) {
        return build_status(s_pending_counter, "pending", NULL, 0, true, false);
    }
    return build_status(0, "ok", NULL, 0, true, false);
}
```

---

## PARTE A — `telemetry.c`

### DEFINES — NOVO

```c
// em modo CoAP a tarefa acorda pelo menos de 1 em 1 s para atender o socket do servidor do no
#define COAP_IDLE_POLL_MS           1000
```

### VARIAVEIS — NOVO, junto das do CoAP

```c
static coap_resource_t *s_coap_cfg_resource = NULL;
// ultimo eco de estado (ok, pending, reverted): e o que o GET e as notificacoes do /config levam
static char *s_cfg_state = NULL;
static volatile bool s_cfg_notify_pending = false;
```

### NOVO, antes de `coap_hnd_get_telemetry`

```c
// guarda uma copia do eco de estado e marca a notificacao; so a telemetry_task lhe mexe
static void cfg_state_set(const char *json)
{
    char *copy = strdup(json);

    if (copy == NULL) {
        return;
    }
    free(s_cfg_state);
    s_cfg_state = copy;
    s_cfg_notify_pending = true;
}
```

### NOVO, depois de `coap_hnd_get_telemetry`

```c
// codigo CoAP de cada resultado de um pedido de configuracao (ADR 0008)
static coap_pdu_code_t coap_code_for(remote_config_result_t res)
{
    switch (res) {
        case REMOTE_CFG_OK:
        case REMOTE_CFG_PENDING:
            return COAP_RESPONSE_CODE_CHANGED;              // 2.04
        case REMOTE_CFG_ERR_VALIDATION:
            return COAP_RESPONSE_CODE_BAD_REQUEST;          // 4.00
        case REMOTE_CFG_ERR_AUTH:
            return COAP_RESPONSE_CODE_UNAUTHORIZED;         // 4.01
        case REMOTE_CFG_ERR_REPLAY:
            return COAP_RESPONSE_CODE_FORBIDDEN;            // 4.03
        case REMOTE_CFG_ERR_BUSY:
            return COAP_RESPONSE_CODE_SERVICE_UNAVAILABLE;  // 5.03
    }
    return COAP_RESPONSE_CODE_INTERNAL_ERROR;
}

static void coap_add_json(coap_pdu_t *response, const char *json)
{
    uint8_t fmt[2];
    size_t fmt_len = coap_encode_var_safe(fmt, sizeof(fmt), COAP_MEDIATYPE_APPLICATION_JSON);

    coap_add_option(response, COAP_OPTION_CONTENT_FORMAT, fmt_len, fmt);
    coap_add_data(response, strlen(json), (const uint8_t *)json);
}

// GET /config: o ultimo eco de estado; e tambem o que cada notificacao do Observe leva
static void coap_hnd_get_config(coap_resource_t *resource,
                                coap_session_t *session,
                                const coap_pdu_t *request,
                                const coap_string_t *query,
                                coap_pdu_t *response)
{
    char *fresh = NULL;
    const char *body = s_cfg_state;

    // antes do primeiro eco deste arranque constroi-se o estado na hora
    if (body == NULL) {
        fresh = remote_config_state();
        body = fresh;
    }
    if (body == NULL) {
        coap_pdu_set_code(response, COAP_RESPONSE_CODE_INTERNAL_ERROR);
        return;
    }
    coap_pdu_set_code(response, COAP_RESPONSE_CODE_CONTENT);
    coap_add_data_large_response(resource, session, request, response,
                                 query, COAP_MEDIATYPE_APPLICATION_JSON,
                                 -1, 0, strlen(body),
                                 (const uint8_t *)body, NULL, NULL);
    if (fresh != NULL) {
        cJSON_free(fresh);
    }
}

/*
    POST /config: o mesmo pedido do config/set do MQTT, tratado pelo mesmo codigo.
    Corre dentro do coap_io_process, que e chamado pela telemetry_task: e a tarefa que
    ja faz o config_apply no MQTT, e a resposta tem de sair neste ACK. A gravacao no
    cartao demora dezenas de ms, muito abaixo dos 2 s da primeira retransmissao do cliente.
    A mudanca de transporte nao se faz aqui: fica marcada e trata-se no ciclo da tarefa.
*/
static void coap_hnd_post_config(coap_resource_t *resource,
                                 coap_session_t *session,
                                 const coap_pdu_t *request,
                                 const coap_string_t *query,
                                 coap_pdu_t *response)
{
    size_t len = 0;
    const uint8_t *data = NULL;
    remote_config_result_t res = REMOTE_CFG_ERR_VALIDATION;
    char *reply;

    (void)resource;
    (void)session;
    (void)query;

    if (!coap_get_data(request, &len, &data) || data == NULL || len == 0) {
        coap_pdu_set_code(response, COAP_RESPONSE_CODE_BAD_REQUEST);
        return;
    }
    if (len >= sizeof(s_cfg_work)) {
        coap_pdu_set_code(response, COAP_RESPONSE_CODE_REQUEST_TOO_LARGE);
        return;
    }

    memcpy(s_cfg_work, data, len);
    s_cfg_work[len] = '\0';
    reply = remote_config_request(s_cfg_work, &res);
    // o pedido pode trazer a password: nao fica na memoria
    memset(s_cfg_work, 0, sizeof(s_cfg_work));
    // os avisos desta alteracao ja estao respondidos pelo eco do pedido
    s_cfg_changed = false;

    if (reply == NULL) {
        coap_pdu_set_code(response, COAP_RESPONSE_CODE_INTERNAL_ERROR);
        return;
    }
    coap_pdu_set_code(response, coap_code_for(res));
    coap_add_json(response, reply);

    // so os ecos de estado passam a ser o estado do recurso; um erro nao muda nada
    if (res == REMOTE_CFG_OK || res == REMOTE_CFG_PENDING) {
        cfg_state_set(reply);
    }
    cJSON_free(reply);
}
```

### SUBSTITUI `coap_process_pending_notifications`

```c
static void coap_process_pending_notifications(void)
{
    if (s_coap_notify_pending && s_coap_obs_resource != NULL) {
        s_coap_notify_pending = false;
        int notified = coap_resource_notify_observers(s_coap_obs_resource, NULL);
        if (notified == 0) {
            s_coap_has_observers = false;
        }
    }
    if (s_cfg_notify_pending && s_coap_cfg_resource != NULL) {
        s_cfg_notify_pending = false;
        (void)coap_resource_notify_observers(s_coap_cfg_resource, NULL);
    }
}
```

### SUBSTITUI `coap_stop_client` por três funções

```c
// so a sessao cliente: o servidor do no e os observadores ficam
static void coap_session_stop(void)
{
    if (s_coap_session != NULL) {
        coap_session_release(s_coap_session);
        s_coap_session = NULL;
    }
    s_coap_nack = false;
    s_ping_mid = COAP_INVALID_MID;
    s_coap_probe_pending = false;
    s_coap_session_down = false;
    s_transport_connected = false;
    memset(s_coap_psk_id, 0, sizeof(s_coap_psk_id));
    memset(s_coap_psk_key, 0, sizeof(s_coap_psk_key));
    system_status_set_transmitting(false);
    system_status_set_telemetry(false);
}

// tudo: so quando o transporte deixa de ser CoAP
static void coap_stop_client(void)
{
    coap_session_stop();
    if (s_coap_ctx != NULL) {
        s_coap_notify_pending = false;
        coap_free_context(s_coap_ctx);
        s_coap_ctx = NULL;
        s_coap_obs_resource = NULL;
        s_coap_cfg_resource = NULL;
    }
    s_coap_has_observers = false;
}

/*
    contexto, endpoint UDP e recursos do no (/telemetry e /config). Criam-se uma vez e
    ficam enquanto o transporte for CoAP: recriar o cliente nao deita fora quem observa.
*/
static bool coap_server_start(void)
{
    coap_address_t listen_addr;

    if (s_coap_ctx != NULL) {
        return true;
    }
    s_coap_ctx = coap_new_context(NULL);
    if (s_coap_ctx == NULL) {
        ESP_LOGE(TAG, "Falha ao criar contexto CoAP");
        return false;
    }

    coap_register_response_handler(s_coap_ctx, coap_response_handler);
    coap_register_nack_handler(s_coap_ctx, coap_nack_handler);
    coap_register_event_handler(s_coap_ctx, coap_event_handler);

    coap_address_init(&listen_addr);
    listen_addr.addr.sin.sin_family = AF_INET;
    listen_addr.addr.sin.sin_addr.s_addr = htonl(INADDR_ANY);
    listen_addr.addr.sin.sin_port = htons(COAP_LOCAL_PORT);

    // sem endpoint o no continua a enviar; so nao atende pedidos
    if (coap_new_endpoint(s_coap_ctx, &listen_addr, COAP_PROTO_UDP) == NULL) {
        ESP_LOGW(TAG, "Endpoint CoAP local indisponivel: o no nao atende pedidos");
        return true;
    }

    s_coap_obs_resource = coap_resource_init(coap_make_str_const("telemetry"), 0);
    if (s_coap_obs_resource != NULL) {
        coap_register_request_handler(s_coap_obs_resource, COAP_REQUEST_GET,
                                      coap_hnd_get_telemetry);
        coap_resource_set_get_observable(s_coap_obs_resource, 1);
        coap_add_resource(s_coap_ctx, s_coap_obs_resource);
    }

    s_coap_cfg_resource = coap_resource_init(coap_make_str_const("config"), 0);
    if (s_coap_cfg_resource != NULL) {
        coap_register_request_handler(s_coap_cfg_resource, COAP_REQUEST_GET,
                                      coap_hnd_get_config);
        coap_register_request_handler(s_coap_cfg_resource, COAP_REQUEST_POST,
                                      coap_hnd_post_config);
        coap_resource_set_get_observable(s_coap_cfg_resource, 1);
        coap_add_resource(s_coap_ctx, s_coap_cfg_resource);
    }

    ESP_LOGI(TAG, "Servidor CoAP do no em coap://<ip>:%d (/telemetry e /config, observaveis)",
             COAP_LOCAL_PORT);
    return true;
}
```

### `coap_start_client` — três alterações

SUBSTITUI a primeira linha (`coap_stop_client();`) por:

```c
    coap_session_stop();
```

SUBSTITUI o bloco que vai de `s_coap_ctx = coap_new_context(NULL);` até ao fim do `if (coap_new_endpoint(...)) { ... }` por:

```c
    if (!coap_server_start()) {
        return false;
    }
```

SUBSTITUI, na falha da sessão, `coap_stop_client();` por nada (o servidor fica):

```c
    if (s_coap_session == NULL) {
        ESP_LOGE(TAG, "Falha ao criar sessao cliente %s", use_dtls ? "CoAPS (DTLS)" : "CoAP");
        return false;
    }
```

### SUBSTITUI `telemetry_stop_all` e o início de `telemetry_start_configured_transport`

SAI: `telemetry_stop_all`. O início de `telemetry_start_configured_transport` passa a ser:

```c
static bool telemetry_start_configured_transport(void)
{
    char uri[CONFIG_URI_MAX] = {0};
    bool have_uri = (config_get_uri(uri, sizeof(uri)) == ESP_OK && uri[0] != '\0');
    bool to_coap = have_uri && (strncmp(uri, "coap://", 7) == 0 || strncmp(uri, "coaps://", 8) == 0);

    mqtt_stop_client();
    // de CoAP para CoAP so muda a sessao: o servidor do no e os observadores ficam
    if (to_coap) {
        coap_session_stop();
    } else {
        coap_stop_client();
    }
    s_transport = TRANSPORT_NONE;

    if (xSemaphoreTake(s_inflight_mutex, portMAX_DELAY) == pdTRUE) {
        s_inflight_msg_id = -1;
        s_inflight_token_len = 0;
        xSemaphoreGive(s_inflight_mutex);
    }

    // um CONNECTED do cliente antigo nao pode confirmar a configuracao nova
    s_link_confirm_pending = false;
    s_coap_acked = false;

    if (!have_uri) {
        ESP_LOGW(TAG, "URI de telemetria nao configurado; a aguardar configuracao");
        return false;
    }
```

O resto (os `if` do esquema) fica igual.

### `publish_status` — ganha um parâmetro

```c
// fica com o texto: publica-o ja ou guarda-o para a proxima ligacao
// is_state: e um eco de estado (ok, pending, reverted), passa a ser o estado do /config
static void publish_status(char *json, bool is_state)
{
    char topic[CONFIG_TOPIC_MAX + 16];

    if (json == NULL) {
        return;
    }
    if (is_state) {
        cfg_state_set(json);
    }
    ... (o resto igual)
```

Chamadas:
- `service_link_confirmed`: `publish_status(remote_config_confirmed(was_window), true);`
- `service_remote_config`, pedido do MQTT:

```c
        remote_config_result_t res = REMOTE_CFG_ERR_VALIDATION;
        char *reply = remote_config_request(s_cfg_work, &res);
        ...
        publish_status(reply, res == REMOTE_CFG_OK || res == REMOTE_CFG_PENDING);
```

- `service_remote_config`, `s_cfg_changed`: `publish_status(remote_config_changed(), true);`
- `service_remote_config`, eco adiado: `publish_status(deferred, false);` (já foi guardado quando nasceu)

---

## PARTE B — `telemetry_task`: o URI não se perde com o Wi-Fi em baixo

SUBSTITUI:

```c
        if (s_uri_reload_pending) {
            s_uri_reload_pending = false;
            if (wifi_manager_is_connected()) {
                transport_started = telemetry_start_configured_transport();
            }
        }
```

por:

```c
        // sem Wi-Fi o pedido fica marcado: quando a rede voltar arranca o transporte novo
        if (s_uri_reload_pending && wifi_manager_is_connected()) {
            s_uri_reload_pending = false;
            transport_started = telemetry_start_configured_transport();
        }
```

## PARTE C — `telemetry_task`: atender o socket com a tarefa a dormir

SUBSTITUI o cálculo do `wait_ticks` e a condição do atendimento:

```c
        /*
            fora do CoAP a tarefa dorme ate ser acordada. Em CoAP o no tambem e servidor:
            acorda de 1 em 1 s para atender o socket (pedidos ao /config, registos de
            Observe), e de 100 em 100 ms com observadores ou a espera do ping/handshake.
        */
        TickType_t wait_ticks = portMAX_DELAY;

        if (s_coap_ctx != NULL) {
            wait_ticks = (s_coap_has_observers || s_coap_probe_pending)
                             ? pdMS_TO_TICKS(COAP_IO_STEP_MS)
                             : pdMS_TO_TICKS(COAP_IDLE_POLL_MS);
        }

        ulTaskNotifyTake(pdTRUE, wait_ticks);

        if (s_coap_ctx != NULL) {
            coap_process_pending_notifications();
            coap_io_process(s_coap_ctx, COAP_IO_NO_WAIT);
            coap_service_probe();
        }
```

**Fica igual:** todo o MQTT, a fila, `coap_send_and_wait_ack`, `coap_deliver`, `coap_backoff_wait`, os handlers de resposta, NACK e eventos, `coap_service_probe`, o `/telemetry`.

---

## Decisões que tomei e pontos fracos

1. **POST e não PUT.** O pedido é um comando com um contador que só vale uma vez; não é a representação nova do recurso, e repeti-lo não dá o mesmo resultado (dá `err_replay`). O PUT tem de ser idempotente.
2. **Códigos:** `ok`/`pending` → 2.04; `err_validation` → 4.00; `err_auth` → 4.01; `err_replay` → 4.03 (autenticado, mas recusado); `err_busy` → 5.03 (recusa temporária, tentar mais tarde). Pedido maior do que o buffer → 4.13.
3. **O `config_apply` corre dentro do handler.** O handler é chamado pelo `coap_io_process`, que corre na `telemetry_task`, a mesma tarefa que já o faz no MQTT. A resposta vai no próprio ACK. Adiar obrigava a uma resposta separada.
4. **O GET devolve o último eco de estado** (`ok`, `pending` ou `reverted`), e não um estado construído na hora, porque é a mesma função que serve as notificações do Observe.
5. **O servidor CoAP do nó só existe com o transporte em CoAP.** Em `mqtt://` não há `/config` por CoAP (há o `config/set`).
6. **Ponto fraco: o `/config` está em UDP simples (porta 5683), mesmo com a telemetria em `coaps://`.** O pedido é autenticado pelo HMAC, mas uma password ou uma PSK enviadas por este canal vão em claro na rede, tal como já vão no MQTT sem TLS.
7. **Ponto fraco:** um pedido maior do que um pacote (cerca de 1 kB) não é aceite; não há transferência por blocos.
8. **Ponto fraco:** em modo CoAP o rádio acorda de 1 em 1 s (parte C). Pesa na energia por leitura do CoAP (anotado no rascunho do RF16).
