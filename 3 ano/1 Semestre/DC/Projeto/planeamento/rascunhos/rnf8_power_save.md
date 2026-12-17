# RNF8: experiência `ECONODE_POWER_SAVE` (por aprovar)

Nada disto está aplicado. Tudo fica atrás de uma opção Kconfig, **desligada por omissão**: com ela a `n`, o firmware compila exatamente como hoje (nenhuma linha nova gera código).

APIs e opções confirmadas no ESP-IDF v6.1 instalado (`~/esp/v6.1/esp-idf`), alvo esp32c6. As referências estão no fim.

## Cenário de uso (decisão do Tiago, 08/12)

O nó fica numa casa de máquinas (piscina, fábrica, estufa). Não é preciso ter leituras ao segundo: uma leitura a cada 2,5 a 3 minutos chega, porque nesse intervalo uma subida de temperatura ainda não fez estrago. A poupança de energia pode por isso sacrificar a rapidez de resposta.

O que as medições de hoje dizem sobre este cenário:

| Medição | Média |
|---|---|
| Luz de fundo no máximo | 83,28 mA |
| Luz de fundo no mínimo | 68,44 mA |
| Luz de fundo a zero | 65,56 mA |

- **O custo está em estar ligado, não em cada leitura.** Com a luz apagada e sem enviar nada, o nó gasta 65 mA. Passar o período de 60 s para 180 s, só por si, quase não muda a média.
- **O que o cenário permite é o nó não estar sempre à escuta.** É daí que têm de vir os 40 mA que faltam para os 25 mA do critério.

Por isso a experiência tem duas fases:

- **Fase 1 (este rascunho, para aplicar hoje):** o nó continua ligado ao Wi-Fi, mas o rádio e o processador dormem entre acontecimentos, o anúncio BLE passa a 1 s e a luz de fundo apaga. Mede-se com o período a 60 s (comparável com a referência) e, como medição extra, a 180 s.
- **Fase 2 (não está neste rascunho):** desligar o Wi-Fi entre leituras: o nó liga-se, entrega o que tem na fila e desliga-se. Custos: o `config/set` e o `/config` só respondem no momento de cada leitura; o Observe do CoAP deixa de fazer sentido; cada leitura paga uma ligação nova ao Wi-Fi e ao servidor; mexe no `wifi_manager` (do Dinis) e na máquina de estados da telemetria. O BLE continua sempre disponível. Só vale a pena se a fase 1 não chegar ao critério, e não cabe com segurança num dia.

**Aviso sobre a comparação do RNF8:** a referência v1 foi medida com o período a 60 s. Uma v2 medida a 180 s não é a mesma comparação; se for esse o número a apresentar, tem de ir com o período ao lado.

## O que a opção faz

| | Hoje | Com `ECONODE_POWER_SAVE=y` |
|---|---|---|
| CPU | 160 MHz sempre | DFS 160/40 MHz e light sleep automático (tickless) |
| Wi-Fi | modem sleep mínimo (omissão do IDF) | modem sleep máximo, `listen_interval` 10 (~1 s) |
| BLE | anúncio a cada 30 a 60 ms; o controlador nunca dorme | anúncio a cada 1 s; o controlador dorme entre anúncios |
| Luz de fundo | sempre acesa, pelo potenciómetro | acesa 30 s depois do arranque e de cada toque no BOOT; depois apaga |
| Botão BOOT | por interrupção | por interrupção e por leitura do pino de 100 em 100 ms |

**Janela da luz de fundo proposta: 30 s**, igual ao tempo que o ecrã já usa para voltar à página 1. Acorda com um toque no BOOT (esse toque só acende, não muda de página) e sempre que a passkey do emparelhamento aparece.

## O que o light sleep mexe no que já existe

