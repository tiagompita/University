# Plano para o módulo `telemetry` (RF17, RF7′, RF4′, RF18, RF14 e duplicados MQTT)

Análise só de leitura, feita a 07/12 sobre o `master` em `52f6a58`. Nada foi compilado nem testado em placa.
Os números de linha são os da working tree nesse commit.

Legenda: **[V]** verificado a ler o código ou a correr `git`/`grep`; **[H]** hipótese ou suposição, não provada.

Ficheiros lidos: `components/telemetry/telemetry.c` (911 linhas) e `telemetry.h`, `sd_datalog.c/.h`, `config.c/.h`,
`system_status.h`, `wifi_manager.c`, `main/main.c`, `sd_card.h`, `display.c` (zona do `Pend`), ADR 0004, 0007, 0008, 0009,
`dashboard/README.md`, `projeto_v2.pdf` (os requisitos com plica estão no v2, não no `projeto_v1.pdf`),
`managed_components/espressif__mqtt` (v1.1.0) e `espressif__coap` (4.3.5~8), ESP-IDF v6.1 no WSL.

---

## 0. Estado atual em uma página

| Requisito | O que existe | O que falta |
|---|---|---|
| RF17 | Fila do cartão pronta no `sd_datalog` (peek/ack/pending/callback). A telemetria **não a usa**: subscreve o `sample_bus` e guarda tudo numa fila em RAM de 64 | Trocar a origem das amostras, peek/ack, RAM só sem cartão |
| RF7′ | `config_apply`, janela de 60 s, `config_network_confirmed`, `config_last_revert` prontos no `config` | A telemetria não chama **nada** disto: sem `config/set`, sem `config/status`, sem recurso CoAP, sem HMAC, sem confirmação |
| RF4′ | Coluna `utc` e `boot_id` no CSV, `seq` monótono em NVS | **Ninguém arranca o SNTP**; o payload não leva `utc` nem `boot_id` |
| RF18 | `system_status_set_pending_ram/sd`, ecrã com `Pend` | A telemetria nunca chama `system_status_set_pending_ram`; o `pending` do payload só conta a RAM |
| RF14 | CON, token de 8 bytes, deteção de duplicados na resposta | O NACK continua sem comparar `mid` nem token |
| Duplicados MQTT | — | Reenvio do esp-mqtt a cada 1 s sem PUBACK; mais três problemas encontrados no caminho |

Consequências do estado atual **[V]**:

- `config_network_confirmed()` não é chamada em lado nenhum (`grep` no repo: só a declaração em `config.h:106` e a definição em `config.c:1159`). Logo `net_confirmed` fica sempre `false` e a condição de `config.c:1115` nunca abre janela: **a reversão de 60 s está inativa no firmware integrado**. Todas as alterações de rede por BLE são gravadas de imediato.
- `system_status_set_pending_ram()` não é chamada em lado nenhum (só a definição em `system_status.c:119`). `pending_ram_known` fica `false` e o ecrã mostra `Pend --` para sempre (`display.c:865`).
- `sd_datalog_queue_ack()` não é chamada: o `queue_pending` do cartão só cresce (`sd_datalog.c:718`), e o cursor nunca avança.
- O `datalog.csv` da noite de 07/12 tem a coluna `utc` vazia em todas as linhas (ex.: `23900,,879,1586,1807,6385,0,2`), coerente com não haver SNTP.

---

## Ordem de trabalho proposta (por dependência)

1. **P0 — canalização** (CMake, `sdkconfig.defaults`): não é matéria da UC.
2. **P1 — SNTP** (RF4′): independente, pequeno, e só depois dele o `utc` do cartão deixa de vir vazio.
3. **P2 — `config_network_confirmed()`** (RF7′, parte mínima): 1 flag e 1 chamada; ativa a reversão de 60 s para o BLE, que hoje não funciona.
4. **P3 — fila do cartão na telemetria** (RF17) **+ payload com `utc`/`boot_id`** (RF4′) **+ `pending`** (RF18): têm de ir no mesmo commit, incluindo a soma no `display.c` (o TODO de `display.c:856-863` exige-o).
5. **P4 — robustez do MQTT** (ponto 6): prazo na espera do PUBACK, reenvio a 1 s, cópia antiga na outbox, inversão de locks. Fica depois do P3 porque a fila do cartão (backlog grande) é que expõe estes casos.
6. **P5 — NACK do CoAP** (RF14) e resposta de erro que bloqueia a tarefa.
7. **P6 — configuração remota** (RF7′ completo): HMAC e contador, `config/set`, `config/status`, recurso CoAP `config`, eco `reverted`.

P1, P2, P4 e P5 são independentes entre si. P6 depende de P2. P3 não depende de nenhum, mas é o maior.

---

## P0 — Canalização

| Onde | O quê | Risco |
|---|---|---|
| `components/telemetry/CMakeLists.txt:4` | Acrescentar `sd_datalog` ao `REQUIRES` (hoje: `mqtt common sample_bus config system_status wifi_manager espressif__cjson coap lwip`). Para o P3 também `sd_oplog` (perdas da RAM no oplog, ADR 0009 ponto 3); para o P6 `nvs_flash` e `mbedtls` | Nenhum. O `sample_bus` pode sair do `REQUIRES` depois do P3 |
| `sdkconfig.defaults` | `CONFIG_MQTT_REPORT_DELETED_MESSAGES=y` (P4; hoje "is not set", `sdkconfig:4494`) | Muda o `sdkconfig` gerado; apagar o `sdkconfig` ou correr `reconfigure` |
| `sdkconfig.defaults` | Opcional: `CONFIG_LWIP_SNTP_STARTUP_DELAY=n` (hoje `y`, atraso aleatório até 5000 ms antes do primeiro pedido SNTP) | A primeira amostra de um arranque a frio sai aos ~4,5 s; com o atraso, nunca tem `utc` |

---

## P1 — SNTP (RF4′)

**[V] Não existe.** `grep -i sntp` em `components/` e `main/` só devolve comentários (`display.c:508`, `display.c:815`, `sd_datalog.c:301`). O `format_utc()` (`sd_datalog.c:303-320`) lê `time(NULL)` e devolve `""` enquanto o relógio estiver antes de 2026-01-01 (`UTC_VALID_FROM`, linha 54). Sem SNTP o relógio nunca passa dessa data.

**API na v6.1 [V]** (`~/esp/v6.1/esp-idf/components/esp_netif/include/esp_netif_sntp.h`, tag `v6.1`):
`esp_netif_sntp_init(const esp_sntp_config_t *)` (l. 99), `esp_netif_sntp_start(void)` (l. 107), `esp_netif_sntp_sync_wait(TickType_t)` (l. 121), `esp_netif_sntp_deinit(void)` (l. 112), macro `ESP_NETIF_SNTP_DEFAULT_CONFIG(server)` (l. 75). Campos confirmados: `smooth_sync`, `server_from_dhcp`, `wait_for_sync`, `start`, `sync_cb`, `renew_servers_after_new_IP`, `ip_event_to_renew`. O `sdkconfig` tem `CONFIG_LWIP_SNTP_MAX_SERVERS=1` e `CONFIG_LWIP_SNTP_UPDATE_DELAY=3600000` (acerto de hora a hora).

