#include "sensor.h"
#include "app_config.h"
#include "esp_log.h"
#include "esp_random.h"
#include "driver/i2c_master.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "SENSOR";

#if QUESTAO >= 5
static i2c_master_bus_handle_t s_bus;
static i2c_master_dev_handle_t s_dev;
#endif

esp_err_t sensor_init(void)
{
#if QUESTAO >= 5
    i2c_master_bus_config_t bus_cfg = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = PIN_I2C_SDA,
        .scl_io_num = PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = false,   /* há pull-ups externos de 4,7 kOhm */
    };
    esp_err_t err = i2c_new_master_bus(&bus_cfg, &s_bus);
    if (err != ESP_OK) return err;

    i2c_device_config_t dev_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = DHT20_ADDR,
        .scl_speed_hz = 100000,
    };
    err = i2c_master_bus_add_device(s_bus, &dev_cfg, &s_dev);
    if (err != ESP_OK) return err;

    /* TODO (Q5): verificação inicial do DHT20 (ficha técnica, secção 7.4 / guião 3).
     *   esperar >= 100 ms após power-on
     *   ler 1 byte de estado
     *   se (estado & 0x18) != 0x18  -> o sensor precisa de calibração (registos 0x1B/0x1C/0x1E)
     */
    vTaskDelay(pdMS_TO_TICKS(100));
#endif
    ESP_LOGI(TAG, "sensor pronto (QUESTAO=%d)", QUESTAO);
    return ESP_OK;
}

#if QUESTAO >= 5
/*
 * TODO (Q5): leitura do DHT20. Pseudocódigo tipado:
 *
 *   uint8_t  cmd[3]  = { 0xAC, 0x33, 0x00 }        // trigger measurement
 *   esp_err_t        i2c_master_transmit(s_dev, cmd, 3, timeout)
 *   void             esperar >= 80 ms
 *   uint8_t  rx[7]                                 // estado, 5 bytes de dados, CRC
 *   esp_err_t        i2c_master_receive(s_dev, rx, 7, timeout)
 *   bool     busy  = bit 7 de rx[0]                // se ainda ocupado, esperar e ler outra vez
 *   uint32_t raw_h = 20 bits: rx[1], rx[2], 4 bits ALTOS de rx[3]
 *   uint32_t raw_t = 20 bits: 4 bits BAIXOS de rx[3], rx[4], rx[5]
 *   float    hum   = raw_h / 2^20 * 100
 *   float    temp  = raw_t / 2^20 * 200 - 50
 *   (opcional) validar o CRC8 em rx[6]
 *
 * Já tens isto feito no guião 3 e no EcoNode: reaproveita o teu código,
 * mas confirma as fórmulas na ficha técnica (Recursos/dht20.pdf).
 */
static esp_err_t dht20_read(measurement_t *out)
{
    (void)out;
    return ESP_ERR_NOT_SUPPORTED;
}
#endif

esp_err_t sensor_read(measurement_t *out)
{
#if QUESTAO >= 5
    return dht20_read(out);
#else
    /* TODO (Q4): valores aleatórios plausíveis com esp_random().
     * Escolhe uma gama de temperatura que exercite os três estados (COLD, NORMAL, ALERT). */
    out->temp_c = 0.0f;
    out->hum_pct = 0.0f;
    return ESP_OK;
#endif
}