| Zona | O que acontece | O que o rascunho faz |
|---|---|---|
| Pinos (todos) | No C6, o tickless liga sozinho o isolamento dos GPIO durante o sono: ficam em alta impedância, sem pull-ups. Afeta RST/CS/DC do TFT, CS do cartão, SPI, I2C, dados do LED e o BOOT | `gpio_sleep_sel_dis()` em cada pino usado, no `main.c` |
| LEDC da luz de fundo | Já está preparado desde 03/12: `LEDC_USE_RC_FAST_CLK` e `LEDC_SLEEP_MODE_KEEP_ALIVE`. O PWM continua no sono | Nada |
| Tarefa do brilho (100 ms) | Não impede o sono, mas limita cada período de sono a menos de 100 ms | Passa a ler também o BOOT; com a luz apagada não lê o potenciómetro |
| Tarefa do LED (50 ms) | Limita cada período de sono a menos de 50 ms. O RMT só segura o CPU durante o refresh | Nada nesta experiência (é o primeiro candidato se a média não chegar) |
| SPI (TFT e cartão) | O driver segura o relógio sozinho durante cada transação | Nada |
| I2C do DHT20 | O driver impede o light sleep só durante a transação | Nada |
| Message Buffer, `xTaskDelayUntil`, notificações | Os ticks dormidos são repostos ao acordar: acordam a horas | Nada |
| CoAP (acordar de 1 s) | Continua a funcionar; com observadores (100 ms) dorme pouco | Nada |
| Botão BOOT | Em light sleep não há interrupções de GPIO: um toque que comece e acabe durante o sono perde-se | Leitura do pino de 100 em 100 ms na tarefa do brilho |
| Consola (UART0) | A saída suspende no sono e retoma ao acordar. Pela USB-Serial/JTAG a ligação pode cair e não voltar sem tirar o cabo | Nada; os testes com log fazem-se pela UART, como hoje |
| `FREERTOS_HZ` | Fica a 100: só dorme com pelo menos 30 ms livres. A documentação recomenda 1000 | Nada (mudar o tick mexia em todo o firmware) |

## Riscos que não consigo afastar sem medir

- Com tarefas a 50 e 100 ms e o tick a 100 Hz, o nó pode dormir pouco. A maior poupança deve vir da luz de fundo, do Wi-Fi e do anúncio BLE, não do light sleep.
- O `listen_interval` de 10 atrasa o que chega ao nó até ~1 s (`config/set`, pedidos ao `/config`). O PUBACK não deve atrasar: depois de enviar, o rádio fica acordado pelo menos 50 ms.
- BLE com o relógio principal (sem cristal de 32 kHz): o exemplo do IDF dá ~3,3 mA em sono para o C6; a ligação e a escrita de configuração têm de ser testadas.
- A LED WS2812 com a linha de dados isolada no sono: o `gpio_sleep_sel_dis` deve resolver, mas só a placa o confirma.

---

## 1. `components/config/Kconfig`

### NOVO, depois do `endmenu` de "EcoNode: testes"

```
menu "EcoNode: energia"

    config ECONODE_POWER_SAVE
        bool "Poupanca de energia (RNF8)"
        default n
        select PM_ENABLE
        select FREERTOS_USE_TICKLESS_IDLE
        select BT_LE_SLEEP_ENABLE
        select ESP_PHY_MAC_BB_PD
        help
            Light sleep automatico com DFS, Wi-Fi em modem sleep maximo, anuncio BLE a
            cada 1 s e luz de fundo do ecra apagada 30 s depois do ultimo toque no BOOT.
            Desligada, o firmware fica igual: nenhuma destas alteracoes gera codigo.

endmenu
```

O `select` é o que liga as quatro opções do IDF: sem `BT_LE_SLEEP_ENABLE` o BLE impede o light sleep, e com ela o C6 exige `ESP_PHY_MAC_BB_PD` (senão o build dá erro).

## 2. `main/CMakeLists.txt`

### SUBSTITUI a lista `REQUIRES` (acrescenta dois componentes)

```cmake
idf_component_register(SRCS "main.c"
                       INCLUDE_DIRS "."
                       REQUIRES sample_bus sensor spi_bus sd_card sd_datalog sd_oplog config display
                                system_status ble_service nvs_flash telemetry wifi_manager led
                                esp_pm esp_driver_gpio)
```

