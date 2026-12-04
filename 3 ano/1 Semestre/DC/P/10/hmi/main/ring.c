#include "ring.h"
#include <string.h>

/*
 * TODO (Q6 e Q9): implementar os dois buffers circulares.
 *
 * push: copiar para a posição head, avançar head com aritmética modular,
 *       count cresce até à capacidade e depois fica fixo.
 *
 * get_recent(n, i): com k = min(n, count), o elemento i (0 = o mais antigo dos k) está em
 *       idx = (head - k + i) mod CAPACIDADE
 *   Cuidado: head e k são size_t (sem sinal). Como evitas o underflow em head - k?
 *
 * Para as strings, usa uma cópia limitada que garanta o '\0' final
 * (p. ex. snprintf com "%s"). Porque não strcpy?
 */

void log_ring_init(log_ring_t *r)
{
    memset(r, 0, sizeof(*r));
}

void log_ring_push(log_ring_t *r, const char *msg)
{
    (void)r; (void)msg;
}

const char *log_ring_get_recent(const log_ring_t *r, size_t n, size_t i)
{
    (void)r; (void)n; (void)i;
    return NULL;
}

void meas_ring_init(meas_ring_t *r)
{
    memset(r, 0, sizeof(*r));
}

void meas_ring_push(meas_ring_t *r, measurement_t m)
{
    (void)r; (void)m;
}

bool meas_ring_get_recent(const meas_ring_t *r, size_t n, size_t i, measurement_t *out)
{
    (void)r; (void)n; (void)i; (void)out;
    return false;
}
