/*
 * Guião 10 - Questões 4 a 9: configuração comum da IHM.
 *
 * O projeto cresce por etapas. Muda QUESTAO à medida que avanças:
 *   4 -> ecrã principal com valores aleatórios
 *   5 -> ecrã principal com o DHT20
 *   6 -> + ecrã de log e botão BOOT
 *   7 -> + ecrã do gráfico (temperatura, a partir de t = 0)
 *   8 -> + humidade no mesmo gráfico, 2.º eixo
 *   9 -> gráfico com os últimos N pontos, medições guardadas sempre
 */
#pragma once

#include <stdint.h>
#include "st7735.h"

#define QUESTAO 4

/* ---------- Pinos (Tabela 2 do guião) ---------- */
#define PIN_MOSI 19
#define PIN_CLK  21
#define PIN_CS   22
#define PIN_DC   2
#define PIN_RST  3
#define PIN_BL   15

#define PIN_I2C_SDA 6
#define PIN_I2C_SCL 7
#define DHT20_ADDR  0x38

#define PIN_BUTTON  9     /* botão BOOT */

/* ---------- Tempos ---------- */
#define LOOP_PERIOD_MS     20     /* período do ciclo principal */
#define MEASURE_PERIOD_MS  1000
#define LOG_PERIOD_MS      2000
#define DEBOUNCE_MS        0      /* TODO (Q6): escolhe e justifica no respostas.md */

/* ---------- Fonte (Questão 2) ---------- */
/* TODO (Q2): dimensões de uma célula de carácter com tamanho 1, incluindo o
 * espaço entre caracteres. Tira-as de draw_char()/draw_string() em graphics.c. */
#define CHAR_W 0
#define CHAR_H 0

/* ---------- Cores da IHM (Figuras 2 a 4) ---------- */
#define COLOR_BG      ST7735_RGB565(20, 30, 90)   /* azul escuro do fundo; ajusta a gosto */
#define COLOR_ID      ST7735_CYAN
#define COLOR_HEADER  ST7735_WHITE
#define COLOR_GRID    ST7735_WHITE
#define COLOR_LABEL   ST7735_GREEN
#define COLOR_VALUE   ST7735_YELLOW
/* TODO (Q4): cor de cada estado, como nas figuras */
#define COLOR_NORMAL  ST7735_WHITE
#define COLOR_COLD    ST7735_WHITE
#define COLOR_ALERT   ST7735_WHITE

/* ---------- Limiares (enunciado da Q4) ---------- */
#define TEMP_COLD_C   22.0f
#define TEMP_ALERT_C  30.0f

/* ---------- Capacidades ---------- */
#define LOG_CAPACITY     16   /* > 5, exigido na Q6 */
#define LOG_VISIBLE       5
#define LOG_MSG_LEN      32   /* TODO (Q6): ajusta ao nº de caracteres por linha (Q2) + 1 */
#define MEAS_CAPACITY   160   /* TODO (Q9): >= N pontos que cabem na largura do gráfico */
