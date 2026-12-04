#include "ui.h"
#include "app_config.h"
#include "graphics.h"

/*
 * Área do gráfico. Deixa margem à esquerda (eixo T) e, a partir da Q8,
 * à direita (eixo H), para as etiquetas dos eixos.
 *
 *   T(C)                              H(%)
 *    40 |                          | 100
 *       |   .--.__                 |
 *       |  /      `---             |
 *    10 +--------------------------+ 0
 *       0                         t(s)
 */
#define GX0  0    /* TODO: x da origem (canto inferior esquerdo da área útil) */
#define GY0  0    /* TODO: y da origem */
#define GW   0    /* TODO: largura útil em píxeis -> é o N da Q9 */
#define GH   0    /* TODO: altura útil em píxeis */

#define T_MIN 10.0f
#define T_MAX 40.0f
#define H_MIN 0.0f
#define H_MAX 100.0f

#define COLOR_AXIS  ST7735_WHITE
#define COLOR_TEMP  ST7735_RED
#define COLOR_HUM   ST7735_CYAN

static uint16_t s_x;          /* próxima coluna (Q7/Q8) */
static bool     s_has_prev;
static uint16_t s_prev_ty, s_prev_hy;

/*
 * TODO (Q7): mapear um valor físico para uma linha do ecrã.
 *   float    frac = (v - vmin) / (vmax - vmin)     // 0..1
 *   saturar frac a [0, 1]
 *   uint16_t y    = GY0 - frac * (GH - 1)         // y cresce para BAIXO no ecrã
 */
static uint16_t value_to_y(float v, float vmin, float vmax)
{
    (void)v; (void)vmin; (void)vmax;
    return GY0;
}

static void draw_axes(void)
{
    /* TODO (Q7): eixos com draw_hline/draw_vline, etiquetas de min/máx e unidades.
     * TODO (Q8): segundo eixo das ordenadas à direita para a humidade, com a cor COLOR_HUM. */
}

void ui_graph_enter(void)
{
    st7735_fill_screen(COLOR_BG);
    draw_axes();
    s_x = 0;              /* t = 0 é o instante em que entras no ecrã */
    s_has_prev = false;
}

/*
 * TODO (Q7/Q8): acrescentar um ponto, 1 coluna por medição.
 *   se s_x >= GW: o que fazes? (a Q7 não diz; a Q9 resolve com a janela deslizante)
 *   uint16_t ty = value_to_y(m->temp_c, T_MIN, T_MAX)
 *   se s_has_prev: draw_line(GX0+s_x-1, s_prev_ty, GX0+s_x, ty, COLOR_TEMP)
 *   senão: draw_pixel(...)
 *   (Q8) o mesmo para a humidade com H_MIN/H_MAX e COLOR_HUM
 *   guardar prev, s_x++
 */
void ui_graph_add_point(const measurement_t *m)
{
    (void)m; (void)value_to_y;
    (void)s_prev_ty; (void)s_prev_hy;
}

/*
 * TODO (Q9): redesenho completo dos N = GW pontos mais recentes.
 *   limpar só a área útil (não o ecrã todo) -> draw_filled_rect com COLOR_BG
 *   size_t n = min(GW, hist->count)
 *   para i em 0..n-1: meas_ring_get_recent(hist, GW, i, &m) e ligar ao ponto anterior
 *   redesenhar os eixos, se a área limpa lhes tocar
 */
void ui_graph_redraw(const meas_ring_t *hist)
{
    (void)hist;
}
