# Lote 4 e parte 0b: código proposto (por aprovar)

Nada disto está aplicado. Cada bloco diz onde entra. O que não aparece fica igual.

---

## PARTE 0b — passkey no TFT (`display`)

### `display.h` — NOVO, depois de `display_init`

```c
/*
    mostram e tiram a passkey do emparelhamento BLE (RF9'), em grande, por cima do resto do ecra
    podem ser chamadas de qualquer tarefa (a do NimBLE incluida): so guardam o valor e acordam
    a tarefa do display, que e quem desenha
*/
void display_show_passkey(uint32_t passkey);
void display_clear_passkey(void);
```

### `display.c` — cabeçalho: mais uma linha na lista de fases

```c
      7. Passkey do emparelhamento BLE por cima do ecra (RF9')
```

### `display.c` — DEFINES, NOVO bloco no fim

```c
// ###################
// Passkey do emparelhamento BLE por cima do ecra (RF9')
#define PASSKEY_DIGITS          6
#define PASSKEY_MOD             1000000UL
#define PASSKEY_TITLE           "BLE PIN"
#define PASSKEY_TITLE_SCALE     2
#define PASSKEY_TITLE_Y         8
#define PASSKEY_DIGIT_SCALE     4       // 24 x 32 por digito
#define PASSKEY_DIGITS_Y        36
#define PASSKEY_RAW_MIN         1700    // brilho minimo com a passkey no ecra (~24 % do duty)
// ###################
```

### `display.c` — VARIAVEIS, NOVO bloco no fim

```c
// ###################
// Passkey do emparelhamento BLE por cima do ecra (RF9')
// escritas por quem pede (tarefa do NimBLE), lidas pela tarefa do display e pela do brilho
static atomic_bool      passkey_wanted = false;
static _Atomic uint32_t passkey_value = 0;
// ###################
```

### `display.c` — FUNCOES, fase do brilho: SUBSTITUI o fim do ciclo de `brightness_task`

Entra uma variável `int32_t target = 0;` e o ciclo passa a comparar com `target`:

```c
        bright.ema = ema_update(bright.ema, raw);

        // com a passkey no ecra o brilho nao desce do minimo legivel, esteja o pot onde estiver
        target = bright.ema;
        if (atomic_load(&passkey_wanted) && (target < PASSKEY_RAW_MIN)) {
            target = PASSKEY_RAW_MIN;
        }

        // so mexe no LEDC quando o valor pedido se afasta do que esta aplicado
        delta = target - bright.applied;
        if (delta < 0) {
            delta = -delta;
        }
        if (delta >= BRIGHT_DEADBAND) {
            backlight_apply(target);
        }
```

### `display.c` — FUNCOES, NOVO bloco antes de `display_task` (dentro da fase do multi-ecrã não: bloco próprio)

```c
// ###################
// Passkey do emparelhamento BLE por cima do ecra (RF9')

/*
    um digito de cada vez: os seis seguidos, a esta escala, nao cabem no strip_buf.
    A passkey nunca vai para o log.
*/
static void passkey_draw(uint32_t passkey) {
    char     digits[PASSKEY_DIGITS + 1];
    char     one[2] = { '\0', '\0' };
    uint16_t digit_w = (uint16_t)(FONT5X7_ADVANCE * PASSKEY_DIGIT_SCALE);
    uint16_t title_w = (uint16_t)(strlen(PASSKEY_TITLE) * FONT5X7_ADVANCE * PASSKEY_TITLE_SCALE);
    uint16_t x0 = (uint16_t)((TFT_WIDTH - PASSKEY_DIGITS * digit_w) / 2);
    size_t   i;

    snprintf(digits, sizeof(digits), "%06" PRIu32, (uint32_t)(passkey % PASSKEY_MOD));

    fill_rect(0, 0, TFT_WIDTH, TFT_HEIGHT, COLOR_BLACK);
    draw_text((uint16_t)((TFT_WIDTH - title_w) / 2), PASSKEY_TITLE_Y, PASSKEY_TITLE_SCALE,
              COLOR_CYAN, COLOR_BLACK, PASSKEY_TITLE);

    for (i = 0; i < PASSKEY_DIGITS; i++) {
        one[0] = digits[i];
        draw_text((uint16_t)(x0 + i * digit_w), PASSKEY_DIGITS_Y, PASSKEY_DIGIT_SCALE,
                  COLOR_WHITE, COLOR_BLACK, one);
    }
}
// ###################
```

