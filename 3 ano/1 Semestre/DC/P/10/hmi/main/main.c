/*
 * Guião 10 - Questões 4 a 9: IHM multi-ecrã no TFT ST7735S.
 *
 * Um só ciclo, periódico (LOOP_PERIOD_MS), que:
 *   - lê o botão (Q6+)
 *   - mede a cada MEASURE_PERIOD_MS
 *   - gera uma mensagem de log a cada LOG_PERIOD_MS (Q6+)
 *   - atualiza só o ecrã ativo
 * Só esta task desenha no display, por isso o SPI não precisa de mutex.
 */
#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_mac.h"
#include "app_config.h"
#include "sensor.h"
#include "button.h"
#include "ring.h"
#include "ui.h"

static const char *TAG = "HMI";

static log_ring_t  s_log;
static meas_ring_t s_hist;
static char        s_device_id[24];

static uint32_t now_ms(void)
{
    return (uint32_t)(esp_timer_get_time() / 1000);
}

/*
 * TODO (Q4): identificador do dispositivo para o cabeçalho ("ID:...").
 * Sugestão: derivá-lo do MAC de fábrica (esp_read_mac / esp_efuse_mac_get_default,
 * aula 9). Tem de caber numa linha com tamanho 1, contando com o "ID:".
 */
static void build_device_id(char *buf, size_t len)
{
    snprintf(buf, len, "ID:????");
}

static void enter_screen(screen_t s)
{
    switch (s) {
    case SCREEN_MAIN:  ui_main_enter(s_device_id); break;
    case SCREEN_LOG:   ui_log_enter();             break;
    case SCREEN_GRAPH: ui_graph_enter();           break;
    default: break;
    }
}

/*
 * TODO (Q6/Q7): próximo ecrã. Na Q6 alterna MAIN <-> LOG; a partir da Q7 percorre os três.
 * Usa QUESTAO para decidir quantos ecrãs há.
 */
static screen_t next_screen(screen_t s)
{
    return s;
}

void app_main(void)
{
    st7735_config_t cfg = {
        .mosi_io_num = PIN_MOSI,
        .sclk_io_num = PIN_CLK,
        .cs_io_num   = PIN_CS,
        .dc_io_num   = PIN_DC,
        .rst_io_num  = PIN_RST,
        .bl_io_num   = PIN_BL,
        .host_id     = SPI2_HOST,
    };
    if (st7735_init(&cfg) != ESP_OK) {
        ESP_LOGE(TAG, "Falha na inicializacao do display");
        return;
    }
    if (sensor_init() != ESP_OK) {
        ESP_LOGE(TAG, "Falha na inicializacao do sensor");
    }
    button_init();
    log_ring_init(&s_log);
    meas_ring_init(&s_hist);
    build_device_id(s_device_id, sizeof(s_device_id));

    screen_t screen = SCREEN_MAIN;
    enter_screen(screen);

    measurement_t last = {0};
    uint32_t t_measure = 0, t_log = 0;
    uint32_t log_seq = 0;

    while (1) {
        uint32_t t = now_ms();

        /* ---------- botão (Q6+) ---------- */
        if (QUESTAO >= 6 && button_pressed(t)) {
            screen = next_screen(screen);
            enter_screen(screen);
            /* TODO (Q9): ao entrar no gráfico, mostra logo o histórico (ui_graph_redraw). */
            /* TODO (Q6): ao entrar no log, mostra logo as mensagens (ui_log_update). */
        }

        /* ---------- medição periódica ---------- */
        if (t - t_measure >= MEASURE_PERIOD_MS) {
            t_measure = t;
            if (sensor_read(&last) == ESP_OK) {
                ESP_LOGI(TAG, "T=%.1f C  H=%.0f %%", last.temp_c, last.hum_pct);
                /* TODO (Q9): guardar SEMPRE no histórico, esteja-se em que ecrã for. */
                switch (screen) {
                case SCREEN_MAIN:
                    ui_main_update(&last);
                    break;
                case SCREEN_GRAPH:
                    /* TODO (Q7-Q9): Q7/Q8 -> ui_graph_add_point; Q9 -> ui_graph_redraw. */
                    break;
                default:
                    break;
                }
            } else {
                ESP_LOGW(TAG, "leitura do sensor falhou");
            }
        }

        /* ---------- log simulado (Q6+) ---------- */
        if (QUESTAO >= 6 && t - t_log >= LOG_PERIOD_MS) {
            t_log = t;
            char msg[LOG_MSG_LEN];
            /* TODO (Q6): mensagem simulada curta (cabe numa linha), p. ex. número de
             * sequência + temperatura atual. Depois: push para s_log e, se o ecrã ativo
             * for o de log, ui_log_update. */
            snprintf(msg, sizeof(msg), "#%lu", (unsigned long)log_seq++);
            (void)msg;
        }

        vTaskDelay(pdMS_TO_TICKS(LOOP_PERIOD_MS));
    }
}