**Onde entra (decisão do grupo, três sítios possíveis):**

| Sítio | A favor | Contra |
|---|---|---|
| `wifi_manager.c` | Já tem o `esp_netif_init()` (l. 119) e o `IP_EVENT_STA_GOT_IP` (l. 88-99) | Mistura hora com Wi-Fi |
| `main.c` | Visível na ordem de arranque | Precisa de um handler de IP só para isto |
| Módulo novo `timesync` | Uma responsabilidade | Mais um componente para 20 linhas |

**Sequência:**
1. Uma vez, depois do `esp_netif_init()`: `esp_netif_sntp_init()` com a config por omissão alterada para `.start = false` (e `.wait_for_sync = false` se ninguém for chamar o `sync_wait`).
2. No primeiro `IP_EVENT_STA_GOT_IP`: `esp_netif_sntp_start()`. Repetir a chamada nas ligações seguintes não é preciso; o lwIP repete os pedidos sozinho.
3. Opcional: `sync_cb` para escrever uma linha no oplog quando a hora fica acertada (o callback corre na tarefa do lwIP: só `sd_oplog_log`, que põe na queue).

**Porquê `.start = false`:** com `.start = true` antes de haver IP o primeiro pedido falha e o lwIP recua com tempos crescentes; o acerto pode atrasar-se muito depois de a rede ligar. **[H]** — não medi; é o comportamento descrito do `sntp.c` do lwIP.

**Riscos:**
- O servidor (`pool.ntp.org`) precisa de DNS e de saída para a Internet. Numa rede de laboratório isolada não acerta nunca e o `utc` continua vazio. Alternativas: `server_from_dhcp = true`, ou o PC do broker como servidor NTP. **Dúvida em aberto.**
- O `format_utc()` já aguenta o salto do relógio quando a hora chega (calcula `agora - idade`), e o `gmtime_r` não depende do fuso. Não é preciso `setenv("TZ")`.
- O enunciado pede que a estratégia para os registos anteriores ao primeiro acerto fique documentada: está no ADR 0009 (ponto 5 e limitações), mas falta dizer o que a **telemetria** faz com eles (ver P3, serialização).

---

## P2 — `config_network_confirmed()` (RF7′, parte mínima)

**Nomes reais em `config.h` [V]:** `void config_network_confirmed(void)` (l. 106), `bool config_window_active(void)` (l. 114), `uint32_t config_last_revert(void)` (l. 117, lê **e limpa**), `esp_err_t config_apply(const config_update_t *u)` (l. 93), `CONFIG_FIELD(param)` (l. 81), `CONFIG_ERR_NOT_SAVED` (l. 34).

**Restrição do header (l. 107-112):** chamar da **tarefa da telemetria**, nunca do handler de eventos, porque grava no cartão (`save_changes`, `config.c:1185`) e toma o `save_mutex`.

**Onde:**

| Passo | Ficheiro, função, linhas | O quê |
|---|---|---|
| Flag | `telemetry.c`, junto de `s_uri_reload_pending` (l. 71) | `static volatile bool s_connected_event = false;` |
| Pôr a flag (MQTT) | `mqtt_event_handler`, `case MQTT_EVENT_CONNECTED` (l. 229-236) | `s_connected_event = true;` antes do `xTaskNotifyGive` que já lá está. O handler corre na tarefa do esp-mqtt, com o lock da API tomado (`mqtt_client.c:1982`): não pode gravar no cartão |
| Pôr a flag (CoAP) | Ver nota abaixo; **não** em `coap_start_client` (l. 634) | — |
| Consumir | `telemetry_task`, logo a seguir ao `ulTaskNotifyTake` (l. 804), e também no início de cada volta do ciclo de escoamento (l. 830) | Se a flag estiver posta: limpa, guarda `config_window_active()`, chama `config_network_confirmed()` |
| Limpar | `telemetry_start_configured_transport` (l. 763), no início | `s_connected_event = false;` para um `CONNECTED` da ligação antiga não confirmar a configuração nova |

**Nota CoAP — armadilha [V]:** `coap_start_client` põe `s_transport_connected = true` logo depois de criar a sessão (l. 634-635). Em `coap://` isso é só um socket UDP: não houve troca nenhuma com o servidor. Confirmar aí validava qualquer URI CoAP, mesmo errado, e a reversão nunca acontecia. O sinal certo em CoAP é a primeira resposta 2.xx com o token em voo (`coap_response_handler`, l. 451-456). Problema: com a fila vazia e período maior do que 60 s não há CON dentro da janela, e a alteração revertia sem razão. Saídas possíveis (**decisão do grupo**):
- enviar um ping CoAP ao arrancar o transporte com janela ativa — `coap_session_send_ping()` existe (`coap_session.h:804`) e a resposta chega por `coap_register_pong_handler()` (`coap_net.h:143`) **[V]**;
- em `coaps://`, usar o fim do handshake: `COAP_EVENT_DTLS_CONNECTED` (`coap_event.h:41`) com `coap_register_event_handler()` (`coap_event.h:158`) **[V]**. Não testei nenhuma das duas.

**Bug existente que estraga a janela [V]:** `telemetry_task`, l. 811-816:

```c
if (s_uri_reload_pending) {
    s_uri_reload_pending = false;
    if (wifi_manager_is_connected()) {
        transport_started = telemetry_start_configured_transport();
    }
}
```

Se o Wi-Fi estiver em baixo quando a flag é lida, a flag é limpa, o transporte não é reiniciado e `transport_started` continua `true`. O cliente antigo fica a tentar o URI antigo e **o URI novo perde-se até ao reboot**. Acontece de certeza num `config/set` com SSID e URI juntos: o `notify_changes` (`config.c:608-614`) avisa por ordem do enum (SSID, PASSWORD, URI), o `wifi_manager` desliga o Wi-Fi no aviso do SSID (`wifi_manager.c:102-106`, `163-164`) e a telemetria lê a flag com o Wi-Fi já em baixo. Correção: no ramo sem Wi-Fi, parar tudo e pôr `transport_started = false`, para a l. 822 arrancar com o URI novo quando o Wi-Fi voltar.

**Outro caso [H]:** mudar só o SSID/password para outra rede da mesma LAN. Se a ligação TCP ao broker sobreviver à troca (mesmo IP por DHCP), não há `MQTT_EVENT_CONNECTED` novo e a janela expira com tudo a funcionar. O `on_config_changed` da telemetria (l. 194-202) ignora SSID e PASSWORD. Tratar esses dois parâmetros como reinício do transporte garante um `CONNECTED` novo. Não verifiquei se o esp-mqtt deteta a troca sozinho.

