#include "ui.h"
#include "app_config.h"
#include <stdio.h>
#include <string.h>
#include "graphics.h"

/*
 * Layout das Figuras 2 a 4 (160 x 80, tamanho de letra 1):
 *
 *   +----------------------------------------+
 *   |          ID:xxx xxx xxx xxx            |  <- linha 0 (cabeçalho, ciano)
 *   | SENSOR            | VALUE              |  <- linha 1 (branco)
 *   |-------------------+--------------------|  <- linha horizontal
 *   | TEMP              | 25.2 C             |
 *   | HUMD              | 56 %               |
 *   | STAT              | NORMAL             |  <- cor depende do estado
 *   +----------------------------------------+
 *
 * TODO (Q4): fixa as coordenadas. Usa CHAR_W/CHAR_H (Q2) para calcular, não números mágicos.
 */
#define COL_LABEL_X  0
#define COL_VALUE_X  0
#define DIVIDER_X    0
#define ROW_ID_Y     0
#define ROW_HDR_Y    0
#define ROW_TEMP_Y   0
#define ROW_HUM_Y    0
#define ROW_STAT_Y   0

/* Valores mostrados da última vez; servem para decidir o que redesenhar. */
static char       s_last_temp[12];
static char       s_last_hum[12];
static op_state_t s_last_state;
static bool       s_first;

/* TODO (Q4): COLD abaixo de 22, ALERT acima de 30, NORMAL no resto.
 * Atenção às fronteiras: 22.0 e 30.0 são o quê? */
op_state_t classify(float temp_c)
{
    (void)temp_c;
    return OP_NORMAL;
}

void ui_main_enter(const char *device_id)
{
    st7735_fill_screen(COLOR_BG);

    /* TODO (Q4): desenhar a parte estática: ID centrado, cabeçalho SENSOR/VALUE,
     * linha horizontal, divisor vertical e os rótulos TEMP/HUMD/STAT.
     * Funções úteis: draw_string, draw_hline, draw_vline (graphics.h). */
    (void)device_id;

    /* Obriga o próximo update a escrever todos os valores. */
    s_last_temp[0] = '\0';
    s_last_hum[0] = '\0';
    s_first = true;
}

/*
 * TODO (Q4): redesenho parcial.
 *   char txt[12] = snprintf("%.1f C", temp)   // sem o símbolo de grau: a fonte só tem ASCII 32..126
 *   se txt != s_last_temp:
 *       apagar a zona do valor antigo (retângulo com COLOR_BG) OU desenhar com bg = COLOR_BG
 *       e preencher com espaços até à largura máxima do campo
 *       desenhar txt; guardar em s_last_temp
 *   repetir para a humidade
 *   op_state_t st = classify(temp)
 *   se s_first ou st != s_last_state: redesenhar STAT com a cor do estado
 *
 * Pergunta-guia: "ALERT!" tem mais letras que "COLD". O que acontece ao "!" e ao
 * resto se só escreveres a palavra nova por cima?
 */
void ui_main_update(const measurement_t *m)
{
    (void)m;
    (void)s_last_state;
    s_first = false;
}