## 3. `main/main.c`

### NOVO, nos includes

```c
#if CONFIG_ECONODE_POWER_SAVE
#include "esp_pm.h"
#include "driver/gpio.h"
#endif
```

### NOVO, antes do `app_main()`

```c
#if CONFIG_ECONODE_POWER_SAVE
/*
	pinos que tem de manter o nivel durante o light sleep: no C6 o tickless isola todos
	os GPIO no sono (alta impedancia, sem pull-ups). Sem isto o CS do cartao e o do TFT
	ficavam a flutuar e o LED perdia a linha de dados.
	3 potenciometro, 6/7 I2C, 8 LED, 9 BOOT, 10 RST do TFT, 18 CS do cartao,
	19/20/21 SPI, 22 CS do TFT, 23 DC do TFT. O 11 (luz de fundo) e do LEDC.
*/
static const gpio_num_t POWER_SAVE_PINS[] = { 3, 6, 7, 8, 9, 10, 18, 19, 20, 21, 22, 23 };

// antes do Wi-Fi e do BLE: o controlador BLE exige que o CPU esteja na frequencia maxima declarada aqui
static void power_save_start(void) {
    esp_pm_config_t pm = {
        .max_freq_mhz = CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ,
        .min_freq_mhz = 40,
        .light_sleep_enable = true,
    };
    esp_err_t err = esp_pm_configure(&pm);

    if (err != ESP_OK) {
        ESP_LOGW(TAG, "poupanca de energia nao ativada: %s", esp_err_to_name(err));
        sd_oplog_log(OPLOG_WARN, TAG, "poupanca de energia nao ativada: %s", esp_err_to_name(err));
    }
}

// depois de todos os init: cada modulo ja configurou os seus pinos
static void power_save_keep_pins(void) {
    for (size_t i = 0; i < sizeof(POWER_SAVE_PINS) / sizeof(POWER_SAVE_PINS[0]); i++) {
        (void)gpio_sleep_sel_dis(POWER_SAVE_PINS[i]);
    }
}
#endif
```

### NOVO no `app_main()`, antes de `err = wifi_manager_init();`

```c
#if CONFIG_ECONODE_POWER_SAVE
    power_save_start();
#endif
```

### NOVO no `app_main()`, antes do comentário `// ultimo: todos os callbacks do sd_card ja estao registados`

```c
#if CONFIG_ECONODE_POWER_SAVE
    power_save_keep_pins();
#endif
```

## 4. `components/display/display.c`

### NOVO nos defines do brilho, depois de `BRIGHT_LEDC_CHANNEL`

```c
#if CONFIG_ECONODE_POWER_SAVE
// luz de fundo acesa este tempo depois do arranque e de cada toque no BOOT
#define BACKLIGHT_ON_MS         30000
#endif
```

### NOVO nas variáveis, junto de `passkey_wanted`

```c
#if CONFIG_ECONODE_POWER_SAVE
// ultimo instante em que alguem pediu luz (arranque, toque, passkey); escrito pela tarefa do ecra
static atomic_uint_fast32_t backlight_wake_tick;
// a luz esta acesa; escrito pela tarefa do brilho
static atomic_bool          backlight_lit = true;
#endif
```

### NOVO, depois de `backlight_apply()`

```c
#if CONFIG_ECONODE_POWER_SAVE
// apaga a luz de fundo; o applied fica fora do alcance para o proximo valor voltar a ser aplicado
static void backlight_off(void) {
    if (ledc_set_duty_and_update(BRIGHT_LEDC_MODE, BRIGHT_LEDC_CHANNEL, 0, 0) == ESP_OK) {
        bright.applied = -BRIGHT_RAW_SPAN;
    }
}

// a luz deve estar acesa: dentro da janela depois de um toque, ou com a passkey no ecra
static bool backlight_wanted(void) {
    TickType_t since = xTaskGetTickCount() - (TickType_t)atomic_load(&backlight_wake_tick);

    return atomic_load(&passkey_wanted) || (since < pdMS_TO_TICKS(BACKLIGHT_ON_MS));
}
#endif
```