**Risco da mudança:** baixo. `config_network_confirmed()` sem janela ativa só põe `net_confirmed = true` e sai (`config.c:1178-1181`). A partir daí as alterações de rede por BLE passam a ter janela: é o comportamento que o ADR 0008 descreve, mas é uma mudança visível nos testes do BLE (o SSID fica pendente até à password, `config.h:133-134`).

---

## P3 — Fila do cartão na telemetria (RF17) + payload (RF4′) + `pending` (RF18)

### 3.1 API real do `sd_datalog` [V] (`sd_datalog.h`)

| Nome | Linha | Notas |
|---|---|---|
| `typedef void (*sd_datalog_sample_cb_t)(const sample_t *sample, bool queued)` | 46 | Corre na `datalog_task` (prio 7), **fora** do lock do cartão (`sd_datalog.c:731-736`). `queued = false`: não ficou no cartão |
| `void sd_datalog_set_sample_cb(sd_datalog_sample_cb_t cb)` | 52 | Um só ouvinte |
| `uint32_t sd_datalog_boot_id(void)` | 55 | 0 se a NVS falhou |
| `esp_err_t sd_datalog_queue_peek(sd_datalog_record_t *out)` | 63 | `ESP_OK`, `ESP_ERR_NOT_FOUND` (vazia), `SD_DATALOG_ERR_NO_CARD` |
| `esp_err_t sd_datalog_queue_ack(uint32_t seq)` | 72 | `ESP_OK`, `ESP_ERR_INVALID_ARG` (o seq não é o da cabeça), `ESP_ERR_NOT_FOUND`, `SD_DATALOG_ERR_NO_CARD` |
| `esp_err_t sd_datalog_queue_pending(uint32_t *count)` | 78 | Não toca no cartão; `SD_DATALOG_ERR_NO_CARD` sem cartão ou com a fila por ler |
| `sd_datalog_record_t` | 29-38 | `seq, utc[21], uptime_ms, boot_id, temperature, humidity, status, version` |

### 3.2 O que a telemetria faz hoje [V]

- Subscreve o `sample_bus` por conta própria (`telemetry_init`, l. 867 e 874) e tem uma tarefa `telemetry_rx` (l. 181-190, criada em 895-897) que faz `pending_push` de **todas** as amostras para a fila em RAM (`s_pending_buf[64]`, l. 49-53).
- O ciclo de escoamento (l. 829-856) só conhece essa fila: `pending_peek` (l. 832), envio, `pending_pop` (l. 847).
- Não inclui `sd_datalog.h`.

### 3.3 Mudanças

| # | Onde | O quê | Risco |
|---|---|---|---|
| a | `telemetry_init`, l. 867, 874 e 895-900 | **SAI** a subscrição ao `sample_bus`, a `s_sample_queue`, o `s_bus_index` e a tarefa `telemetry_bus_rx_task` (l. 181-190). **ENTRA** `sd_datalog_set_sample_cb(on_sample)` | A telemetria passa a depender do `sd_datalog`: se o `sd_datalog_init` falhar (`main.c:210-214`), não chega nenhuma amostra. É o que o ADR 0009 já assume ("a telemetria passa a depender do `sd_datalog`"). Liberta uma posição no `sample_bus` e ~2,5 KB de stack |
| b | Função nova `on_sample(const sample_t *sample, bool queued)` | Guarda a última amostra (para o Observe do CoAP, hoje em `pending_push` l. 125-126), põe `s_coap_notify_pending`, e **só se `queued == false`** mete na fila em RAM. Em qualquer caso `xTaskNotifyGive` | Corre na `datalog_task`: o `s_pending_mutex` só pode ser segurado por instantes. Nunca chamar `sd_datalog_queue_*` com esse mutex tomado |
| c | Ciclo de escoamento, l. 829-856 | A condição `telemetry_get_pending_count() > 0` (l. 831) passa a "há algo na RAM ou no cartão". A origem escolhe-se a cada volta (3.4). A confirmação vai para a origem certa (3.5) | Ver 3.4 e 3.5 |
| d | `serialize_sample_json`, l. 86-106, e as duas funções de envio (l. 300 e 660) | Passam a receber um `sd_datalog_record_t` em vez de `sample_t` (3.6) | Muda três assinaturas e o handler do GET (l. 400) |
| e | `pending_push`, l. 116-120 | A perda por fila cheia só faz `ESP_LOGW`. O ADR 0009 ponto 3 pede o registo no oplog | Uma linha por amostra enchia o oplog: contar e escrever uma linha quando a fila deixar de estar cheia |
| f | `telemetry.c:48` e `telemetry.c:27` | Comentários desatualizados ("migrada para fila persistente no RF4′"; "stack aumentada para 6144" com o define a 8192) | — |

### 3.4 Escolha da origem

> **DECIDIDO (07/12, na app):** envia-se sempre o menor `seq` entre a cabeça do cartão (peek) e a da RAM (regra B). Com o cartão fora envia-se a RAM (a falha do cartão não é falta de rede); quem recebe ordena pelo `seq`. O texto "RAM primeiro, depois o cartão" abaixo fica só como histórico.

O pedido é: RAM só sem cartão, e despejar a RAM antes do cartão quando ele volta. O ADR 0009 (ponto 3) só diz que a RAM se usa com o cartão em falta; **não define a ordem quando o cartão volta**.

Há um caso em que "RAM primeiro" troca a ordem de aquisição que o RF17 pede: rede em baixo, ficam registos por entregar no cartão; o cartão sai; as amostras seguintes vão para a RAM; o cartão volta. Os registos do cartão são **mais antigos** do que os da RAM. Como o `seq` é único e crescente entre arranques (NVS, `sensor.c:25-83`), comparar os dois `seq` resolve todos os casos com a mesma quantidade de código.

Esqueleto (ilustração, não é para colar):

```c
typedef enum {
    TX_SRC_NONE = 0,
    TX_SRC_RAM,
    TX_SRC_SD,
} tx_source_t;

typedef struct {
    tx_source_t         source;
    sd_datalog_record_t rec;    // formato comum aos dois caminhos
} tx_item_t;

static bool tx_next(tx_item_t *out)
{
    sample_t            ram;
    sd_datalog_record_t sd;
    bool                has_ram = pending_peek(&ram);
    bool                has_sd  = (sd_datalog_queue_peek(&sd) == ESP_OK);

    out->source = TX_SRC_NONE;
    if (!has_ram && !has_sd) {
        return false;
    }
    // regra A (a pedida):  if (has_ram)
    // regra B (ordem estrita pelo seq):
    if (has_ram && (!has_sd || ram.seq < sd.seq)) {
        out->source = TX_SRC_RAM;
        out->rec = record_from_sample(&ram);    // ver 3.6
    } else {
        out->source = TX_SRC_SD;
        out->rec = sd;
    }
    return true;
}
```

Custos e riscos **[V]**:
- O `sd_datalog_queue_peek` toma o lock do cartão (`sd_datalog.c:818`) e pode esperar por uma escrita da `datalog_task`. Com a cabeça já lida (`head_valid`, l. 599) não toca no cartão.
- Sem cartão o peek devolve `SD_DATALOG_ERR_NO_CARD` de imediato (o `sd_card_lock` falha): a RAM passa a ser a única origem, sem código a mais.
- Um erro de leitura dentro do peek chama `sd_card_report_failure()` (l. 825-828): o cartão é desmontado e a telemetria cai para a RAM sozinha.

