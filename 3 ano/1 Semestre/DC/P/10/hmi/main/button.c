#include "button.h"
#include "app_config.h"
#include "driver/gpio.h"

void button_init(void)
{
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << PIN_BUTTON,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&io);
}

/*
 * TODO (Q6): deteção de flanco + debounce. Pseudocódigo tipado:
 *
 *   static int      last_level      // nível lido na chamada anterior (começa a 1, solto)
 *   static uint32_t last_accept_ms  // instante da última pressão aceite
 *
 *   int  level = gpio_get_level(PIN_BUTTON)
 *   bool edge  = <flanco de pressão: que transição de nível é?>
 *   last_level = level
 *   se edge e (now_ms - last_accept_ms) >= DEBOUNCE_MS:
 *       last_accept_ms = now_ms
 *       devolver true
 *   devolver false
 *
 * Pergunta-guia: porque é que detetar o NÍVEL (em vez do flanco) mudaria de
 * ecrã a cada 20 ms enquanto manténs o dedo no botão?
 */
bool button_pressed(uint32_t now_ms)
{
    (void)now_ms;
    return false;
}
