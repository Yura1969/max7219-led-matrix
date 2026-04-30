#!/usr/bin/env python3

import serial
import requests
import time
import json
import sys

# --- Настройки ---
SERIAL_PORT = '/dev/ttyUSB0'  # Порт для связи с STM32
BAUD_RATE = 115200            # Скорость UART

def pack_rate_with_dp(rate):
    """
    Упаковывает курс в 4 цифры и возвращает количество знаков после запятой
    Возвращает: (упакованное_число, количество_знаков_после_запятой)
    """
    if rate >= 100:
        # Для курсов >= 100 показываем 1 знак после запятой
        # 105.29 -> 1052 (int(105.29 * 10))
        return int(rate * 10), 1
    else:
        # Для курсов < 100 показываем 2 знака после запятой
        # 93.58 -> 9358 (int(93.58 * 100))
        return int(rate * 100), 2

def get_sber_rates():
    """
    Получение реальных курсов наличного доллара и евро с сайта Сбербанка
    Возвращает: (usd_sell, usd_buy, eur_sell, eur_buy)
    """
    try:
        # API Сбербанка для получения курсов
        url = "https://www.sberbank.ru/proxy/services/rates/public/actual"
        params = {
            "rateType": "ERNP-2",      # Курсы для физических лиц (наличные)
            "isoCodes[]": ["USD", "EUR"],
            "regionId": 38              # ID региона (38 - Иркутская область/Саянск)
        }
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        print("Запрос курсов к API Сбербанка...")
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        usd_sell = None
        usd_buy = None
        eur_sell = None
        eur_buy = None
        
        # Парсим полученные данные
        for item in data:
            if item.get('isoCode') == 'USD':
                usd_sell = float(item.get('sell'))  # Банк продает доллары
                usd_buy = float(item.get('buy'))    # Банк покупает доллары
                print(f"  USD: покупка {usd_buy}, продажа {usd_sell}")
            if item.get('isoCode') == 'EUR':
                eur_sell = float(item.get('sell'))  # Банк продает евро
                eur_buy = float(item.get('buy'))    # Банк покупает евро
                print(f"  EUR: покупка {eur_buy}, продажа {eur_sell}")
        
        # Проверяем, что все курсы получены
        if all([usd_sell, usd_buy, eur_sell, eur_buy]):
            return usd_sell, usd_buy, eur_sell, eur_buy
        else:
            print("Ошибка: не все курсы получены от API")
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"Ошибка соединения с API Сбербанка: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Ошибка парсинга JSON: {e}")
        return None
    except Exception as e:
        print(f"Неожиданная ошибка: {e}")
        return None

def get_backup_rates():
    """
    Запасные курсы на случай, если API Сбербанка недоступен
    """
    print("Использую запасные курсы (Саянск, актуальные на апрель 2026)")
    # Курсы для Саянска (примерные, можно подставить свои)
    usd_sell = 80.00   # Продажа USD
    usd_buy = 74.60    # Покупка USD
    eur_sell = 93.80   # Продажа EUR
    eur_buy = 88.40    # Покупка EUR
    return usd_sell, usd_buy, eur_sell, eur_buy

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
    time.sleep(0.05)  # Небольшая задержка между командами
    
    return command.strip()

def main():
    """
    Основная функция
    """
    print("=" * 50)
    print("Курсы валют для LED дисплея MAX7219")
    print("=" * 50)
    
    # 1. Получаем курсы от Сбербанка
    print("\n[1] Получение курсов валют...")
    rates = get_sber_rates()
    
    if rates:
        usd_sell, usd_buy, eur_sell, eur_buy = rates
        print("\n✓ Курсы успешно получены от Сбербанка")
    else:
        print("\n⚠ Не удалось получить курсы от Сбербанка")
        rates = get_backup_rates()
        usd_sell, usd_buy, eur_sell, eur_buy = rates
        print("✓ Используются запасные курсы")
    
    # 2. Отображаем текущие курсы
    print("\n[2] Текущие курсы валют (Саянск/Иркутская область):")
    print(f"  Доллар США (USD): покупка {usd_buy:.2f} ₽, продажа {usd_sell:.2f} ₽")
    print(f"  Евро (EUR):       покупка {eur_buy:.2f} ₽, продажа {eur_sell:.2f} ₽")
    
    # 3. Упаковываем курсы в формат для STM32
    print("\n[3] Упаковка данных для отправки...")
    
    # USD
    u_sell_val, u_sell_dp = pack_rate_with_dp(usd_sell)
    u_buy_val, u_buy_dp = pack_rate_with_dp(usd_buy)
    print(f"  USD: продажа={u_sell_val:04d}({u_sell_dp}зн) покупка={u_buy_val:04d}({u_buy_dp}зн)")
    
    # EUR
    e_sell_val, e_sell_dp = pack_rate_with_dp(eur_sell)
    e_buy_val, e_buy_dp = pack_rate_with_dp(eur_buy)
    print(f"  EUR: продажа={e_sell_val:04d}({e_sell_dp}зн) покупка={e_buy_val:04d}({e_buy_dp}зн)")
    
    # 4. Подключаемся к STM32 и отправляем данные
    print(f"\n[4] Отправка данных на STM32 через порт {SERIAL_PORT}...")
    
    try:
        # Открываем последовательный порт
        with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2) as ser:
            # Небольшая пауза для инициализации
            time.sleep(0.5)
            
            # Отправляем курсы USD
            usd_cmd = send_to_display(ser, "D1", u_sell_val, u_buy_val, u_sell_dp, u_buy_dp)
            print(f"  📤 {usd_cmd}")
            
            # Отправляем курсы EUR
            eur_cmd = send_to_display(ser, "D2", e_sell_val, e_buy_val, e_sell_dp, e_buy_dp)
            print(f"  📤 {eur_cmd}")
            
            # Читаем ответ от STM32 (если есть)
            time.sleep(0.1)
            while ser.in_waiting:
                response = ser.readline().decode('utf-8').strip()
                if response:
                    print(f"  📥 {response}")
            
            print("\n✓ Данные успешно отправлены на дисплей!")
            
    except serial.SerialException as e:
        print(f"\n❌ Ошибка: не удалось открыть порт {SERIAL_PORT}")
        print(f"   Проверьте:")
        print(f"   1. Подключен ли STM32 к USB")
        print(f"   2. Правильный ли порт указан (проверьте: ls /dev/ttyUSB*)")
        print(f"   3. Есть ли права доступа (sudo chmod 666 {SERIAL_PORT})")
        print(f"\n   Ошибка: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Неожиданная ошибка: {e}")
        sys.exit(1)
    
    print("\n" + "=" * 50)
    print("Готово! Дисплей показывает актуальные курсы валют.")
    print("=" * 50)

if __name__ == "__main__":
    main()