### 3.5 Confirmação

```c
static void tx_confirm(const tx_item_t *it)
{
    switch (it->source) {
        case TX_SRC_RAM:
            pending_pop_seq(it->rec.seq);                   // so tira se a cabeca ainda for este seq
            break;
        case TX_SRC_SD:
            (void)sd_datalog_queue_ack(it->rec.seq);        // qualquer erro: o proximo tx_next decide
            break;
        case TX_SRC_NONE:
            break;
    }
}
```

- `sd_datalog_queue_ack` com erro: `ESP_ERR_INVALID_ARG` (a fila foi relida, outro cartão) e `SD_DATALOG_ERR_NO_CARD` (cursor não gravado) não pedem nada à telemetria. No segundo caso o registo volta a sair no peek e é reenviado: é o duplicado que o ADR 0009 ponto 6 aceita.
- **Bug existente na fila em RAM [V]:** `pending_peek` copia a cabeça (l. 146); se a fila encher durante o envio, o `pending_push` avança a cabeça (l. 116-118); o `pending_pop` (l. 160-162) avança-a outra vez e **tira uma amostra que nunca foi enviada**. Só acontece com a fila cheia (64) a meio de um envio. Daí o `pending_pop_seq`: tirar só se o `seq` da cabeça for o do item confirmado.
- Cada ack custa uma gravação do cursor (`cursor_save`, `sd_datalog.c:493-509`: escrever, `fsync`, apagar, renomear) mais um CMD13. Num backlog de milhares de registos isto marca o ritmo do escoamento. **[H]** dezenas de ms por registo; medir em placa. O ADR 0009 já assume este custo.

### 3.6 Serialização (RF4′: `utc` e `boot_id` no payload)

**[V]** O payload atual (l. 93-101) tem `format_version, sample_version, seq, timestamp_ms, temperature_c, humidity_pct, battery_pct, sensor_status, pending`. Não tem `utc` nem `boot_id`. O dashboard já os lê (`dashboard/app.js:56-81`) e aguenta a falta dos dois.

Correspondência `sd_datalog_record_t` → JSON:

| Campo JSON | Do registo | Nota |
|---|---|---|
| `seq` | `rec.seq` | |
| `timestamp_ms` | `rec.uptime_ms` | Tempo desde o arranque **desse** `boot_id` |
| `boot_id` | `rec.boot_id` | Novo |
| `utc` | `rec.utc` | Novo. Se vier vazio: ver abaixo |
| `temperature_c`, `humidity_pct` | `rec.temperature / 100.0`, `rec.humidity / 100.0` | |
| `sensor_status` | `rec.status` | |
| `sample_version` | — | O registo não o guarda; `rec.version` é a versão do **registo** (2), não a da amostra (1). Decidir: enviar a constante `SAMPLE_FORMAT_VERSION`, ou trocar por `record_version` |
| `battery_pct` | `system_status_get_battery_pct()` | É a bateria do momento do envio, não a da medição. Num backlog é igual em todos |
| `format_version` | `TELEMETRY_PAYLOAD_VERSION` (`telemetry.h:20`, hoje 2) | Com dois campos novos, decidir se sobe para 3 |

Amostra da RAM convertida para o mesmo formato:

```c
static sd_datalog_record_t record_from_sample(const sample_t *s)
{
    return (sd_datalog_record_t){
        .seq         = s->seq,
        .utc         = "",                          // calculado no envio, se ja houver hora
        .uptime_ms   = s->timestamp_ms,
        .boot_id     = sd_datalog_boot_id(),        // a RAM e sempre do arranque atual
        .temperature = s->temperature,
        .humidity    = s->humidity,
        .status      = s->sensor_status,
        .version     = SD_DATALOG_RECORD_VERSION,
    };
}
```

`utc` vazio (gravado antes do SNTP, ou amostra da RAM): o ADR 0009 diz que quem envia pode calcular a hora pelo `uptime_ms` **se o registo for do arranque atual**. Regra: se `rec.utc[0] == '\0'` e `rec.boot_id == sd_datalog_boot_id()` e o relógio já estiver acertado, `utc = agora - (uptime_agora - rec.uptime_ms)`; caso contrário o campo não vai no JSON. A conta é a de `format_utc` (`sd_datalog.c:303-320`), que é `static`: ou se repete na telemetria, ou o `sd_datalog` a expõe (**decisão**; é o módulo do Tiago). Esta regra é a "estratégia para os registos anteriores à primeira sincronização" que o RF4′ manda documentar.

### 3.7 Acordar a tarefa sem polling

O enunciado (secção 5, "Sinalização da fila de pendentes") proíbe consultar a fila periodicamente; a notificação só sinaliza. Fontes de notificação depois da mudança: `on_sample` (amostra nova, no cartão ou na RAM), `MQTT_EVENT_CONNECTED` (l. 233-235), IP (l. 212-214), config (l. 198-200).

**Buraco [V]:** o cartão volta com registos por entregar e não chega amostra nova. O `sd_datalog` acorda a sua própria tarefa (`on_sd_event`, `sd_datalog.c:289`) e relê a fila, mas ninguém avisa a telemetria. O backlog fica parado até à amostra seguinte (até 3600 s). Saídas:

| Saída | Custo |
|---|---|
| Aceitar: a amostra seguinte acorda a tarefa | Zero código; atraso de até um período. Documentar |
| A telemetria regista um callback no `sd_card` | `SD_CARD_MAX_CALLBACKS` é 4 (`sd_card.h`) e **já estão os 4 ocupados**: `config.c:858`, `display.c:1265`, `sd_datalog.c:781`, `main.c:189`. Obriga a subir o limite para 5 |
| O `sd_datalog` avisa o ouvinte depois de reler a fila | Mexe na API do `sd_datalog` (um segundo callback ou um valor reservado) |

### 3.8 RF18 dentro deste commit

| Onde | O quê |
|---|---|
| `pending_push` (depois da l. 123) e `pending_pop` (depois da l. 162), e uma vez em `telemetry_init` | `system_status_set_pending_ram((uint32_t)n)` com a contagem lida dentro do mutex e a chamada feita **depois** de o largar. A chamada no init põe `pending_ram_known = true` com 0, e o ecrã deixa de mostrar `Pend --` |
| Ciclo de escoamento, l. 836-837, e `coap_hnd_get_telemetry`, l. 400 | O `pending` do payload passa a ser RAM + cartão |
| `display.c:864-872` (`format_pending`) | Somar `pending_sd` quando `pending_sd_known` (o TODO das l. 856-863). **Mesmo commit**, para o ecrã e o payload nunca divergirem |

