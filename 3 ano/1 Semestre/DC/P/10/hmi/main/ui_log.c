#include "ui.h"
#include "app_config.h"
#include "graphics.h"

#define LOG_TITLE_Y  0
#define LOG_FIRST_Y  0   /* TODO (Q6): y da primeira linha de log */
#define LOG_LINE_H   0   /* TODO (Q6): altura de cada linha (CHAR_H + espaçamento) */

void ui_log_enter(void)
{
    st7735_fill_screen(COLOR_BG);
    /* TODO (Q6): título do ecrã (p. ex. "LOG") e uma linha separadora. */
}

/*
 * TODO (Q6): mostrar as LOG_VISIBLE mensagens mais recentes, uma por linha.
 *   para i em 0..LOG_VISIBLE-1:
 *       const char *s = log_ring_get_recent(log, LOG_VISIBLE, i)
 *       se s == NULL: limpar a linha
 *       senão: desenhar s com bg = COLOR_BG e limpar o resto da linha
 *
 * Pergunta-guia: quando chega uma mensagem nova, TODAS as linhas mudam de posição.
 * Aqui o redesenho parcial ainda compensa? Como evitas o piscar?
 */
void ui_log_update(const log_ring_t *log)
{
    (void)log;
}