### `display.c` — `display_task`: variáveis novas e SUBSTITUI o ciclo `while (1)`

Variáveis novas no topo da função:

```c
    bool            passkey_drawn = false;
    uint32_t        passkey_shown = 0;
    bool            passkey_want;
    uint32_t        passkey_now;
```

Na falha do `st7735_init`, antes do `vTaskDelete(NULL)`:

```c
        display_task_handle = NULL;     // ninguem volta a acordar uma tarefa que ja nao existe
```

Ciclo:

```c
    while (1) {
        /*
            quem bloqueia e o botao (no maximo DISPLAY_POLL_MS), para a pagina mudar logo.
            A passkey acorda a tarefa pela mesma notificacao: com o botao solto o
            boot_read_tap devolve false e so se perdem os 30 ms do debounce.
        */
        if (ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(DISPLAY_POLL_MS)) > 0) {
            if (boot_read_tap(&btn) && !passkey_drawn) {
                page_show(page_next(current_page), &sample, have_sample);
            }
        }

        if (!passkey_drawn && (current_page != ZONE_PAGE_1) && !btn.pressed &&
            ((xTaskGetTickCount() - btn.last_activity_tick) >= pdMS_TO_TICKS(PAGE_TIMEOUT_MS))) {
            page_show(ZONE_PAGE_1, &sample, have_sample);
        }

        // a amostra guarda-se sempre; so nao se desenha por baixo da passkey
        if (xQueueReceive(sample_queue, &sample, 0) == pdTRUE) {
            have_sample = true;
            if (!passkey_drawn) {
                update_from_sample(&sample);
            }
        }

        have_st = (system_status_get(&st) == ESP_OK);

        // ###################
        // Aviso do sd_card quando o cartao volta (RF2, ADR 0007)
        // le e limpa de uma vez, um aviso que chegue entretanto nao se perde
        if (atomic_exchange(&sd_remounted, false)) {
            recover_pending = true;
        }
        // ###################

        if (recover_pending) {
            err = screen_recover(&sample, have_sample);
            if (err == ESP_OK) {
                ESP_LOGI(TAG, "ecra reiniciado depois de repor o cartao");
                recover_pending = false;
                recover_err_logged = false;
                // o ecra voltou ao principal: se havia passkey, desenha-se outra vez ja a seguir
                passkey_drawn = false;
            } else if (!recover_err_logged) {
                // tenta de novo no ciclo seguinte; so a primeira falha vai para o log
                ESP_LOGE(TAG, "reinicio do ecra falhou: %s", esp_err_to_name(err));
                recover_err_logged = true;
            }
        }

        // ###################
        // Passkey do emparelhamento BLE por cima do ecra (RF9')
        passkey_want = atomic_load(&passkey_wanted);
        passkey_now = atomic_load(&passkey_value);
        if (passkey_want && (!passkey_drawn || (passkey_now != passkey_shown))) {
            passkey_draw(passkey_now);
            passkey_drawn = true;
            passkey_shown = passkey_now;
            ESP_LOGI(TAG, "passkey BLE no ecra");
        } else if (!passkey_want && passkey_drawn) {
            passkey_drawn = false;
            show_main_screen();
            if (have_sample) {
                update_from_sample(&sample);
            }
            ESP_LOGI(TAG, "passkey BLE retirada do ecra");
        }
        // ###################

        if (!passkey_drawn) {
            update_from_status(have_st ? &st : NULL);
        }
    }
```

### `display.c` — PUBLICA, NOVO no fim

```c
void display_show_passkey(uint32_t passkey) {
    atomic_store(&passkey_value, passkey);
    atomic_store(&passkey_wanted, true);
    if (display_task_handle != NULL) {
        xTaskNotifyGive(display_task_handle);
    }
}

void display_clear_passkey(void) {
    atomic_store(&passkey_wanted, false);
    if (display_task_handle != NULL) {
        xTaskNotifyGive(display_task_handle);
    }
}
```

**Fica igual:** tudo o resto do `display.c` (driver, páginas, botão, itens, `display_init`).

---

## LOTE 4 — `telemetry.c` (só a parte CoAP e duas linhas da tarefa)

### DEFINES — NOVO, depois de `COAP_TOKEN_LEN`