### NOVO nas variáveis locais da `brightness_task()`, depois de `int32_t    target = 0;`

```c
#if CONFIG_ECONODE_POWER_SAVE
    int        boot_level = 1;
    int        boot_last_level = 1;
#endif
```

### SUBSTITUI o corpo do `while (1)` da `brightness_task()`

```c
    while (1) {
        xTaskDelayUntil(&last_wake, pdMS_TO_TICKS(BRIGHT_PERIOD_MS));

#if CONFIG_ECONODE_POWER_SAVE
        /*
        	em light sleep nao ha interrupcoes de GPIO: um toque dado durante o sono
        	perdia-se. Aqui ve-se o nivel do pino e acorda-se a tarefa do ecra, que
        	faz o debounce como sempre.
        */
        boot_level = gpio_get_level((gpio_num_t)PIN_BOOT);
        // em baixo, ou acabou de mudar: a tarefa do ecra tem de ver o premir e o largar
        if (((boot_level == 0) || (boot_level != boot_last_level)) && (display_task_handle != NULL)) {
            xTaskNotifyGive(display_task_handle);
        }
        boot_last_level = boot_level;

        if (!backlight_wanted()) {
            if (atomic_load(&backlight_lit)) {
                backlight_off();
                atomic_store(&backlight_lit, false);
            }
            continue;
        }
        atomic_store(&backlight_lit, true);
#endif

        if (!pot_read(&raw)) {
            continue;
        }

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
    }
```

O bloco `#if` é a única coisa nova; o resto do ciclo é o que lá está.

### SUBSTITUI, na `display_task()`, o bloco do `ulTaskNotifyTake`

```c
        if (ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(DISPLAY_POLL_MS)) > 0) {
            if (boot_read_tap(&btn) && !passkey_drawn) {
#if CONFIG_ECONODE_POWER_SAVE
                // com a luz apagada o toque so a acende; so o toque seguinte muda de pagina
                bool was_lit = atomic_load(&backlight_lit);

                atomic_store(&backlight_wake_tick, (uint_fast32_t)xTaskGetTickCount());
                if (was_lit) {
                    page_show(page_next(current_page), &sample, have_sample);
                }
#else
                page_show(page_next(current_page), &sample, have_sample);
#endif
            }
        }
```

A tarefa do brilho notifica a do ecrã enquanto o botão está em baixo; o `boot_read_tap` já deita fora as notificações repetidas e só devolve `true` ao largar.

### NOVO na `display_init()`, antes de criar a tarefa do brilho

```c
#if CONFIG_ECONODE_POWER_SAVE
    atomic_store(&backlight_wake_tick, (uint_fast32_t)xTaskGetTickCount());
#endif
```

## 5. `components/wifi_manager/wifi_manager.c` (do Dinis: 2 sítios, 6 linhas)

### NOVO em `wifi_apply_config_and_connect()`, antes de `esp_err_t err = esp_wifi_set_config(WIFI_IF_STA, &wifi_cfg);`

```c
#if CONFIG_ECONODE_POWER_SAVE
    // em modem sleep maximo o radio so acorda de 10 em 10 beacons (~1 s)
    wifi_cfg.sta.listen_interval = 10;
#endif
```

### NOVO em `wifi_manager_init()`, antes de `return esp_wifi_start();`

```c
#if CONFIG_ECONODE_POWER_SAVE
    (void)esp_wifi_set_ps(WIFI_PS_MAX_MODEM);
#endif
```

## 6. `components/ble_service/ble_service.c` (do Dinis: 1 sítio, 5 linhas)

### NOVO, depois de `adv_params.disc_mode = BLE_GAP_DISC_MODE_GEN;`