```c
static uint32_t pending_total(void)
{
    uint32_t ram = (uint32_t)telemetry_get_pending_count();
    uint32_t sd  = 0;

    if (sd_datalog_queue_pending(&sd) != ESP_OK) {
        sd = 0;     // sem cartao ou fila por ler: o ecra tambem nao a conta
    }
    return ram + sd;
}
```

Pontos a decidir:
- Hoje o payload leva `pending - 1` (l. 837: o que fica **depois** de esta ser confirmada). O ecrã mostra `n` até ao ack. Diferem em 1 durante o envio. O RF18 fala em "leituras adquiridas e ainda não confirmadas": no instante do envio esta ainda não está confirmada, por isso `n` é a leitura mais literal. Escolher uma e escrevê-la no ADR 0005.
- Com o cartão fora, `pending_sd_known` é `false` (`sd_datalog.c:269`): o total fica só com a RAM e os registos presos no cartão ausente desaparecem da conta. Documentar.
- `telemetry_get_pending_count()` (`telemetry.h:26`) deixa de ter utilizadores fora do módulo (**[V]** `grep`: só o próprio `telemetry.c`). Pode ficar `static` ou devolver o total.

### 3.9 Testes em placa que isto desbloqueia

`TESTES_HW.md` K.9 (reiniciar com o broker desligado; as amostras de antes do reinício saem primeiro; no máximo um duplicado) está "pendente, só depois da parte do Dinis".

---

## P4 — Robustez do MQTT e a amostra 23900 repetida 10 vezes (ponto 6)

### 4.1 Os factos

**[V]** `logs/s8_P_noite/fase1_arranques.csv`, ciclo 28: primeira mensagem aos **16,34 s** (os ciclos vizinhos: 4,50 a 5,81 s), `seqs = 23900 ×10, 23901, 23902`, `pending` da primeira = 0. No cartão a 23900 aparece uma vez (`cartao/datalog.csv:6992`). O CSV não guarda a hora de chegada de cada cópia, e não há log série desse arranque.

### 4.2 Causa provada pelo código: reenvio do esp-mqtt a cada 1 s sem PUBACK

**[V]** `managed_components/espressif__mqtt/mqtt_client.c:2121-2127`, na tarefa do cliente, em estado ligado:

```c
} else if (has_timed_out(last_retransmit, client->config->message_retransmit_timeout)) {
    last_retransmit = platform_tick_get_ms();
    item = outbox_dequeue(client->outbox, TRANSMITTED, &msg_tick);
    if (item && (last_retransmit - msg_tick > client->config->message_retransmit_timeout))  {
        mqtt_resend_queued(client, item);
    }
```

- `message_retransmit_timeout` por omissão é 1000 ms (`lib/include/mqtt_config.h:114`, aplicado em `mqtt_client.c:496-497`). O `mqtt_start_client` (`telemetry.c:283-286`) só define o URI e o `reconnect_timeout_ms`.
- Depois do reenvio o tick do item **não é atualizado**, por isso a mensagem volta a sair a cada segundo, com a flag DUP (`mqtt_client.c:1856-1858`), na **mesma** ligação TCP, enquanto não chegar o PUBACK.
- O broker entrega cada PUBLISH QoS 1 que recebe; não descarta os DUP.
- A telemetria não republica nada neste caminho: o ciclo de `mqtt_send_and_wait_ack` (l. 340-350) só espera. As cópias vêm todas da biblioteca.
- **Já reproduzido em placa:** `TESTES_HW.md` E.8b (03/12), broker suspenso ~16 s → "o subscritor recebeu o seq=5 16 vezes (o cliente reenvia o PUBLISH a cada ~1 s com o broker parado)". Está nos pendentes do `CONTEXTO.md:85` ("duplicados por retransmissão a ~1 s").

### 4.3 O que é hipótese no ciclo 28

**[H]** Que no ciclo 28 o PUBACK demorou cerca de 10 s. Encaixa nos números: um arranque normal publica aos ~4,6 a 5,8 s; com `CONFIG_LWIP_TCP_RTO_TIME=1500` (`sdkconfig:3574`) um segmento TCP perdido é repetido aos +1,5, +4,5 e +10,5 s; 5,8 + 10,5 = 16,3 s, e a primeira mensagem chegou aos 16,34 s. Nesses ~10 s o esp-mqtt escreveu uma cópia por segundo no socket, que ficaram atrás do segmento perdido e chegaram todas juntas: 1 original + 9 cópias = 10. **Não está provado**: sem log série nem horas de chegada não distingo um segmento perdido de um broker lento.

Para confirmar num próximo ensaio: guardar a hora de chegada de cada mensagem no `night_test.py` (cópias no mesmo milissegundo = fila do TCP; espaçadas 1 s = broker lento) e correr o mosquitto com `-v` (mostra `d1` nos PUBLISH repetidos).

### 4.4 Outros caminhos para duplicados, provados pelo código mas que dão 1 cópia por ocorrência

| # | Caminho | Prova |
|---|---|---|
| D2 | A ligação cai com uma amostra em voo. `mqtt_send_and_wait_ack` sai do ciclo e devolve `false` (l. 340, 352). Ao religar, o ciclo de escoamento volta a publicar a mesma amostra com `msg_id` novo (l. 325). A cópia antiga **continua na outbox** (só sai com o PUBACK, ao fim de 30 s, ou no `stop`) e o esp-mqtt reenvia-a ao religar | A cópia já escrita fica `TRANSMITTED` e sai outra vez pelo ramo das l. 2121-2127 depois de religar; `mqtt_client.c:1938` (expiração aos 30 s), `2186` (`outbox_delete_all_items` só no fim da tarefa) |
| D3 | `esp_mqtt_client_publish` mete a mensagem na outbox (`mqtt_client.c:2613`) **antes** de a escrever. Se a escrita falhar devolve -1 (l. 2655-2658) sem a tirar. A telemetria vê -1, espera 2 s (l. 335-338) e publica outra vez | A cópia fica `QUEUED` e sai pelo reenvio dos `QUEUED` (l. ~2079-2099) ao religar |

Para 10 cópias seriam precisas 9 quedas de ligação em 12 s: muito menos provável do que o 4.2.

### 4.5 Três problemas mais graves encontrados no mesmo código

**B1 — espera pelo PUBACK sem prazo [V].** O ciclo das l. 340-350 só sai com o PUBACK, com a ligação a cair ou com mudança de URI. A outbox apaga as mensagens com mais de 30 s (`OUTBOX_EXPIRED_TIMEOUT_MS`, `mqtt_config.h:108`; `mqtt_client.c:1938`) e, com `CONFIG_MQTT_REPORT_DELETED_MESSAGES` desligado, não avisa ninguém. Com o broker ligado mas sem responder mais de 30 s, a mensagem é apagada e a telemetria fica à espera de um PUBACK que já não pode chegar, até a ligação cair. O E.8b só parou o broker 16 s.