```c
/*
    prazo total de espera pelo ACK de uma amostra CoAP. E o MAX_TRANSMIT_WAIT do RFC 7252
    (2 s x 31 x 1,5 = 93 s) com folga: ao fim dele o libcoap ja desistiu e avisou pelo NACK.
    Chegar aqui quer dizer que o aviso nao veio, por isso o cliente e recriado.
*/
#define COAP_ACK_DEADLINE_MS        95000
// espera entre tentativas falhadas: 2, 4, 8, 16, 32, 60 s
#define COAP_BACKOFF_MIN_MS         2000
#define COAP_BACKOFF_MAX_MS         60000
```

SAI: `RETRY_BACKOFF_MS` só se já não for usado pelo MQTT (confirmo ao aplicar).

### TIPOS — NOVO, depois de `tx_item_t`

```c
// como acabou a tentativa de envio de uma amostra por CoAP
typedef enum {
    COAP_TX_OK = 0,         // resposta 2.xx
    COAP_TX_REJECTED,       // resposta 4.xx ou 5.xx
    COAP_TX_NO_ANSWER,      // o libcoap esgotou as retransmissoes
    COAP_TX_SESSION,        // sessao em baixo (DTLS falhado, envio recusado, prazo esgotado)
    COAP_TX_ABORTED,        // mudou o URI ou caiu o Wi-Fi a meio
} coap_tx_result_t;
```

### VARIAVEIS — NOVO, junto das do CoAP

```c
// mid da amostra em voo (com o token, sob o s_inflight_mutex)
static coap_mid_t s_inflight_mid = COAP_INVALID_MID;
// mid do ping que confirma a rede durante a janela de 60 s
static coap_mid_t s_ping_mid = COAP_INVALID_MID;
// ha um ping ou um handshake DTLS a espera de resposta: a tarefa nao pode dormir sem prazo
static volatile bool s_coap_probe_pending = false;
// a sessao cliente falhou: o cliente tem de ser recriado
static volatile bool s_coap_session_down = false;
// codigo 4.xx/5.xx da resposta a amostra em voo; 0 se nao houve
static volatile uint8_t s_coap_reject_code = 0;
static uint32_t s_coap_backoff_ms = COAP_BACKOFF_MIN_MS;
// episodio de erro aberto: uma linha no oplog por episodio, nao por tentativa
static bool s_coap_episode = false;
```

### SUBSTITUI o corpo de `coap_response_handler`

```c
static coap_response_t coap_response_handler(coap_session_t *session,
                                             const coap_pdu_t *sent,
                                             const coap_pdu_t *received,
                                             const coap_mid_t mid)
{
    (void)session;
    (void)sent;
    (void)mid;

    coap_pdu_code_t rcode = coap_pdu_get_code(received);
    coap_bin_const_t rtoken = coap_pdu_get_token(received);
    int rclass = COAP_RESPONSE_CLASS(rcode);

    if (xSemaphoreTake(s_inflight_mutex, portMAX_DELAY) == pdTRUE) {
        // so conta a resposta com o token da amostra em voo; o resto sao duplicados
        if (s_inflight_token_len > 0 &&
            rtoken.length == s_inflight_token_len &&
            memcmp(rtoken.s, s_inflight_token, s_inflight_token_len) == 0) {

            if (rclass == 2) {
                // a primeira resposta deste cliente prova que o servidor existe
                if (!s_coap_acked) {
                    s_coap_acked = true;
                    s_link_confirm_pending = true;
                }
                s_inflight_token_len = 0;
                s_inflight_mid = COAP_INVALID_MID;
                s_coap_reject_code = 0;
                s_transport_connected = true;
                system_status_set_telemetry(true);
                system_status_set_transmitting(false);
                xSemaphoreGive(s_ack_sem);
            } else if (rclass == 4 || rclass == 5) {
                // o servidor recusou: a amostra fica na fila e repete com espera (RF14)
                s_inflight_token_len = 0;
                s_inflight_mid = COAP_INVALID_MID;
                s_coap_reject_code = (uint8_t)rcode;
                system_status_set_transmitting(false);
                xSemaphoreGive(s_ack_sem);
            }
        } else {
            ESP_LOGD(TAG, "ACK/resposta CoAP duplicado ou fora de sequencia ignorado");
        }
        xSemaphoreGive(s_inflight_mutex);
    }

    return COAP_RESPONSE_OK;
}
```

### SUBSTITUI o corpo de `coap_nack_handler`

