cmake_minimum_required(VERSION 3.10)
project(max7219 C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_COMPILER arm-none-eabi-gcc)

# Исходные файлы
set(SOURCES
    main/main.c
    components/max7219/max7219.c
)

# Заглушки для HAL (временное решение)
add_executable(max7219.elf ${SOURCES})

target_compile_options(max7219.elf PRIVATE
    -mcpu=cortex-m3
    -mthumb
    -Wall
    -Os
)

target_include_directories(max7219.elf PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/components/max7219
    ${CMAKE_CURRENT_SOURCE_DIR}/main
)

# Создание bin файла
add_custom_command(TARGET max7219.elf POST_BUILD
    COMMAND arm-none-eabi-objcopy -O binary max7219.elf max7219.bin
)
