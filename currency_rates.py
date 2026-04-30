#!/usr/bin/env python3
"""
Модуль для получения реальных курсов валют с API
"""

import requests
from datetime import datetime

def get_usd_rub_rate():
    """
    Получает курс USD/RUB с API.
    API возвращает: 1 RUB = X USD.
    Преобразуем в: 1 USD = (1 / X) RUB.
    """
    try:
        url = "https://api.exchangerate-api.com/v4/latest/RUB"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            # 1. Получаем курс: сколько USD стоит 1 RUB
            rub_to_usd = data['rates']['USD']  # например, 0.0133
            
            # 2. Инвертируем, чтобы получить курс: сколько RUB стоит 1 USD
            usd_to_rub = 1.0 / rub_to_usd      # например, 1 / 0.0133 ≈ 75.19
            
            # 3. Добавляем спред 1.5% для имитации курса обменника
            spread = 0.015
            buy_rate = round(usd_to_rub * (1 - spread), 2)   # Банк ПОКУПАЕТ USD (ниже рынка)
            sell_rate = round(usd_to_rub * (1 + spread), 2)  # Банк ПРОДАЕТ USD (выше рынка)
            
            return {
                'buy': buy_rate,
                'sell': sell_rate,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        else:
            print(f"❌ Ошибка API: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ Ошибка при получении курса USD: {e}")
        return None

def get_eur_rub_rate():
    """
    Получает курс EUR/RUB с API.
    API возвращает: 1 RUB = X EUR.
    Преобразуем в: 1 EUR = (1 / X) RUB.
    """
    try:
        url = "https://api.exchangerate-api.com/v4/latest/RUB"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            # 1. Получаем курс: сколько EUR стоит 1 RUB
            rub_to_eur = data['rates']['EUR']  # например, 0.0113
            
            # 2. Инвертируем, чтобы получить курс: сколько RUB стоит 1 EUR
            eur_to_rub = 1.0 / rub_to_eur      # например, 1 / 0.0113 ≈ 88.50
            
            # 3. Добавляем спред
            spread = 0.015
            buy_rate = round(eur_to_rub * (1 - spread), 2)   # Банк ПОКУПАЕТ EUR
            sell_rate = round(eur_to_rub * (1 + spread), 2)  # Банк ПРОДАЕТ EUR
            
            return {
                'buy': buy_rate,
                'sell': sell_rate,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        else:
            print(f"❌ Ошибка API: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ Ошибка при получении курса EUR: {e}")
        return None

# Функция для форматирования курсов в 8-значное число для STM32
def format_for_display(rates):
    """
    Форматирует курсы для отправки на дисплей STM32.
    Формат: sell (4 цифры) + buy (4 цифры)
    Например: продажа 80.00, покупка 74.60 -> 80007460
    """
    if rates is None:
        return 0
    sell = int(rates['sell'] * 100)  # 80.00 -> 8000
    buy = int(rates['buy'] * 100)    # 74.60 -> 7460
    return sell * 10000 + buy

# --- Тестовый блок (запуск файла напрямую) ---
if __name__ == "__main__":
    print("💰 Получение реальных курсов валют...\n")
    
    usd = get_usd_rub_rate()
    eur = get_eur_rub_rate()
    
    if usd:
        print(f"Доллар США (USD): покупка {usd['buy']:.2f} ₽, продажа {usd['sell']:.2f} ₽")
    else:
        print("⚠️ Не удалось получить курс USD")
    
    if eur:
        print(f"Евро (EUR):       покупка {eur['buy']:.2f} ₽, продажа {eur['sell']:.2f} ₽")
    else:
        print("⚠️ Не удалось получить курс EUR")