```c
#if CONFIG_ECONODE_POWER_SAVE
    // um anuncio por segundo em vez de 30 a 60 ms: o controlador dorme entre anuncios
    adv_params.itvl_min = BLE_GAP_ADV_ITVL_MS(1000);
    adv_params.itvl_max = BLE_GAP_ADV_ITVL_MS(1000);
#endif
```

## 7. `sdkconfig.power` (ficheiro novo na raiz do repo, só para a experiência)

```
# Experiencia do RNF8: firmware com a poupanca de energia ligada.
# idf.py -B <pasta nova> -D SDKCONFIG=<pasta nova>/sdkconfig -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.power" build
CONFIG_ECONODE_POWER_SAVE=y
```

Compila-se numa pasta de build à parte, com um `sdkconfig` próprio, para o `sdkconfig` do repo não mudar. Se a experiência passar os critérios, a linha `CONFIG_ECONODE_POWER_SAVE=y` passa para o `sdkconfig.defaults` e este ficheiro sai.

---

## O que fica igual

Tudo o resto: `telemetry.c`, `config.c`, `sd_card`, `sd_datalog`, `sd_oplog`, `sensor`, `sample_bus`, `led.c`, `system_status`, o `boot_isr()`, o `boot_read_tap()`, o `backlight_apply()`, o `raw_to_duty()` e a configuração do LEDC. Com a opção desligada, o binário é o de hoje.

## Commits previstos

Um só, de código: `config, main, display, wifi_manager, ble_service: opcao ECONODE_POWER_SAVE (RNF8), desligada por omissao`, compilado de raiz **duas vezes**: com a opção desligada (o que vai no repo) e com o `sdkconfig.power`.

## Medição e critérios

- 2 min de aquecimento e 10 min de medição, `mqtt://`, período 60 s, potenciómetro no máximo, BLE a anunciar, cartão. A luz de fundo apaga 30 s depois do arranque, por isso fica apagada durante toda a medição.
- Fica ligada na entrega só se: média ≤ ~25 mA **e** o teste funcional passar (PUBACK, gravação no cartão, TFT a atualizar, brilho a responder, ligação BLE e escrita de configuração, BOOT a mudar de página, sem reset nem brownout no oplog).

**Atenção à comparação com a referência:** a v1 foi medida com a luz de fundo sempre acesa. Com esta opção a luz está apagada quase todo o tempo, e isso tem de ficar dito ao lado do número.

## Referências (ESP-IDF v6.1)

- `esp_pm_config_t` e `esp_pm_configure`: `components/esp_pm/include/esp_pm.h:22-26, 70`. Frequências válidas no C6: `components/esp_hw_support/port/esp32c6/rtc_clk.c:219-262`.
- O BLE exige o CPU na frequência máxima declarada: `components/bt/controller/esp32c6/bt.c:763`. Sem `BT_LE_SLEEP_ENABLE` segura um PM lock: `bt.c:866, 1285-1286`. Com ela exige `ESP_PHY_MAC_BB_PD`: `bt.c:871-874`.
- Isolamento dos GPIO com tickless no C6: `components/esp_pm/Kconfig:81-90`, `components/esp_hw_support/Kconfig:143-146`, `sleep_gpio.c:123-193`. `gpio_sleep_sel_dis`: `components/esp_driver_gpio/include/driver/gpio.h:538`.
- `esp_wifi_set_ps` e modos: `components/esp_wifi/include/esp_wifi.h:696-704`, `esp_wifi_types_generic.h:385-387`; `listen_interval`: `esp_wifi_types_generic.h:570`; exemplo: `examples/wifi/power_save/main/power_save.c:86-104`.
- Intervalo de anúncio: `ble_gap.h:47, 261-287`.
- LEDC em light sleep: `docs/en/api-reference/peripherals/ledc.rst:170-187, 374-380`.
- Sem interrupções de GPIO em light sleep: `docs/en/api-reference/system/power_management.rst:49`.
- Exemplo BLE com light sleep no C6: `examples/bluetooth/nimble/power_save/` (`sdkconfig.40m.esp32c6`).
