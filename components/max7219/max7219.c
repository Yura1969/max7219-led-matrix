
#include "max7219.h"
#include <stdio.h>
#include <string.h>

static void SPI_Delay(void) {
    for(volatile int i=0; i<10; i++);
}

static void SPI_SendByte(MAX7219_Handle_t *dev, uint8_t data) {
    // Отправляем бит за битом (MSB first)
    for(int i = 7; i >= 0; i--) {
        HAL_GPIO_WritePin(dev->clk_port, dev->clk_pin, GPIO_PIN_RESET);
        SPI_Delay();
        
        if(data & (1 << i)) {
            HAL_GPIO_WritePin(dev->data_port, dev->data_pin, GPIO_PIN_SET);
        } else {
            HAL_GPIO_WritePin(dev->data_port, dev->data_pin, GPIO_PIN_RESET);
        }
        
        SPI_Delay();
        HAL_GPIO_WritePin(dev->clk_port, dev->clk_pin, GPIO_PIN_SET);
        SPI_Delay();
    }
}

void MAX7219_Write(MAX7219_Handle_t *dev, uint8_t reg, uint8_t data) {
    HAL_GPIO_WritePin(dev->cs_port, dev->cs_pin, GPIO_PIN_RESET);
    SPI_Delay();
    
    SPI_SendByte(dev, reg);
    SPI_SendByte(dev, data);
    
    SPI_Delay();
    HAL_GPIO_WritePin(dev->cs_port, dev->cs_pin, GPIO_PIN_SET);
}


void MAX7219_Init(MAX7219_Handle_t *dev, 
                  GPIO_TypeDef *data_port, uint16_t data_pin,
                  GPIO_TypeDef *clk_port, uint16_t clk_pin,
                  GPIO_TypeDef *cs_port, uint16_t cs_pin) {
    
    dev->data_port = data_port;
    dev->data_pin = data_pin;
    dev->clk_port = clk_port;
    dev->clk_pin = clk_pin;
    dev->cs_port = cs_port;
    dev->cs_pin = cs_pin;
    
    // Настройка пинов как выходы
    GPIO_InitTypeDef GPIO_InitStruct = {0};
    GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
    
    GPIO_InitStruct.Pin = data_pin;
    HAL_GPIO_Init(data_port, &GPIO_InitStruct);
    
    GPIO_InitStruct.Pin = clk_pin;
    HAL_GPIO_Init(clk_port, &GPIO_InitStruct);
    
    GPIO_InitStruct.Pin = cs_pin;
    HAL_GPIO_Init(cs_port, &GPIO_InitStruct);
    
    // Поднимаем CS
    HAL_GPIO_WritePin(cs_port, cs_pin, GPIO_PIN_SET);
    HAL_GPIO_WritePin(clk_port, clk_pin, GPIO_PIN_SET);

     // === ДОБАВЛЯЕМ СБРОС ===
    // Подаем 16 импульсов CLK для синхронизации
    HAL_GPIO_WritePin(cs_port, cs_pin, GPIO_PIN_SET);
    for(int i = 0; i < 16; i++) {
        HAL_GPIO_WritePin(clk_port, clk_pin, GPIO_PIN_RESET);
        delay_us(10);
        HAL_GPIO_WritePin(clk_port, clk_pin, GPIO_PIN_SET);
        delay_us(10);
    }
    
    // Инициализация MAX7219
    MAX7219_Write(dev, MAX7219_REG_SHUTDOWN, MAX7219_SHUTDOWN);
    MAX7219_Write(dev, MAX7219_REG_DECODE_MODE, MAX7219_DECODE_NONE);
    MAX7219_Write(dev, MAX7219_REG_INTENSITY, 8);
    MAX7219_Write(dev, MAX7219_REG_SCAN_LIMIT, 7);
    MAX7219_Write(dev, MAX7219_REG_DISPLAY_TEST, 0);
    
    // Очистка
    for (int i = 0; i < 8; i++) {
        MAX7219_Write(dev, MAX7219_REG_DIGIT0 + i, 0);
    }
    
    MAX7219_Write(dev, MAX7219_REG_SHUTDOWN, MAX7219_NORMAL);
}

void MAX7219_SetIntensity(MAX7219_Handle_t *dev, uint8_t intensity) {
    if (intensity > 15) intensity = 15;
    MAX7219_Write(dev, MAX7219_REG_INTENSITY, intensity);
}

void MAX7219_SetDigit(MAX7219_Handle_t *dev, uint8_t position, uint8_t digit) {
    if (position > 7) return;
    if (digit > 15) digit = 15;
    MAX7219_Write(dev, MAX7219_REG_DIGIT0 + position, digit);
}

void MAX7219_PrintNumber(MAX7219_Handle_t *dev, uint32_t number) {
    char buffer[9];
    snprintf(buffer, sizeof(buffer), "%08lu", number);
    
    for (int i = 0; i < 8; i++) {
        uint8_t digit = buffer[i] - '0';
        MAX7219_SetDigit(dev, i, digit);
    }
}

void MAX7219_Clear(MAX7219_Handle_t *dev) {
    for (int i = 0; i < 8; i++) {
        MAX7219_SetDigit(dev, i, 0);
    }
}
