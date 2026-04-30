#!/usr/bin/env python3
"""
Отправка реальных курсов валют на дисплей MAX7219
Формат команды: D1:76317406|22 (где 22 - флаги точек)
"""

import serial
import time
import sys
from currency_rates import get_usd_rub_rate, get_eur_rub_rate

# --- Настройки ---
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 115200

def pack_rate_with_dp(rate):
    """
    Упаковывает курс в 4 цифры и возвращает количество знаков после запятой
    Возвращает: (упакованное_число, количество_знаков_после_запятой)
    """
    if rate >= 100:
        # Для курсов >= 100 показываем 1 знак после запятой
        return int(rate * 10), 1
    else:
        # Для курсов < 100 показываем 2 знака после запятой
        return int(rate * 100), 2

def send_to_display(ser, currency, sell_val, buy_val, sell_dp, buy_dp):
    """
    Отправка данных на конкретный дисплей
    currency: 'D1' для USD, 'D2' для EUR
    """
    # Формируем 8-значное число: продажа (4 цифры) + покупка (4 цифры)
    display_number = (sell_val * 10000) + buy_val
    
    # Формируем флаги точки: sell_dp * 10 + buy_dp
    flags = (sell_dp * 10) + buy_dp
    
    # Итоговая команда: D1:93589208|22
    command = f"{currency}:{display_number:08d}|{flags}\r\n"
    
    # Отправка
    ser.write(command.encode('utf-8'))
    time.sleep(0.05)
    
    return command.strip()

def main():
    print("=" * 50)
    print("💰 Реальные курсы валют на LED дисплей")
    print("=" * 50)
    
    # 1. Получаем реальные курсы
    print("\n[1] Получение курсов с API...")
    
    usd = get_usd_rub_rate()
    eur = get_eur_rub_rate()
    
    if not usd or not eur:
        print("❌ Не удалось получить курсы с API")
        print("   Использую запасные курсы")
        usd_sell, usd_buy = 80.00, 74.60
        eur_sell, eur_buy = 93.80, 88.40
    else:
        usd_sell = usd['sell']
        usd_buy = usd['buy']
        eur_sell = eur['sell']
        eur_buy = eur['buy']
        print(f"✓ Курсы получены: USD={usd_sell:.2f}/{usd_buy:.2f}, EUR={eur_sell:.2f}/{eur_buy:.2f}")
    
    # 2. Показываем курсы
    print(f"\n[2] Текущие курсы валют:")
    print(f"  Доллар США (USD): покупка {usd_buy:.2f} ₽, продажа {usd_sell:.2f} ₽")
    print(f"  Евро (EUR):       покупка {eur_buy:.2f} ₽, продажа {eur_sell:.2f} ₽")
    
    # 3. Упаковываем в формат для STM32
    print("\n[3] Упаковка данных для отправки...")
    
    # USD
    u_sell_val, u_sell_dp = pack_rate_with_dp(usd_sell)
    u_buy_val, u_buy_dp = pack_rate_with_dp(usd_buy)
    print(f"  USD: продажа={u_sell_val:04d}({u_sell_dp}зн) покупка={u_buy_val:04d}({u_buy_dp}зн)")
    
    # EUR
    e_sell_val, e_sell_dp = pack_rate_with_dp(eur_sell)
    e_buy_val, e_buy_dp = pack_rate_with_dp(eur_buy)
    print(f"  EUR: продажа={e_sell_val:04d}({e_sell_dp}зн) покупка={e_buy_val:04d}({e_buy_dp}зн)")
    
    # 4. Отправляем на STM32
    print(f"\n[4] Отправка на STM32 через порт {SERIAL_PORT}...")
    
    try:
        with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2) as ser:
            time.sleep(0.5)  # Ждём инициализации
            
            # Отправляем USD
            usd_cmd = send_to_display(ser, "D1", u_sell_val, u_buy_val, u_sell_dp, u_buy_dp)
            print(f"  📤 {usd_cmd}")
            
            # Отправляем EUR
            eur_cmd = send_to_display(ser, "D2", e_sell_val, e_buy_val, e_sell_dp, e_buy_dp)
            print(f"  📤 {eur_cmd}")
            
            # Читаем ответы
            time.sleep(0.1)
            while ser.in_waiting:
                response = ser.readline().decode('utf-8').strip()
                if response:
                    print(f"  📥 {response}")
            
            print("\n✅ Данные успешно отправлены на дисплей!")
            
    except serial.SerialException as e:
        print(f"\n❌ Ошибка: не удалось открыть порт {SERIAL_PORT}")
        print(f"   Проверьте: ls -l /dev/ttyUSB*")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        sys.exit(1)
    
    print("\n" + "=" * 50)
    print("✅ Готово! Дисплей показывает реальные курсы валют.")
    print("=" * 50)

if __name__ == "__main__":
    main()