**B2 — inversão de locks, deadlock possível [V na ordem dos locks, H na ocorrência].** A tarefa da telemetria toma o `s_inflight_mutex` (l. 321) e **dentro dele** chama `esp_mqtt_client_publish` (l. 325), que toma o lock da API do cliente (`mqtt_client.c:2584`). A tarefa do esp-mqtt toma o lock da API no início de cada volta (`mqtt_client.c:1982`) e, com ele tomado, despacha o `MQTT_EVENT_PUBLISHED`, cujo handler toma o `s_inflight_mutex` com `portMAX_DELAY` (l. 246). Ordens opostas. Basta chegar um PUBACK de uma mensagem que **não** é a que está a ser publicada: é exatamente o caso D2 (cópia antiga confirmada no momento em que a telemetria republica). As duas tarefas ficam paradas para sempre e nenhum watchdog as apanha. Nunca foi observado; com o backlog do cartão a ser escoado logo a seguir a religar, a janela aparece mais vezes.

**B3 — a amostra tirada da fila errada (3.5).**

### 4.6 Mudanças

| # | Onde | O quê | Risco |
|---|---|---|---|
| a | `mqtt_start_client`, l. 283-286 | Definir `.session.message_retransmit_timeout` (campo confirmado em `mqtt_client.h:357`) com um valor bem acima de 1 s e abaixo dos 30 s da outbox. Dentro de uma ligação o TCP já garante a entrega; o reenvio só serve depois de religar, e esse é feito à parte (`QUEUED`) | Com um valor ≥ 30 s a mensagem expira sem nunca ser reenviada |
| b | `mqtt_send_and_wait_ack`, l. 340-350 | Uma queda de ligação deixa de devolver `false`: continua à espera do **mesmo** `msg_id`, porque a outbox reenvia sozinha ao religar. Só desiste com `MQTT_EVENT_DELETED` desse `msg_id` (precisa do P0), com mudança de URI ou com `stop`. Resolve D2 e B1 | O `mqtt_stop_client` (l. 267-277) apaga a outbox: aí tem de devolver `false` |
| c | `mqtt_event_handler` | `case MQTT_EVENT_DELETED` (evento confirmado em `mqtt_client.h:86`): se for o `msg_id` em voo, sinaliza falha | Só existe com `CONFIG_MQTT_REPORT_DELETED_MESSAGES=y` |
| d | l. 321-332 e 245-254 | Não chamar `esp_mqtt_client_publish` com o `s_inflight_mutex` tomado. Alternativa: o handler guarda sempre o último `msg_id` confirmado; a telemetria publica sem mutex e só depois, dentro dele, vê se o PUBACK já chegou | Refaz a correção da corrida do commit `6610198`; rever com cuidado |
| e | Dashboard / servidor | Os duplicados continuam possíveis (QoS 1 é "pelo menos uma vez", e o ADR 0009 ponto 6 já os aceita). Quem recebe descarta pelo `seq`; o dashboard já os conta | — |

Para o RF16 (latência envio → PUBACK, `TESTES_HW.md` E.10 bloqueado): falta uma linha de log por confirmação com o `msg_id` e os ms. Cabe em (b).

---

## P5 — NACK do CoAP (RF14)

### 5.1 Os dois commits do Dinis **não** resolveram [V]

- `git show 042f0c7` ("retoma envio CoAP apos NACK sem bloquear a fila"): o handler deixou de marcar o transporte como desligado e passou a pôr `s_coap_nack = true` e a dar o `s_ack_sem`. Continua com `(void)sent; (void)mid;`.
- `git show e2c2ca1` ("evita duplicados CoAP aguardando fim das retransmissoes do libcoap"): tirou o prazo de 10 s do ciclo de espera (`COAP_ACK_TIMEOUT_MS`) e passou a esperar enquanto houver Wi-Fi. Não toca no handler.
- Código atual, `coap_nack_handler` (l. 470-487): **não compara nem `mid` nem token**. Qualquer NACK de qualquer sessão do contexto limpa o token em voo (l. 481), põe `s_coap_nack` (l. 482) e acorda quem espera (l. 484).

O `e2c2ca1` tirou uma das origens de NACK atrasado (o prazo de 10 s deixava o PDU antigo na fila do libcoap enquanto se enviava o seguinte). Ficam estas **[V pelo código, nenhuma observada]**:

| Origem | Porquê |
|---|---|
| Saída do ciclo por Wi-Fi em baixo ou mudança de URI (l. 722) com o CON ainda na fila do libcoap | O contexto não é destruído numa queda de Wi-Fi (`transport_started` fica `true`). O PDU antigo continua a ser retransmitido; o NACK dele (`TOO_MANY_RETRIES`) cai em cima do envio seguinte, que é abortado e repetido → duplicado |
| Notificações do recurso observável | O handler é do **contexto** (l. 590), não da sessão cliente. O libcoap envia uma notificação em cada `COAP_OBS_MAX_NON` (5, `coap_subscribe_internal.h:38`) como CON; um observador que desapareceu gera um NACK (ou um RST: `coap_net.c:4178-4181`) que é tratado como falha da amostra em voo |
| RST sem PDU associado | O libcoap chama o handler com `sent == NULL` (`coap_net.c:4180` e `4191`) |

### 5.2 Mudança

`coap_nack_handler`, l. 470-487. Guardar o `mid` devolvido pelo `coap_send` (l. 712; hoje só se compara com `COAP_INVALID_MID`).

```c
// dentro do handler, antes de mexer no estado em voo
bool match;

if (session != s_coap_session) {
    return;                                     // NACK de um observador
}
if (sent != NULL) {
    coap_bin_const_t tk = coap_pdu_get_token(sent);
    match = (tk.length == s_inflight_token_len) && (memcmp(tk.s, s_inflight_token, tk.length) == 0);
} else {
    match = (mid == s_inflight_mid);            // RST sem PDU: so ha o mid
}
if (!match) {
    return;                                     // NACK de um envio antigo
}
```

`coap_pdu_get_token` e `coap_pdu_get_mid` existem (`coap_pdu.h:609` e `618`) **[V]**. Os handlers só correm dentro do `coap_io_process`, na tarefa da telemetria, por isso guardar o `mid` depois do `coap_send` não tem corrida.

**Risco:** um NACK verdadeiro que não case (por exemplo o da sessão toda a cair) deixa de acordar a espera. O ciclo da l. 722 só sai com Wi-Fi em baixo ou mudança de URI, por isso precisa de uma saída própria (ver 5.3).

### 5.3 Bloqueio encontrado no mesmo código [V]

`coap_response_handler`, l. 457-460: uma resposta de **erro** (4.xx/5.xx) com o token certo só escreve um aviso. Não dá o semáforo nem limpa o token. O libcoap já tirou o PDU da fila (foi respondido), por isso nunca vem um NACK. O ciclo de `coap_send_and_wait_ack` (l. 722-731) fica a rodar para sempre com o Wi-Fi ligado. Um URI com o caminho errado (4.04) **pára a telemetria** até mudar o URI. Tratar o erro como falha (pôr `s_coap_nack` e dar o semáforo) faz o envio devolver `false` e repetir com o recuo de 2 s (l. 742). Um prazo máximo no ciclo protege dos dois casos.

