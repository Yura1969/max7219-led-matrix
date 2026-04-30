#!/usr/bin/env python3
"""
Основной скрипт для отправки курсов валют на STM32 дисплей
"""

import serial
import time
import sys

# Импортируем функции из вашего файла currency_rates.py
from currency_rates import get_usd_rub_rate, get_eur_rub_rate

# --- Настройки ---
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 115200

def format_for_display(rates):
    """Форматирует курсы для отправки на дисплей STM32"""
    sell = int(rates['sell'] * 100)
    buy = int(rates['buy'] * 100)
    return sell * 10000 + buy

def send_to_display(ser, command, value):
    """Отправляет данные на дисплей"""
    cmd = f"{command}:{value}\n"
    ser.write(cmd.encode())
    print(f"  📤 {cmd.strip()}")

def main():
    print("=" * 50)
    print("💰 Получение реальных курсов валют")
    print("=" * 50)
    
    # 1. Получаем актуальные курсы
    print("\n[1] Запрос курсов с API...")
    
    usd_rates = get_usd_rub_rate()
    eur_rates = get_eur_rub_rate()
    
    # Если API не ответил, используем резервные данные
    if usd_rates is None:
        print("⚠️ Не удалось получить USD, использую резервные данные")
        usd_rates = {'buy': 74.60, 'sell': 80.00}
    
    if eur_rates is None:
        print("⚠️ Не удалось получить EUR, использую резервные данные")
        eur_rates = {'buy': 88.40, 'sell': 93.80}
    
    # 2. Выводим полученные курсы
    print(f"\n[2] Текущие курсы валют:")
    print(f"  Доллар США (USD): покупка {usd_rates['buy']:.2f} ₽, продажа {usd_rates['sell']:.2f} ₽")
    print(f"  Евро (EUR):       покупка {eur_rates['buy']:.2f} ₽, продажа {eur_rates['sell']:.2f} ₽")
    
    # 3. Форматируем для дисплея
    print("\n[3] Упаковка данных для отправки...")
    usd_value = format_for_display(usd_rates)
    eur_value = format_for_display(eur_rates)
    
    print(f"  USD: команда D1:{usd_value}")
    print(f"  EUR: команда D2:{eur_value}")
    
    # 4. Отправляем на STM32
    print(f"\n[4] Отправка на STM32 через порт {SERIAL_PORT}...")
    
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
        time.sleep(2)
        
        send_to_display(ser, "D1", usd_value)
        time.sleep(0.1)
        send_to_display(ser, "D2", eur_value)
        time.sleep(0.1)
        
        # Читаем ответы
        while ser.in_waiting:
            response = ser.readline().decode().strip()
            print(f"  📥 {response}")
        
        ser.close()
        print("\n✅ Данные успешно отправлены на дисплей!")
        
    except serial.SerialException as e:
        print(f"❌ Ошибка: порт {SERIAL_PORT} не найден")
        print(f"   Проверьте: ls -l /dev/ttyUSB*")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        sys.exit(1)
    
    print("\n" + "=" * 50)
    print("✅ Готово! Дисплей показывает актуальные курсы.")
    print("=" * 50)

if __name__ == "__main__":
    main()
