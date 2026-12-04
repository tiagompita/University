/*
 * Ecrãs da IHM. Cada ecrã tem:
 *   *_enter(): desenho completo (fundo, grelha, rótulos), chamado ao entrar no ecrã
 *   *_update(): redesenho parcial, só do que mudou
 */
#pragma once

#include "sensor.h"
#include "ring.h"

typedef enum {
    SCREEN_MAIN = 0,
    SCREEN_LOG,
    SCREEN_GRAPH,
    SCREEN_COUNT
} screen_t;

typedef enum {
    OP_COLD = 0,
    OP_NORMAL,
    OP_ALERT
} op_state_t;

op_state_t classify(float temp_c);

/* Ecrã principal (Q4/Q5) */
void ui_main_enter(const char *device_id);
void ui_main_update(const measurement_t *m);

/* Ecrã de log (Q6) */
void ui_log_enter(void);
void ui_log_update(const log_ring_t *log);

/* Ecrã do gráfico (Q7/Q8: incremental; Q9: redesenho completo a partir do histórico) */
void ui_graph_enter(void);
void ui_graph_add_point(const measurement_t *m);          /* Q7/Q8 */
void ui_graph_redraw(const meas_ring_t *hist);            /* Q9 */