---

## P6 — Configuração remota pelo canal de telemetria (RF7′)

### 6.1 O que o contrato pede [V] (ADR 0008 pontos 2 a 4, `dashboard/README.md`)

- Pedido em `econode/<node_id>/config/set`: `{"cmd":"<string JSON>","hmac":"<64 hex>"}`. O HMAC-SHA256 é sobre os bytes da string `cmd`, verificado **antes** do parse do `cmd`. O `cmd` tem `counter` (ms desde 1970, mais de 32 bits) e `set` com `sample_period_s`, `wifi_ssid`, `wifi_password`, `telemetry_uri`, `dtls_psk_id`, `dtls_psk`.
- Eco em `econode/<node_id>/config/status`, QoS 0, sem retain: `counter`, `result` (`ok`, `pending`, `reverted`, `err_validation`, `err_busy`, `err_hmac`, `err_replay`), `field` opcional, `config` sem `wifi_password` nem `dtls_psk`. `counter = 0` no arranque, depois de ligar ao broker e quando a config muda por BLE.
- Em CoAP: recurso `config` no servidor do nó, mesmo formato.

**[V] No firmware não existe nada disto**: `grep -i "hmac\|nonce\|counter"` em `components/` e `main/` não devolve nenhuma linha. Só o dashboard (`hmac.js`, `app.js`) está feito.

### 6.2 Peças, por ordem

**(1) HMAC e contador anti-replay.** Chave de 32 bytes e último contador em NVS (ADR 0008 ponto 2).
- API na v6.1 **[V]**: `psa_mac_verify` e `psa_mac_compute` em `components/mbedtls/mbedtls/tf-psa-crypto/include/psa/crypto.h:1452` e `1411`; `nvs_set_u64`/`nvs_get_u64` em `nvs.h:280` e `463`.
- **Atenção:** `mbedtls_md_hmac` ainda está em `tf-psa-crypto/include/mbedtls/md.h:528`, mas dentro de `#if defined(MBEDTLS_DECLARE_PRIVATE_IDENTIFIERS)` (l. 331-532). Na v6.1 (Mbed TLS 4) é API privada: usar a PSA. Os exemplos online com `mbedtls_md_hmac` são do v4/v5.
- Onde vive (módulo `config`, `telemetry` ou um pequeno à parte) é **decisão do grupo**. Como a chave chega à NVS da placa também: **dúvida em aberto** (há logs `s8_hmac_reposto.log` e `s8_hmac_efuse_virtual.log`, não os analisei).
- Risco: o contador grava-se na NVS **antes** de aplicar; se for depois, um corte de energia entre as duas coisas deixa repetir o pedido.

**(2) Subscrição e receção em MQTT.**

| Onde | O quê |
|---|---|
| `mqtt_event_handler`, `MQTT_EVENT_CONNECTED` (l. 229-236) | `esp_mqtt_client_subscribe(...)` de `<topic_base>config/set`. A sessão é limpa por omissão (`disable_clean_session`, `mqtt_client.h:348`), por isso repete-se em **cada** ligação. Na v1.1.0 o nome é uma macro `_Generic` sobre `esp_mqtt_client_subscribe_single` (`mqtt_client.h:497-523`): o tópico tem de ser `char *` ou `const char *` (um array decai, mas atenção ao tipo) **[V]** |
| `mqtt_send_and_wait_ack`, l. 302-313 | A montagem do tópico (com ou sem `/` no fim da base) passa para uma função partilhada pelos três tópicos |
| `mqtt_event_handler`, `case MQTT_EVENT_DATA` novo (hoje cai no `default`, l. 262) | Comparar o tópico (`event->topic` **não** termina em `\0`; usar `topic_len`), recusar mensagens partidas (`total_data_len > data_len`, campos em `mqtt_client.h:217-219`), copiar o payload para um buffer estático, pôr uma flag e `xTaskNotifyGive`. **Não** chamar `config_apply` aqui: corre na tarefa do esp-mqtt com o lock da API tomado, e o `config_apply` grava no cartão |

O payload máximo (SSID 32 + password 63 + URI 128 + PSK 64 + id 32 + JSON + 64 de HMAC) fica por volta dos 600 bytes **[H, contas de cabeça]**, abaixo do buffer de 1024 do esp-mqtt.

**(3) Tratamento na `telemetry_task`.** Um único ponto que serve as flags, chamado depois do `ulTaskNotifyTake` (l. 804) e no início de cada volta do escoamento (l. 830):

```c
static void service_flags(void)                 // so na telemetry_task
{
    if (s_connected_event) {                    // P2
        s_connected_event = false;
        bool was_window = config_window_active();
        config_network_confirmed();
        // eco: was_window ? "ok" com o counter guardado : counter 0
    }
    if (s_cfg_rx_ready) {
        // HMAC -> counter -> parse do cmd -> config_update_t -> config_apply -> eco
    }
    if (s_cfg_changed) {                        // posto no on_config_changed, para QUALQUER parametro
        s_cfg_changed = false;
        uint32_t reverted = config_last_revert();
        // reverted != 0 ? eco "reverted" com o counter guardado : eco com counter 0 (mudou por BLE)
    }
}
```

Resultado do `config_apply` → `result` do eco **[V nos códigos de `config.h:94-104`]**:

| `config_apply` devolve | `result` |
|---|---|
| `ESP_OK` e `config_window_active() == true` | `pending`; guardar o `counter` para o `ok`/`reverted` |
| `ESP_OK` sem janela | `ok` |
| `CONFIG_ERR_NOT_SAVED` | **DECIDIDO (07/12):** `ok` com `"saved": false` no `config/status` (lote 3) |
| `ESP_ERR_INVALID_ARG` | `err_validation`. O `config_apply` não diz **qual** campo falhou, por isso o `field` do contrato fica vazio, a menos que a API do `config` mude |
| `ESP_ERR_INVALID_STATE` | `err_busy` |

Armadilhas:
- As strings do `config_update_t` são `const char *` (`config.h:86-90`): se apontarem para a árvore do cJSON, a árvore só se apaga depois de o `config_apply` voltar.
- Apagar (`memset`) os buffers com a password e a PSK depois de usar; nunca escrever o payload no log (RNF6, RNF6′).
- O `on_config_changed` corre **dentro** do `config_apply`, na própria tarefa da telemetria (`config.c:1142` e `1150`). Marcar as alterações feitas por ela, para não publicar um segundo eco com `counter 0`.
- **Ordem do eco com mudança de URI:** o `pending` tem de sair pelo cliente antigo **antes** de o transporte ser reiniciado (o `on_config_changed` só põe a flag; o reinício acontece mais abaixo, l. 811-816). O `ok` sai depois, pelo transporte novo.
- **`reverted` só com SSID/password:** o `on_config_changed` atual ignora esses parâmetros (l. 196), por isso a telemetria nunca saberia da reversão. O callback passa a pôr a flag para qualquer parâmetro. O `window_expired` grava o `last_revert` antes dos avisos (`config.c:806-811`), por isso quando a tarefa acorda o valor já lá está. Só a telemetria pode chamar `config_last_revert()` (lê e limpa).
- O `reverted` só pode ser publicado depois de voltar a haver ligação pela rede antiga: guardar o eco pendente e publicá-lo quando o transporte ligar.
- A tarefa pode estar presa na espera do PUBACK (l. 340-350) quando o comando chega; só o trata à saída. Com o prazo do P4 isso fica limitado.

