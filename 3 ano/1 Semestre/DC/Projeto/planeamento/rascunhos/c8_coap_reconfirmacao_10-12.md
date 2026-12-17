# C8 — confirmação de uma alteração de rede em CoAP (10/12) — rascunho para o "aprovo"

Só `components/telemetry/telemetry.c`, só o caminho CoAP. 22 linhas de código (sem contar comentários).
Não mexe em MQTT/WS, wifi_manager nem config.c.

## Causa (lida no código)
1. Em `coap://`/`coaps://` a rede só é confirmada pela primeira resposta de cada cliente CoAP
   (`if (!s_coap_acked)` nas linhas 922, 976 e 1057, e no `coap_service_probe`). Uma alteração de SSID/password
   não recria o cliente (`on_config_changed` só pede reload para URI/PSK), por isso `s_coap_acked` já está a
   `true` e nada chama o `config_network_confirmed` → reversão aos 60 s.
2. O "reverted" de ontem não foi notificado porque a reversão repôs os mesmos valores: `window_expired`
   chama `notify_changes(changed)` com `changed = 0`, ninguém é avisado e não há eco. Com a correção esse
   caso passa a "ok". Com a password errada os valores mudam, o aviso sai e o eco "reverted" vai para os
   observadores pelo caminho que já existe (`publish_status` → `cfg_state_set` → `s_cfg_notify_pending`).
   Por isso não é preciso mexer no config.c.

## Porque não basta pôr `s_coap_acked = false` no on_config_changed
O wifi_manager só religa depois de um debounce: um ACK que chegue ainda pela ligação antiga confirmava
uma rede que não foi testada. A confirmação só volta a ficar pendente depois do GOT_IP seguinte.

## Código

NOVO nas variáveis, depois de `static bool s_coap_acked = false;` (linha 135):
```c
// alteracao de SSID/password com o no em CoAP: a rede volta a ser confirmada depois do IP seguinte
static volatile bool s_coap_reconfirm = false;
static volatile bool s_coap_reconfirm_ip = false;
```

SUBSTITUI o corpo de `on_config_changed` (linha 441):
```c
static void on_config_changed(config_param_t param)
{
    // qualquer alteracao pede um eco em config/status; quem o publica e a telemetry_task
    s_cfg_changed = true;
    if (param == CONFIG_PARAM_URI || param == CONFIG_PARAM_DTLS_PSK) {
        s_uri_reload_pending = true;
    }
    // em CoAP o cliente nao e recriado: a confirmacao tem de esperar pelo IP da rede nova
    if ((param == CONFIG_PARAM_SSID || param == CONFIG_PARAM_PASSWORD) && (s_transport == TRANSPORT_COAP)) {
        s_coap_reconfirm = true;
        s_coap_reconfirm_ip = false;
    }
    if (s_telemetry_task != NULL) {
        xTaskNotifyGive(s_telemetry_task);
    }
}
```

SUBSTITUI o corpo de `ip_event_handler` (linha 471):
```c
static void ip_event_handler(void *arg, esp_event_base_t base,
                             int32_t event_id, void *event_data)
{
    (void)arg;
    (void)base;
    (void)event_id;
    (void)event_data;

    // o IP que chega depois de uma alteracao de rede em CoAP ja e o da rede nova
    if (s_coap_reconfirm) {
        s_coap_reconfirm_ip = true;
    }
    if (s_telemetry_task != NULL) {
        xTaskNotifyGive(s_telemetry_task);
    }
}
```

NOVO depois de `coap_service_probe()` (fim da função, ~linha 1067):
```c
/*
    depois de uma alteracao de SSID/password em CoAP: com o IP da rede nova, a confirmacao volta a
    ficar pendente e vai um ping. A resposta (ou o ACK da leitura seguinte) chama o
    config_network_confirmed pelo caminho de sempre. Sem a janela ativa (ja revertida) nao faz nada.
*/
static void coap_service_reconfirm(void)
{
    if (!s_coap_reconfirm_ip) {
        return;
    }
    s_coap_reconfirm = false;
    s_coap_reconfirm_ip = false;
    if (!config_window_active() || (s_coap_session == NULL)) {
        return;
    }
    s_coap_acked = false;
    if (s_ping_mid == COAP_INVALID_MID) {
        s_ping_mid = coap_session_send_ping(s_coap_session);
    }
}
```

NOVO no ciclo da `telemetry_task`, logo a seguir a `coap_service_probe();` (linha ~1819):
```c
            coap_service_reconfirm();
```

Fica igual: tudo o resto do telemetry.c (MQTT/WS, janela, fila, servidor /config, `service_link_confirmed`).

## Riscos
- `coaps://`: o ping vai dentro da sessão DTLS já estabelecida; o servidor responde com RST e o
  `coap_nack_handler` confirma como em `coap://`. Se o ping não sair, confirma o ACK da leitura seguinte
  (até 60 s depois: com azar cai fora da janela e reverte, como hoje).
- Password errada: não há IP na rede nova; a janela expira e reverte; o IP da rede antiga chega com a janela
  já fechada e `coap_service_reconfirm` só limpa as flags.

## Testes (por ordem, com o teu "pronto" antes de cada ação)
a) coap://, mesmo SSID/password → "ok" dentro dos 60 s, notificado ao observador do /config.
b) coap://, password errada → "reverted" aos 60 s, notificado.
c) mqtt:// (regressão): rede pelo dashboard → "ok"; password errada → "reverted".
d) coaps://: mesmo SSID/password → "ok".
Depois: ensaio de 1 h em mqtt 60 s.
