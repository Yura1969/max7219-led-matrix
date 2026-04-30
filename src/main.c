#include "main.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

// --- Настройки пинов ---
#define DISPLAY1_CS_PIN  GPIO_PIN_3
#define DISPLAY2_CS_PIN  GPIO_PIN_2

// --- Глобальные переменные ---
SPI_HandleTypeDef hspi1;
UART_HandleTypeDef huart1;

uint8_t rx_byte;
char rx_buffer[64];
uint8_t rx_index = 0;

// --- Прототипы функций ---
void MX_USART1_UART_Init(void);
void MX_SPI1_Init(void);
void sendToDisplayCS(uint16_t cs_pin, uint8_t reg, uint8_t value);
void initDisplay(uint16_t cs_pin, uint8_t brightness);
void process_command(char *cmd);
void send_response(const char *msg);
void display_put(uint16_t cs_pin, uint8_t pos, uint8_t num, uint8_t dot);
void display_print_block(uint16_t cs_pin, uint16_t value, uint8_t offset, uint8_t decimal_places);
void display_print_combined(uint16_t cs_pin, char *data);

// ==================== Функции работы с MAX7219 ====================

void sendToDisplayCS(uint16_t cs_pin, uint8_t reg, uint8_t value) {
    uint8_t packet[2] = {reg, value};
    HAL_GPIO_WritePin(GPIOA, cs_pin, GPIO_PIN_RESET);
    HAL_SPI_Transmit(&hspi1, packet, 2, 10);
    HAL_GPIO_WritePin(GPIOA, cs_pin, GPIO_PIN_SET);
}

void display_put(uint16_t cs_pin, uint8_t pos, uint8_t num, uint8_t dot) {
    if (num > 9) num = 0x0F;
    if (dot) num |= 0x80;
    sendToDisplayCS(cs_pin, 8 - pos, num);
}

void display_print_block(uint16_t cs_pin, uint16_t value, uint8_t offset, uint8_t decimal_places) {
    uint16_t temp = value;
    
    for (int i = 3; i >= 0; i--) {
        uint8_t digit = temp % 10;
        uint8_t dot = 0;
        
        if (decimal_places == 2) {
            dot = (i == 1);
        } else if (decimal_places == 1) {
            dot = (i == 2);
        }
        
        display_put(cs_pin, i + offset, digit, dot);
        temp /= 10;
    }
}

void display_print_combined(uint16_t cs_pin, char *data) {
    char *separator = strchr(data, '|');
    
    if (separator != NULL) {
        *separator = '\0';
        char *flags_str = separator + 1;
        
        uint32_t numbers = strtoul(data, NULL, 10);
        uint8_t flags = (uint8_t)strtoul(flags_str, NULL, 10);
        
        uint16_t sell = (uint16_t)(numbers / 10000);
        uint16_t buy  = (uint16_t)(numbers % 10000);
        uint8_t sell_dp = flags / 10;
        uint8_t buy_dp = flags % 10;
        
        display_print_block(cs_pin, sell, 0, sell_dp);
        display_print_block(cs_pin, buy, 4, buy_dp);
    }
}

void initDisplay(uint16_t cs_pin, uint8_t brightness) {
    sendToDisplayCS(cs_pin, 0x0F, 0x00);
    sendToDisplayCS(cs_pin, 0x0B, 0x07);
    sendToDisplayCS(cs_pin, 0x09, 0xFF);
    sendToDisplayCS(cs_pin, 0x0A, brightness & 0x0F);
    sendToDisplayCS(cs_pin, 0x0C, 0x01);
    
    for(int i = 1; i <= 8; i++) {
        sendToDisplayCS(cs_pin, i, 0x0F);
    }
}

// ==================== Обработка UART команд ====================

void send_response(const char *msg) {
    HAL_UART_Transmit(&huart1, (uint8_t*)msg, strlen(msg), 100);
}

void process_command(char *cmd) {
    char debug[128];
    sprintf(debug, "CMD len=%d: [%s]\r\n", strlen(cmd), cmd);
    send_response(debug);

    if (strncmp(cmd, "D1:", 3) == 0) {
        display_print_combined(DISPLAY1_CS_PIN, cmd + 3);
        send_response("USD Updated\r\n");
    }
    else if (strncmp(cmd, "D2:", 3) == 0) {
        display_print_combined(DISPLAY2_CS_PIN, cmd + 3);
        send_response("EUR Updated\r\n");
    }
    else if (strncmp(cmd, "BR:", 3) == 0) {
        uint8_t b = atoi(cmd + 3);
        if (b > 15) b = 15;
        sendToDisplayCS(DISPLAY1_CS_PIN, 0x0A, b & 0x0F);
        sendToDisplayCS(DISPLAY2_CS_PIN, 0x0A, b & 0x0F);
        send_response("Brightness both updated\r\n");
    }
    else if (strncmp(cmd, "BR1:", 4) == 0) {
        uint8_t b = atoi(cmd + 4);
        if (b > 15) b = 15;
        sendToDisplayCS(DISPLAY1_CS_PIN, 0x0A, b & 0x0F);
        send_response("Brightness USD updated\r\n");
    }
    else if (strncmp(cmd, "BR2:", 4) == 0) {
        uint8_t b = atoi(cmd + 4);
        if (b > 15) b = 15;
        sendToDisplayCS(DISPLAY2_CS_PIN, 0x0A, b & 0x0F);
        send_response("Brightness EUR updated\r\n");
    }
    else {
        send_response("Unknown command\r\n");
    }
}

