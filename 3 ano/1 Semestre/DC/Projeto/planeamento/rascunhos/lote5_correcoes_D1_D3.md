# Lote 5: correções D1 a D3 (por aprovar)

Nada disto está aplicado. Tudo em `components/telemetry/telemetry.c` (linhas do `aad9ee6`). Cada bloco diz onde entra; o que não aparece fica igual.

| | Defeito | Correção |
|---|---|---|
| D1 | Com o servidor do nó criado e o cliente a falhar no arranque (DNS, PSK em falta), a tarefa tenta outra vez a cada 1 s, ou a cada 100 ms com observadores | Espera crescente entre tentativas: 2, 4, 8, 16, 32, 60 s |
| D2 | O servidor do nó só nasce depois de o DNS do servidor remoto resolver | Criar o servidor do nó antes de tudo o resto |
| D3 | Quando a reversão volta para um URI que não é CoAP, o contexto é destruído antes de o "reverted" sair para o observador | Enviar as notificações pendentes antes de destruir o contexto |

API confirmada no libcoap 4.3.5 do projeto: `coap_check_notify(coap_context_t *)` é pública (`coap3/coap_subscribe.h:72`) e é a função que o `coap_io_process` chama para enviar as notificações (`coap_io.c:1342`). Envia sem ler o socket, por isso não corre nenhum handler de pedidos a meio da mudança de transporte.

---

## D1 — espera entre tentativas de arranque

### NOVO nos defines, depois de `COAP_IDLE_POLL_MS` (linha 54)

```c
// espera entre tentativas falhadas de arrancar o transporte: 2, 4, 8, 16, 32, 60 s
#define START_RETRY_MIN_MS          2000
#define START_RETRY_MAX_MS          60000
```

### NOVO nas variáveis de "Estado de transporte", depois de `s_sntp_started` (linha 118)

```c
// o ultimo arranque do transporte falhou: quando foi e quanto se espera ate ao proximo
static bool s_start_failed = false;
static TickType_t s_start_fail_tick = 0;
static uint32_t s_start_wait_ms = START_RETRY_MIN_MS;
```

### NOVO, duas funções depois de `telemetry_start_configured_transport()` (a seguir à linha 1435)

```c
// ja passou a espera desde a ultima tentativa falhada?
static bool transport_retry_due(void)
{
    if (!s_start_failed) {
        return true;
    }
    return (xTaskGetTickCount() - s_start_fail_tick) >= pdMS_TO_TICKS(s_start_wait_ms);
}

/*
	arranca o transporte e, se falhar, marca a espera ate a proxima tentativa.
	Sem isto, com o servidor do no criado, a tarefa acordava de 1 em 1 s e repetia
	o DNS e o erro no log a cada volta.
	new_config: o pedido vem de uma configuracao nova, que comeca sem espera.
*/
static bool transport_start(bool new_config)
{
    if (new_config) {
        s_start_failed = false;
    }
    if (telemetry_start_configured_transport()) {
        s_start_failed = false;
        return true;
    }

    if (s_start_failed) {
        s_start_wait_ms *= 2;
        if (s_start_wait_ms > START_RETRY_MAX_MS) {
            s_start_wait_ms = START_RETRY_MAX_MS;
        }
    } else {
        s_start_wait_ms = START_RETRY_MIN_MS;
    }
    s_start_failed = true;
    s_start_fail_tick = xTaskGetTickCount();
    ESP_LOGW(TAG, "Transporte nao arrancou: nova tentativa daqui a %lu s",
             (unsigned long)(s_start_wait_ms / 1000));
    return false;
}
```

### SUBSTITUI na `telemetry_task()`, o bloco do reload (linhas 1560 a 1564)

```c
        // sem Wi-Fi o pedido fica marcado: quando a rede voltar arranca o transporte novo
        if (s_uri_reload_pending && wifi_manager_is_connected()) {
            s_uri_reload_pending = false;
            transport_started = transport_start(true);
        }
```

