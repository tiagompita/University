/*
 * Fonte das medições: aleatória (Q4) ou DHT20 por I2C (Q5 em diante).
 */
#pragma once

#include <stdbool.h>
#include "esp_err.h"

typedef struct {
    float temp_c;
    float hum_pct;
} measurement_t;

esp_err_t sensor_init(void);
esp_err_t sensor_read(measurement_t *out);
