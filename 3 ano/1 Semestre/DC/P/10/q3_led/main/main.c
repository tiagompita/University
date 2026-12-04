/*
 * Guião 10 - Questão 3: "LED RGB" emulado no TFT
 * Círculo preenchido, raio fixo, centrado no ecrã, a alternar
 * ok (verde) -> error (vermelho) -> fault (amarelo) a cada segundo.
 *
 * Campos a preencher: procura por TODO.
 */
#include <stdint.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "st7735.h"
#include "graphics.h"

#define PIN_MOSI 19
#define PIN_CLK  21
#define PIN_CS   22
#define PIN_DC   2
#define PIN_RST  3
#define PIN_BL   15

#define LED_RADIUS 25

static const char *TAG = "Q3_LED";

typedef enum {
    STATE_OK = 0,
    STATE_ERROR,
    STATE_FAULT,
    STATE_COUNT
} op_state_t;

/*
 * TODO (Q3): cores em RGB565, escritas por ti em hexadecimal.
 * Não uses as macros ST7735_* nem ST7735_RGB565(): o objetivo é perceberes
 * quais bits ficam a 1 em cada canal (R: 15..11, G: 10..5, B: 4..0).
 * Pergunta-guia: o amarelo é a soma aditiva de que dois canais?
 */
#define COLOR_OK    0x0000  /* TODO: verde    */
#define COLOR_ERROR 0x0000  /* TODO: vermelho */
#define COLOR_FAULT 0x0000  /* TODO: amarelo  */

static const char *state_name[STATE_COUNT] = { "ok", "error", "fault" };

/* TODO (Q3): devolve a cor correspondente a cada estado. */
static uint16_t state_color(op_state_t s)
{
    (void)s;
    return ST7735_BLACK;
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
    st7735_fill_screen(ST7735_BLACK);

    /* TODO (Q3): centro do ecrã. Usa st7735_get_width()/get_height() em vez de 160/80. */
    uint16_t cx = 0;
    uint16_t cy = 0;

    op_state_t state = STATE_OK;

    while (1) {
        ESP_LOGI(TAG, "estado: %s", state_name[state]);

        /* TODO (Q3): desenhar o círculo preenchido com a cor do estado.
         * Pergunta-guia: é preciso apagar o ecrã antes de cada troca? Porquê? */
        (void)cx; (void)cy; (void)state_color;

        /* TODO (Q3): avançar para o estado seguinte, voltando a STATE_OK depois de STATE_FAULT. */

        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