```c
static void coap_nack_handler(coap_session_t *session,
                              const coap_pdu_t *sent,
                              const coap_nack_reason_t reason,
                              const coap_mid_t mid)
{
    bool ours = false;

    (void)session;

    /*
        resposta ao ping: o libcoap entrega o RST como um NACK. Um RST prova que o
        servidor existe; qualquer outra razao quer dizer que ninguem respondeu.
    */
    if (s_ping_mid != COAP_INVALID_MID && mid == s_ping_mid) {
        s_ping_mid = COAP_INVALID_MID;
        s_coap_probe_pending = false;
        if (reason == COAP_NACK_RST) {
            ESP_LOGI(TAG, "Servidor CoAP respondeu ao ping");
            if (!s_coap_acked) {
                s_coap_acked = true;
                s_link_confirm_pending = true;
            }
        } else {
            ESP_LOGW(TAG, "Ping CoAP sem resposta (reason=%d)", (int)reason);
        }
        return;
    }

    if (xSemaphoreTake(s_inflight_mutex, portMAX_DELAY) == pdTRUE) {
        // so o NACK da amostra em voo conta: o mid, e o token quando o libcoap da a mensagem
        if (s_inflight_token_len > 0 && mid == s_inflight_mid) {
            ours = true;
            if (sent != NULL) {
                coap_bin_const_t stoken = coap_pdu_get_token(sent);

                ours = (stoken.length == s_inflight_token_len &&
                        memcmp(stoken.s, s_inflight_token, s_inflight_token_len) == 0);
            }
        }
        if (ours) {
            s_inflight_token_len = 0;
            s_inflight_mid = COAP_INVALID_MID;
            s_coap_nack = true;
            if (reason == COAP_NACK_TLS_FAILED || reason == COAP_NACK_NOT_DELIVERABLE) {
                s_coap_session_down = true;
            }
            system_status_set_transmitting(false);
            xSemaphoreGive(s_ack_sem);
        }
        xSemaphoreGive(s_inflight_mutex);
    }

    if (ours) {
        ESP_LOGW(TAG, "Falha/NACK na entrega CoAP (reason=%d, mid=%d); amostra mantida", (int)reason, (int)mid);
    } else {
        // por exemplo uma notificacao do Observe que ficou sem ACK: nao e a amostra em voo
        ESP_LOGW(TAG, "NACK CoAP de outra mensagem (reason=%d, mid=%d): ignorado", (int)reason, (int)mid);
    }
}
```

### NOVO, depois de `coap_nack_handler`

```c
// estado da sessao cliente; as sessoes dos observadores (lado servidor) nao interessam aqui
static int coap_event_handler(coap_session_t *session, const coap_event_t event)
{
    if (session == NULL || session != s_coap_session) {
        return 0;
    }

    switch (event) {
        case COAP_EVENT_DTLS_CONNECTED:
            // handshake completo: o servidor existe e a PSK esta certa
            ESP_LOGI(TAG, "Sessao DTLS estabelecida");
            s_coap_session_down = false;
            s_coap_probe_pending = false;
            if (!s_coap_acked) {
                s_coap_acked = true;
                s_link_confirm_pending = true;
            }
            break;
        case COAP_EVENT_DTLS_ERROR:
        case COAP_EVENT_DTLS_CLOSED:
        case COAP_EVENT_SESSION_FAILED:
        case COAP_EVENT_SESSION_CLOSED:
            ESP_LOGW(TAG, "Sessao CoAP em baixo (evento 0x%04x)", (unsigned)event);
            s_coap_session_down = true;
            s_coap_probe_pending = false;
            break;
        default:
            break;
    }
    return 0;
}
```

### `coap_stop_client` — NOVO, junto do `s_coap_nack = false;`

```c
    s_ping_mid = COAP_INVALID_MID;
    s_coap_probe_pending = false;
    s_coap_session_down = false;
```

### `coap_start_client` — duas alterações

NOVO, depois de `coap_register_nack_handler(...)`:

```c
    coap_register_event_handler(s_coap_ctx, coap_event_handler);
```

NOVO, depois do `if (s_coap_session == NULL) { ... }` e antes do `s_transport_connected = true;`:

```c
    /*
        com a janela de 60 s aberta e a fila vazia ninguem confirmava a rede (ADR 0008).
        Em coap:// vai um ping (CON vazio): o servidor responde com RST. Em coaps:// o
        libcoap so deixa enviar depois do handshake, e e o fim do handshake que confirma.
    */
    if (config_window_active()) {
        if (use_dtls) {
            s_coap_probe_pending = true;
        } else {
            s_ping_mid = coap_session_send_ping(s_coap_session);
            s_coap_probe_pending = (s_ping_mid != COAP_INVALID_MID);
        }
    }
```