**(4) Publicação do `config/status`.** QoS 0, sem retain (é o contrato). Com QoS 1 passava a haver dois `msg_id` em voo e o `MQTT_EVENT_PUBLISHED` do eco entrava na inversão de locks do B2. Campos por `config_get_sample_period_s`, `config_get_ssid`, `config_get_uri`, `config_get_dtls_psk_id` (`config.h:49-60`); nunca `config_get_password` nem `config_get_dtls_psk`.

**(5) Recurso CoAP `config`.**

| Onde | O quê |
|---|---|
| `coap_start_client`, l. 599-610, ao lado do recurso `telemetry` | `coap_resource_init` de `config`, com handler de GET (devolve o mesmo JSON do `config/status`, com o último `counter` e `result`) e de PUT ou POST (recebe `{cmd, hmac}`). `coap_register_request_handler` é a função já usada na l. 603; `coap_get_data` existe (`coap_pdu.h:541`) **[V]** |
| `coap_stop_client`, l. 495-500 | Pôr a NULL o ponteiro do recurso novo, como o do `telemetry` |

Limitações que isto traz, todas **[V]**:
- O servidor CoAP do nó só existe com o URI em `coap://` ou `coaps://` (o contexto é criado em `coap_start_client`). Com `mqtt://` não há recurso `config`. É coerente com "o próprio canal de telemetria".
- **A tarefa dorme sem limite quando não há observadores** (`wait_ticks = portMAX_DELAY`, l. 800-802, do commit `c722d4e`). Nesse estado o `coap_io_process` não corre e um PUT ou um GET que chegue ao nó **só é atendido na amostra seguinte**. Com período de 60 s ou mais o cliente desiste antes. O mesmo vale para o primeiro registo de um observador do `telemetry`. Para o RF7′ por CoAP funcionar é preciso acordar a tarefa quando chegam dados ao socket, ou limitar a espera em modo CoAP. A segunda opção pesa no RNF8 e tem de se justificar face à regra de não consultar a fila (é atender a rede, não é olhar para a fila). **Decisão do grupo.**
- O endpoint é criado com `COAP_PROTO_UDP` (l. 599) mesmo com `coaps://`: o recurso `config` (e o `telemetry` observável) são servidos **sem DTLS**. O HMAC autentica o pedido mas a `wifi_password` e a `dtls_psk` viajam em claro. Em `mqtt://` é igual. Documentar como limitação conhecida.
- O handler corre na tarefa da telemetria, dentro do `coap_io_process`, que pode estar dentro de `coap_send_and_wait_ack` (l. 724). Chamar o `config_apply` aí é possível (é a tarefa certa), mas o `on_config_changed` só pode pôr flags: destruir o contexto CoAP dentro de um handler do próprio contexto não pode acontecer.

**Stack:** a `telemetry_task` tem 8192 bytes (l. 30). Parse do cJSON, HMAC por software e `config_apply` → `save_to_sd` (mais cJSON) passam a correr nela. **[H]** deve caber; medir com `uxTaskGetStackHighWaterMark` depois de um `config/set` completo.

---

## Resumo dos riscos por mudança

| Mudança | Risco principal | Como se vê em placa |
|---|---|---|
| P1 SNTP | Rede sem saída para NTP: `utc` continua vazio | Coluna `utc` do `datalog.csv` |
| P2 confirmação | As alterações de rede por BLE passam a ter janela e SSID pendente | Testes do BLE a repetir |
| P3 fila do cartão | Dependência do `sd_datalog`; ritmo do escoamento limitado pela gravação do cursor; backlog parado até à amostra seguinte quando o cartão volta | K.9; medir registos por segundo |
| P3 `pending` | Ecrã e payload a divergir se o `display.c` não for no mesmo commit | Foto do ecrã contra o payload |
| P4 MQTT | Mexe na correção de corrida do `6610198` | E.8b repetido; broker parado mais de 30 s |
| P5 NACK | Um NACK que não case deixa de acordar a espera: precisa de prazo | Servidor CoAP desligado a meio; URI com caminho errado |
| P6 config remota | Stack da tarefa; segredos em buffers; ordem do eco na mudança de URI; CoAP sem atendimento enquanto a tarefa dorme | `config/set` pelo dashboard nos sete resultados |

---

## Dúvidas em aberto

1. Ordem quando o cartão volta: "RAM primeiro" (o pedido) ou "menor `seq` primeiro" (ordem estrita do RF17)? O ADR 0009 não diz.
2. `pending` do payload: `n` ou `n - 1` (hoje `n - 1`, l. 837)? E o que conta com o cartão fora.
3. Como acordar a telemetria quando o cartão volta com backlog e sem amostra nova (os 4 callbacks do `sd_card` estão ocupados).
4. Servidor NTP na rede da demonstração; e onde vive o SNTP.
5. Quem calcula o `utc` dos registos sem hora do arranque atual (`format_utc` é `static` no `sd_datalog`).
6. `sample_version` no payload vindo do cartão; subir ou não o `TELEMETRY_PAYLOAD_VERSION`.
7. Confirmação da ligação em CoAP: primeira resposta 2.xx, ping, ou fim do handshake DTLS.
8. HMAC: em que módulo fica, e como a chave é posta na NVS da placa.
9. `CONFIG_ERR_NOT_SAVED` e o campo `field` do `err_validation` não têm correspondência direta entre o `config.h` e o contrato do dashboard.
10. CoAP: como atender pedidos ao nó enquanto a tarefa dorme sem observadores (afeta o RF7′ por CoAP e o registo do Observe).
11. Ciclo 28: a causa do atraso do PUBACK fica por provar sem horas de chegada das 10 cópias.
12. O deadlock do B2 e o bloqueio do B1 nunca foram vistos em placa; saem da leitura do código e do esp-mqtt 1.1.0.

## Backlog (não implementar agora)

- **Gravar no cartão, quando ele volta, as amostras tiradas sem cartão.** Hoje essas amostras só existem na fila em RAM da telemetria e nunca chegam ao `datalog.csv`. Ideia: o `sd_datalog` guarda as que não conseguiu escrever e escreve-as ao montar; a telemetria deixa de as enviar pela RAM e passa a recebê-las só pela fila do cartão. Mexe no ADR 0009 (ponto 3) e na ordem de entrega.
- **Estado da configuração ao abrir o dashboard.** O eco de `config/status` não é retido (ADR 0008), por isso o dashboard aberto depois de o nó ligar mostra "--" até ao eco seguinte. Hipótese barata: um pedido com `"set": {}` a servir de "pede o estado".