// ==================== Обработчики прерываний ====================

void USART1_IRQHandler(void) {
    HAL_UART_IRQHandler(&huart1);
}

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart) {
    if (huart->Instance == USART1) {
        if (rx_byte == '\n' || rx_byte == '\r') {
            rx_buffer[rx_index] = '\0';
            if (rx_index > 0) {
                process_command(rx_buffer);
            }
            rx_index = 0;
        } else {
            if (rx_index < sizeof(rx_buffer) - 1) {
                rx_buffer[rx_index++] = rx_byte;
            }
        }
        HAL_UART_Receive_IT(&huart1, &rx_byte, 1);
    }
}

// ==================== Инициализация периферии ====================

void MX_USART1_UART_Init(void) {
    __HAL_RCC_USART1_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    GPIO_InitTypeDef GPIO_InitStruct = {0};

    GPIO_InitStruct.Pin = GPIO_PIN_9;
    GPIO_InitStruct.Mode = GPIO_MODE_AF_PP;
    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);

    GPIO_InitStruct.Pin = GPIO_PIN_10;
    GPIO_InitStruct.Mode = GPIO_MODE_INPUT;
    GPIO_InitStruct.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);

    huart1.Instance = USART1;
    huart1.Init.BaudRate = 115200;
    huart1.Init.WordLength = UART_WORDLENGTH_8B;
    huart1.Init.StopBits = UART_STOPBITS_1;
    huart1.Init.Parity = UART_PARITY_NONE;
    huart1.Init.Mode = UART_MODE_TX_RX;
    huart1.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    huart1.Init.OverSampling = UART_OVERSAMPLING_16;
    HAL_UART_Init(&huart1);

    HAL_NVIC_SetPriority(USART1_IRQn, 0, 0);
    HAL_NVIC_EnableIRQ(USART1_IRQn);
}

void MX_SPI1_Init(void) {
    __HAL_RCC_SPI1_CLK_ENABLE();
    __HAL_RCC_GPIOA_CLK_ENABLE();
    GPIO_InitTypeDef GPIO_InitStruct = {0};

    GPIO_InitStruct.Pin = GPIO_PIN_5 | GPIO_PIN_7;
    GPIO_InitStruct.Mode = GPIO_MODE_AF_PP;
    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);

    GPIO_InitStruct.Pin = GPIO_PIN_2 | GPIO_PIN_3;
    GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);

    hspi1.Instance = SPI1;
    hspi1.Init.Mode = SPI_MODE_MASTER;
    hspi1.Init.Direction = SPI_DIRECTION_2LINES;
    hspi1.Init.DataSize = SPI_DATASIZE_8BIT;
    hspi1.Init.CLKPolarity = SPI_POLARITY_LOW;
    hspi1.Init.CLKPhase = SPI_PHASE_1EDGE;
    hspi1.Init.NSS = SPI_NSS_SOFT;
    hspi1.Init.BaudRatePrescaler = SPI_BAUDRATEPRESCALER_64;
    hspi1.Init.FirstBit = SPI_FIRSTBIT_MSB;
    hspi1.Init.TIMode = SPI_TIMODE_DISABLE;
    hspi1.Init.CRCCalculation = SPI_CRCCALCULATION_DISABLE;
    hspi1.Init.CRCPolynomial = 10;
    HAL_SPI_Init(&hspi1);
}

// ==================== Главная функция ====================

int main(void) {
    HAL_Init();
    
    MX_SPI1_Init();
    MX_USART1_UART_Init();
    
    initDisplay(DISPLAY1_CS_PIN, 5);
    initDisplay(DISPLAY2_CS_PIN, 10);
    
    send_response("MAX7219 Display Controller Ready\r\n");
    
    HAL_UART_Receive_IT(&huart1, &rx_byte, 1);
    
    while (1) {
        HAL_Delay(100);
    }
}

void SysTick_Handler(void) {
    HAL_IncTick();
}
