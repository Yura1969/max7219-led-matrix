
#ifndef MAX7219_H
#define MAX7219_H

#include "stm32f1xx_hal.h"
#include <stdint.h>

#define MAX7219_REG_NOOP           0x00
#define MAX7219_REG_DIGIT0         0x01
#define MAX7219_REG_DIGIT1         0x02
#define MAX7219_REG_DIGIT2         0x03
#define MAX7219_REG_DIGIT3         0x04
#define MAX7219_REG_DIGIT4         0x05
#define MAX7219_REG_DIGIT5         0x06
#define MAX7219_REG_DIGIT6         0x07
#define MAX7219_REG_DIGIT7         0x08
#define MAX7219_REG_DECODE_MODE    0x09
#define MAX7219_REG_INTENSITY      0x0A
#define MAX7219_REG_SCAN_LIMIT     0x0B
#define MAX7219_REG_SHUTDOWN       0x0C
#define MAX7219_REG_DISPLAY_TEST   0x0F

#define MAX7219_DECODE_NONE        0x00
#define MAX7219_DECODE_ALL         0xFF
#define MAX7219_SHUTDOWN           0x00
#define MAX7219_NORMAL             0x01

typedef struct {
    GPIO_TypeDef *data_port;
    uint16_t data_pin;
    GPIO_TypeDef *clk_port;
    uint16_t clk_pin;
    GPIO_TypeDef *cs_port;
    uint16_t cs_pin;
} MAX7219_Handle_t;

void MAX7219_Init(MAX7219_Handle_t *dev, 
                  GPIO_TypeDef *data_port, uint16_t data_pin,
                  GPIO_TypeDef *clk_port, uint16_t clk_pin,
                  GPIO_TypeDef *cs_port, uint16_t cs_pin);
void MAX7219_Write(MAX7219_Handle_t *dev, uint8_t reg, uint8_t data);
void MAX7219_SetIntensity(MAX7219_Handle_t *dev, uint8_t intensity);
void MAX7219_SetDigit(MAX7219_Handle_t *dev, uint8_t position, uint8_t digit);
void MAX7219_PrintNumber(MAX7219_Handle_t *dev, uint32_t number);
void MAX7219_Clear(MAX7219_Handle_t *dev);

#endif