### SUBSTITUI `coap_send_and_wait_ack` (passa a devolver `coap_tx_result_t`)

A construção do PDU fica igual até ao `cJSON_free(json_str);`, com estas diferenças: o primeiro `if` passa a ser

```c
    if (s_coap_ctx == NULL || s_coap_session == NULL || s_coap_session_down) {
        return COAP_TX_SESSION;
    }
```

e cada `return false;` por falta de memória passa a `return COAP_TX_NO_ANSWER;`. Daí para baixo:

```c
    coap_tx_result_t result = COAP_TX_SESSION;
    TickType_t start;

    if (xSemaphoreTake(s_inflight_mutex, portMAX_DELAY) == pdTRUE) {
        xSemaphoreTake(s_ack_sem, 0);
        s_coap_nack = false;
        s_coap_reject_code = 0;
        memcpy(s_inflight_token, token, sizeof(token));
        s_inflight_token_len = sizeof(token);
        s_inflight_mid = mid;
        system_status_set_transmitting(true);
        xSemaphoreGive(s_inflight_mutex);
    }

    if (coap_send(s_coap_session, pdu) == COAP_INVALID_MID) {
        result = COAP_TX_SESSION;
    } else {
        start = xTaskGetTickCount();
        while (1) {
            if (s_uri_reload_pending || !wifi_manager_is_connected()) {
                result = COAP_TX_ABORTED;
                break;
            }

            // retransmissoes do libcoap e rececao do ACK, do NACK e dos eventos da sessao
            coap_process_pending_notifications();
            coap_io_process(s_coap_ctx, COAP_IO_STEP_MS);

            if (xSemaphoreTake(s_ack_sem, 0) == pdTRUE) {
                if (s_coap_reject_code != 0) {
                    result = COAP_TX_REJECTED;
                } else if (!s_coap_nack) {
                    result = COAP_TX_OK;
                } else {
                    result = s_coap_session_down ? COAP_TX_SESSION : COAP_TX_NO_ANSWER;
                }
                break;
            }
            if (s_coap_session_down) {
                result = COAP_TX_SESSION;
                break;
            }
            if ((xTaskGetTickCount() - start) >= pdMS_TO_TICKS(COAP_ACK_DEADLINE_MS)) {
                ESP_LOGW(TAG, "Prazo do ACK CoAP esgotado para seq=%lu", (unsigned long)rec->seq);
                result = COAP_TX_SESSION;
                break;
            }

            /*
                com a sessao falhada ou um erro no socket o coap_io_process volta logo.
                Este tick garante que cada volta bloqueia e que a idle corre (era o TWDT).
            */
            vTaskDelay(1);
        }
    }

    if (xSemaphoreTake(s_inflight_mutex, portMAX_DELAY) == pdTRUE) {
        s_inflight_token_len = 0;
        s_inflight_mid = COAP_INVALID_MID;
        system_status_set_transmitting(false);
        xSemaphoreGive(s_inflight_mutex);
    }

    return result;
}
```

### NOVO, depois de `coap_send_and_wait_ack`

