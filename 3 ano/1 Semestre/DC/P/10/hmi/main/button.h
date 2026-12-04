/*
 * Botão BOOT (GPIO 9), ativo a LOW. Lido por polling no ciclo principal.
 */
#pragma once

#include <stdbool.h>
#include <stdint.h>

void button_init(void);

/* Devolve true uma única vez por cada pressão, já com o bounce filtrado. */
bool button_pressed(uint32_t now_ms);
