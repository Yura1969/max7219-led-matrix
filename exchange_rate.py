import serial
import requests
import time

# --- Настройки ---
SERIAL_PORT = '/dev/ttyUSB0' 
BAUD_RATE = 115200

def pack_rate(rate):
    """
    Упаковывает число в 4 знака для STM32:
    - Если >= 100: отбрасываем всё после 1-го знака (105.29 -> 1052)
    - Если < 100: отбрасываем всё после 2-го знака (99.19 -> 9919)
    """
    if rate >= 100.0:
        return int(rate * 10) # 105.29 -> 1052
    else:
        return int(rate * 100) # 99.19 -> 9919

def get_live_rates():
    """Получение реальных курсов из сети"""
    try:
        # Используем API (USD к остальным валютам)
        url = "https://exchangerate-api.com"
        r = requests.get(url, timeout=3)
        if r.status_code == 200:
            data = r.json()
            usd_base = data['rates']['RUB']
            eur_base = usd_base * 1.08 # Примерный кросс-курс EUR/USD
            return usd_base, eur_base
    except Exception as e:
        print(f"Ошибка сети: {e}")
    return None

def main():
    # 1. Пробуем получить данные
    rates = get_live_rates()
    
    if rates:
        usd, eur = rates
        print(f"Курсы из сети: USD {usd:.2f}, EUR {eur:.2f}")
    else:
        # Тестовые значения, если нет интернета (одно > 100 для проверки)
        usd, eur = 92.58, 105.29
        print("Использую тестовые значения")

    # 2. Формируем пары Продажа/Покупка (Продажа = Курс + 0.5, Покупка = Курс - 0.5)
    u_sell = pack_rate(usd + 0.5)
    u_buy  = pack_rate(usd - 0.5)
    e_sell = pack_rate(eur + 0.5)
    e_buy  = pack_rate(eur - 0.5)

    # 3. Отправка в STM32
    try:
        with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1) as ser:
            # Формируем команды по 8 цифр (Продажа_4_знака + Покупка_4_знака)
            # f"{u_sell:04d}" гарантирует, что даже число 10 превратится в 0010
            usd_cmd = f"D1:{u_sell:04d}{u_buy:04d}\r\n"
            eur_cmd = f"D2:{e_sell:04d}{e_buy:04d}\r\n"
            
            # Отправка
            ser.write(usd_cmd.encode('utf-8'))
            time.sleep(0.1) 
            ser.write(eur_cmd.encode('utf-8'))
            
            print(f"Отправлено на дисплеи:")
            print(f"USD: {usd_cmd.strip()}")
            print(f"EUR: {eur_cmd.strip()}")
            
    except Exception as e:
        print(f"Ошибка порта: {e}")

if __name__ == "__main__":
    main()