### SUBSTITUI na `telemetry_task()`, o bloco `if (!transport_started)` (linhas 1574 a 1579)

```c
        if (!transport_started) {
            if (!transport_retry_due()) {
                continue;
            }
            transport_started = transport_start(false);
            if (!transport_started) {
                continue;
            }
        }
```

Efeito fora do CoAP: se o arranque do MQTT falhar, ou não houver URI, a nova tentativa deixa de ser a cada amostra e passa a respeitar a mesma espera. Uma configuração nova (URI ou PSK) arranca sempre logo, pelo bloco do reload.

---

## D2 — o servidor do nó antes do DNS

### NOVO em `coap_start_client()`, logo depois de `coap_session_stop();` (linha 1058)

```c
    // primeiro o servidor do no: nao depende do URI, do DNS nem do servidor remoto
    if (!coap_server_start()) {
        return false;
    }
```

### SAI de `coap_start_client()` (linhas 1129 a 1131)

```c
    if (!coap_server_start()) {
        return false;
    }
```

Efeito: com um URI `coap://` cujo nome não resolve, o nó fica com o `/config` e o `/telemetry` a responder, e a tarefa a acordar de 1 em 1 s. É isto que torna o D1 necessário: sem a espera do D1, cada volta repetia o DNS.

---

## D3 — o último eco sai antes de o servidor acabar

### SUBSTITUI o corpo de `coap_stop_client()` (linhas 988 a 999)

```c
// tudo: so quando o transporte deixa de ser CoAP
static void coap_stop_client(void)
{
    coap_session_stop();
    if (s_coap_ctx != NULL) {
        /*
        	o ultimo eco (por exemplo o "reverted" de uma mudanca para coap:// que nao
        	ligou) ainda sai para quem observa. O coap_check_notify envia sem ler o
        	socket: nenhum pedido novo e atendido a meio da mudanca de transporte.
        */
        coap_process_pending_notifications();
        coap_check_notify(s_coap_ctx);
        s_coap_notify_pending = false;
        s_cfg_notify_pending = false;
        coap_free_context(s_coap_ctx);
        s_coap_ctx = NULL;
        s_coap_obs_resource = NULL;
        s_coap_cfg_resource = NULL;
    }
    s_coap_has_observers = false;
}
```

Diferenças para o que está: as duas linhas de envio e o `s_cfg_notify_pending = false`. As notificações são NON (visto no log do observador), por isso saem num só pacote e não precisam de ACK.

---

## O que fica igual

`coap_server_start()`, `coap_session_stop()`, `telemetry_start_configured_transport()`, `coap_process_pending_notifications()`, os handlers do `/config` e do `/telemetry`, `coap_deliver()` e todo o `remote_config.c`.

## Como se testa (em placa, depois de aplicado)

1. **D1 + D2:** nó em `mqtt://`. Pedido de mudança de URI para `coap://nome-que-nao-existe.invalid:5683/x`. Esperado no log: "Servidor CoAP do no..." uma vez, "Falha DNS" e "nova tentativa daqui a 2 s", 4 s, 8 s... (não uma linha por segundo). Durante a janela, um `GET /config` ao nó responde 2.05.
2. **D3:** no mesmo teste, um observador registado no `/config` durante a janela recebe o "reverted" aos 60 s, antes de o nó voltar ao MQTT.
3. Regressão: repetir a sequência de pedidos do teste do `/config` já feito (GET, POST ok, erros, pending, reverted, busy) e 0 `task_wdt`.

O teste 1 precisa do Tiago só para lançar a captura; não há ações na placa.

## Commits previstos

Um por assunto, cada um compilado de raiz:
- `telemetry: servidor CoAP do no criado antes de resolver o servidor remoto` (D2)
- `telemetry: espera crescente entre tentativas de arrancar o transporte` (D1)
- `telemetry: o ultimo eco do /config sai antes de o servidor CoAP acabar` (D3)