```c
// espera entre tentativas falhadas; o libcoap continua a ser atendido (observadores)
static void coap_backoff_wait(void)
{
    TickType_t start = xTaskGetTickCount();
    TickType_t total = pdMS_TO_TICKS(s_coap_backoff_ms);

    ESP_LOGW(TAG, "CoAP: nova tentativa daqui a %lu s", (unsigned long)(s_coap_backoff_ms / 1000));
    while (!s_uri_reload_pending && wifi_manager_is_connected() &&
           (xTaskGetTickCount() - start) < total) {
        if (s_coap_ctx != NULL) {
            coap_process_pending_notifications();
            coap_io_process(s_coap_ctx, COAP_IO_NO_WAIT);
        }
        vTaskDelay(pdMS_TO_TICKS(COAP_IO_STEP_MS));
    }

    s_coap_backoff_ms *= 2;
    if (s_coap_backoff_ms > COAP_BACKOFF_MAX_MS) {
        s_coap_backoff_ms = COAP_BACKOFF_MAX_MS;
    }
}

// uma linha no oplog quando o episodio abre; as tentativas seguintes so vao para o log serie
static void coap_episode_open(const char *what, uint8_t code)
{
    system_status_set_telemetry(false);
    if (s_coap_episode) {
        return;
    }
    s_coap_episode = true;
    if (code != 0) {
        (void)sd_oplog_log(OPLOG_WARN, TAG, "CoAP: resposta %u.%02u em /%s; a amostra fica na fila",
                           (unsigned)COAP_RESPONSE_CLASS(code), (unsigned)(code & 0x1F), s_coap_target_path);
    } else {
        (void)sd_oplog_log(OPLOG_WARN, TAG, "CoAP: %s; a amostra fica na fila", what);
    }
}

// envia uma amostra e trata a falha: quem chama so quer saber se ficou confirmada
static bool coap_deliver(const sd_datalog_record_t *rec, uint32_t pending)
{
    coap_tx_result_t res = coap_send_and_wait_ack(rec, pending);
    uint8_t code = s_coap_reject_code;

    switch (res) {
        case COAP_TX_OK:
            // uma 2.xx fecha o episodio e repoe a espera no minimo
            s_coap_episode = false;
            s_coap_backoff_ms = COAP_BACKOFF_MIN_MS;
            return true;
        case COAP_TX_ABORTED:
            return false;
        case COAP_TX_REJECTED:
            ESP_LOGW(TAG, "Resposta CoAP de erro %u.%02u para seq=%lu",
                     (unsigned)COAP_RESPONSE_CLASS(code), (unsigned)(code & 0x1F), (unsigned long)rec->seq);
            coap_episode_open("", code);
            coap_backoff_wait();
            return false;
        case COAP_TX_NO_ANSWER:
            coap_episode_open("servidor sem resposta", 0);
            coap_backoff_wait();
            return false;
        case COAP_TX_SESSION:
            coap_episode_open("sessao em baixo", 0);
            coap_backoff_wait();
            // recria o cliente pelo caminho do reload; a notificacao evita que a tarefa adormeca
            s_uri_reload_pending = true;
            xTaskNotifyGive(s_telemetry_task);
            return false;
    }
    return false;
}
```

### `telemetry_task` — duas linhas

SUBSTITUI a condição do `wait_ticks` (acorda também com um ping ou handshake pendente):

```c
        TickType_t wait_ticks = (s_transport == TRANSPORT_COAP && s_coap_ctx != NULL &&
                                 (s_coap_has_observers || s_coap_probe_pending))
                                    ? pdMS_TO_TICKS(COAP_IO_STEP_MS)
                                    : portMAX_DELAY;
```

SUBSTITUI a chamada do CoAP no ciclo de envio:

```c
                confirmed = coap_deliver(&item.rec, pending);
```

**Fica igual:** todo o MQTT, a fila, `service_link_confirmed`, `service_remote_config`, `coap_hnd_get_telemetry`, `coap_process_pending_notifications`, `coap_add_uri_path_options`, o resto de `coap_start_client` e de `telemetry_task`.

---

## Decisões que tomei e pontos fracos

1. **Prazo de 95 s** (MAX_TRANSMIT_WAIT do RFC 7252 com 2 s de folga), e não os 35 s do PUBACK. Com menos, o nó desistia com o libcoap ainda a retransmitir a mesma mensagem, e a tentativa seguinte criava um duplicado. O prazo é só uma rede de segurança; quem normalmente acaba a espera é o NACK do libcoap.
2. **Sessão em baixo = recriar o cliente** pelo caminho do reload que já existe. Custo: o recurso observável é recriado e os observadores têm de se registar outra vez.
3. **Ping só em `coap://`.** Em `coaps://` o libcoap recusa o ping antes do handshake; quem confirma é o fim do handshake (prova o servidor e a PSK).
4. **O ping chega pelo NACK handler** (o libcoap 4.3.5 entrega o RST de um CON como `COAP_NACK_RST`). Um servidor que não responda a CON vazios não confirma pelo ping; confirma na primeira amostra.
5. **"O system_status reflete o erro"**: uso o `system_status_set_telemetry(false)` que já existe (LED e ecrã mostram a telemetria em baixo); volta a `true` na 2.xx seguinte. Não criei um campo novo.
6. **Uma linha no oplog por episódio**, seja qual for a causa (4.xx/5.xx com código e caminho; sem resposta; sessão em baixo). O episódio só fecha com uma 2.xx.
7. **Ponto fraco:** durante a espera crescente (até 60 s) a tarefa não envia nada, nem por outro caminho; uma mudança de URI interrompe a espera.
8. **Ponto fraco:** o `coap_tool.py` de teste responde 2.04 a tudo, incluindo ao ping. Vou acrescentar-lhe RST ao CON vazio e respostas 4.04/5.03 (é ferramenta, não firmware).
