# Código aprovado pela app (09/12) — rascunho para o "aprovo"

Um commit por assunto. Build de raiz (git archive) nas 3 configurações: defaults, nowindow, nopower.

## 1. C1 — main.c compila sem POWER_SAVE (commit: "main: includes do esp_event e esp_netif fora do POWER_SAVE")
`main/main.c` SUBSTITUI as linhas 33-38:
```c
#include "esp_event.h"
#include "esp_netif.h"

#if CONFIG_ECONODE_POWER_SAVE
#include "esp_pm.h"
#include "driver/gpio.h"
#endif
```

## 2. C3 — SSID fora da consola série (commit: "main: o driver do Wi-Fi so escreve avisos na consola (RNF6')")
`main/main.c` NOVO logo antes de `err = wifi_manager_init();`:
```c
    // o driver do Wi-Fi escreve o nome da rede em cada ligacao: so avisos e erros (RNF6')
    esp_log_level_set("wifi", ESP_LOG_WARN);
```

## 3. C2 — o cartão só é lido com pendentes (commit: "sd_datalog: o peek nao le o cartao sem registos na fila (v2 sec. 5)")
`components/sd_datalog/sd_datalog.c`, em `sd_datalog_queue_peek`, SUBSTITUI
`if (err == ESP_OK) err = queue_find_head();` por:
```c
    // sem pendentes nao ha nada para ler: o cartao so e lido quando ha registos na fila (v2 sec. 5)
    if ((err == ESP_OK) && !head_valid && pending_known && (queue_pending == 0)) {
        err = ESP_ERR_NOT_FOUND;
    }
    if (err == ESP_OK) err = queue_find_head();
```
(o queue_pending sobe em cada amostra gravada, linha 724, e desce em cada ack, linha 862; ESP_ERR_NOT_FOUND já é a resposta "fila vazia" que o tx_next trata.)
No mesmo commit, `docs/arquitetura-v2.md` secção 5: cumprimento parcial (task notification para amostras novas; a tarefa acorda também por Observe, novas tentativas e janela e nessa volta só consulta um contador em RAM; sem pendentes o cartão não é lido).

## 4. C5 — a janela fecha com o cartão fora (commit: "telemetry: a janela do Wi-Fi so conta o cartao montado")
`components/telemetry/telemetry.c` NOVO depois de `pending_total()`:
```c
// o que a janela ainda tem para enviar: o cartao so conta montado, fora o numero fica parado
static bool window_has_work(void)
{
    uint32_t sd = 0;

    if (telemetry_get_pending_count() > 0) {
        return true;
    }
    if (!sd_card_is_mounted()) {
        return false;
    }
    if (sd_datalog_queue_pending(&sd) != ESP_OK) {
        return false;
    }
    return sd > 0;
}
```
SUBSTITUI em `window_should_close`:
`if (window_busy() || (s_transport_connected && (pending_total() > 0))) {`
por
`if (window_busy() || (s_transport_connected && window_has_work())) {`

## 5. C6 — caminho CoAP sem "//" (commit: "telemetry: caminho CoAP por omissao sem barra dupla")
`components/telemetry/telemetry.c` SUBSTITUI o `else { ... }` do caminho por omissão (linhas 1195-1200):
```c
    } else {
        // caminho por omissao: base dos topicos mais "telemetry", com ou sem '/' no fim da base
        (void)topic_for("telemetry", s_coap_target_path, sizeof(s_coap_target_path));
    }
```

## 6. C4 — base dos tópicos no arranque (commit: "display: base dos topicos no ecra de arranque (v1 2.1.3)")
`components/display/display.c`, em `show_boot`:
NOVO na lista de variáveis: `char     topic[CONFIG_TOPIC_MAX];`
NOVO antes de `draw_text(132, 69, 1, COLOR_WHITE, COLOR_BLACK, FW_VERSION);`:
```c
    draw_text(3, 69, 1, COLOR_GREEN, COLOR_BLACK, "TOPIC");
    if (config_get_topic_base(topic, sizeof(topic)) == ESP_OK) {
        draw_text(36, 69, 1, COLOR_WHITE, COLOR_BLACK, topic);
    }
```
No mesmo commit, C11 (comentário errado, display.c:704-706) SUBSTITUI o texto do bloco por:
```c
        /*
            com a luz acesa ou o botao premido corre de 100 em 100 ms, como sempre. As
            escuras le o potenciometro de 500 em 500 ms (uma volta grande acende a luz) e
            o toque no BOOT acorda-a mais cedo (boot_isr).
        */
```

## 7. Decisão 8 — versão nas linhas do oplog (commit: "sd_oplog: versao do formato em cada linha (v1 2.1.3)")
`components/sd_oplog/sd_oplog.c`:
NOVO nos defines: 
```c
// versao do formato das linhas do oplog.txt (v1 2.1.3: registos no cartao levam versao)
#define OPLOG_FORMAT_VERSION 1
```
SUBSTITUI o `fprintf` de `write_entry`:
```c
    n = fprintf(f, "v%d %" PRIu32 " %s %s: %s\n", OPLOG_FORMAT_VERSION,
                e->timestamp_ms, names[e->level], e->tag, e->msg);
```
Linha resultante: `v1 5787 INFO MAIN: arranque ...`. As linhas antigas do ficheiro ficam sem prefixo (o ficheiro é só acrescentado). Formato documentado no README (secção do cartão) e no ADR 0004 (Atualização).

## Testes (depois do flash, numa sessão)
1. Arranque: `grep -c "connected with"` = 0 no série; foto do ecrã de arranque (TOPIC) — ação tua.
2. Oplog: linhas novas com `v1` (lido no fim pelo cartão no PC, ou pela linha do série).
3. CoAP sem caminho: `coap://192.168.1.207:5683` → servidor mostra `path=/econode/1019/telemetry`; voltar a mqtt.
4. RF17 curto: broker parado 3 min, 0 perdas, por ordem.
5. C5 (ação tua): broker parado → 1 leitura no cartão → tirar o cartão → broker de volta → "Janela Wi-Fi fechada" no série; repor o cartão.
6. Ensaio de 1 h no USB a mqtt 60 s: boot_id estável, seq contínuo, período 60 s.

Fica igual: tudo o resto destes ficheiros (nenhuma função sai).
