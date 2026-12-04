/*
 * Buffers circulares (Q6: mensagens de log; Q9: medições).
 * Quando estão cheios, o elemento mais antigo é substituído.
 */
#pragma once

#include <stddef.h>
#include <stdbool.h>
#include "app_config.h"
#include "sensor.h"

typedef struct {
    char   msg[LOG_CAPACITY][LOG_MSG_LEN];
    size_t head;    /* posição onde entra o próximo elemento */
    size_t count;   /* nº de elementos válidos (<= LOG_CAPACITY) */
} log_ring_t;

typedef struct {
    measurement_t m[MEAS_CAPACITY];
    size_t head;
    size_t count;
} meas_ring_t;

void        log_ring_init(log_ring_t *r);
void        log_ring_push(log_ring_t *r, const char *msg);
/* i = 0 é a mensagem mais antiga das últimas n; devolve NULL se i >= n ou não existir */
const char *log_ring_get_recent(const log_ring_t *r, size_t n, size_t i);

void meas_ring_init(meas_ring_t *r);
void meas_ring_push(meas_ring_t *r, measurement_t m);
/* mesma convenção que log_ring_get_recent; devolve false se não existir */
bool meas_ring_get_recent(const meas_ring_t *r, size_t n, size_t i, measurement_t *out);
