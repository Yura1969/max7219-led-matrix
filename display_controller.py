#!/usr/bin/env python3
"""
Сервер на Ubuntu для приёма курсов с FreeBSD и отправки на STM32
"""

import serial
import sys
import time
import json
import logging
from datetime import datetime

# --- Настройки ---
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 115200
LOG_FILE = '/var/log/currency_display.log'

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)

def pack_rate_with_dp(rate):
    """Упаковывает курс в 4 цифры"""
    if rate >= 100:
        return int(rate * 10), 1
    else:
        return int(rate * 100), 2

def send_to_display(ser, currency, sell_val, buy_val, sell_dp, buy_dp):
    """Отправка данных на дисплей"""
    display_number = (sell_val * 10000) + buy_val
    flags = (sell_dp * 10) + buy_dp
    command = f"{currency}:{display_number:08d}|{flags}\r\n"
    
    ser.write(command.encode('utf-8'))
    time.sleep(0.05)
    return command.strip()

def update_display(usd_sell, usd_buy, eur_sell, eur_buy):
    """Обновляет дисплей новыми курсами"""
    try:
        with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2) as ser:
            time.sleep(0.5)
            
            # Упаковка USD
            u_sell_val, u_sell_dp = pack_rate_with_dp(usd_sell)
            u_buy_val, u_buy_dp = pack_rate_with_dp(usd_buy)
            
            # Упаковка EUR
            e_sell_val, e_sell_dp = pack_rate_with_dp(eur_sell)
            e_buy_val, e_buy_dp = pack_rate_with_dp(eur_buy)
            
            # Отправка
            usd_cmd = send_to_display(ser, "D1", u_sell_val, u_buy_val, u_sell_dp, u_buy_dp)
            eur_cmd = send_to_display(ser, "D2", e_sell_val, e_buy_val, e_sell_dp, e_buy_dp)
            
            logging.info(f"Отправлено: {usd_cmd}, {eur_cmd}")
            
            # Читаем ответ
            time.sleep(0.1)
            while ser.in_waiting:
                response = ser.readline().decode('utf-8').strip()
                if response:
                    logging.info(f"STM32 ответ: {response}")
            
            return True
            
    except Exception as e:
        logging.error(f"Ошибка отправки: {e}")
        return False

def main():
    """Основной цикл ожидания данных от FreeBSD"""
    logging.info("Дисплей контроллер запущен. Ожидание данных...")
    
    # Читаем JSON из STDIN (от FreeBSD по SSH)
    try:
        data = json.load(sys.stdin)
        
        usd_sell = data.get('usd_sell')
        usd_buy = data.get('usd_buy')
        eur_sell = data.get('eur_sell')
        eur_buy = data.get('eur_buy')
        
        if all([usd_sell, usd_buy, eur_sell, eur_buy]):
            logging.info(f"Получены курсы: USD={usd_sell}/{usd_buy}, EUR={eur_sell}/{eur_buy}")
            
            if update_display(usd_sell, usd_buy, eur_sell, eur_buy):
                print("OK")
                sys.exit(0)
            else:
                print("ERROR: Display update failed")
                sys.exit(1)
        else:
            logging.error("Неполные данные")
            print("ERROR: Incomplete data")
            sys.exit(1)
            
    except json.JSONDecodeError as e:
        logging.error(f"Ошибка парсинга JSON: {e}")
        print(f"ERROR: Invalid JSON - {e}")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Ошибка: {e}")
        print(f"ERROR: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
