# Projeto ESP-IDF v6.1 (ESP32-C6): guião 10, q3_led
# Reutiliza o driver ST7735 do projeto tft_st7735 (não há cópia do componente)
cmake_minimum_required(VERSION 3.22)
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/../tft_st7735/components")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
idf_build_set_property(MINIMAL_BUILD ON)
project(q3_led)
