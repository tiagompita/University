idf_component_register(
    SRCS "main.c" "sensor.c" "button.c" "ring.c" "ui_main.c" "ui_log.c" "ui_graph.c"
    INCLUDE_DIRS "."
    REQUIRES st7735_driver esp_driver_gpio esp_driver_i2c esp_hw_support esp_timer log
)
