import ctypes
import logging
import random
import sys
import threading
import time
from datetime import datetime
from typing import Dict, List

import pyautogui
import requests
import urllib3

# 1. Настройки и безопасность
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
pyautogui.FAILSAFE = False

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler("traffic_log.txt", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# Надежные зеркала
FILE_SOURCES: List[str] = [
    "https://mirror.yandex.ru/archlinux/iso/latest/archlinux-x86_64.iso",
    "https://speedtest.selectel.ru/100MB",
    "https://mirror.truenetwork.ru/archlinux/iso/latest/archlinux-x86_64.iso",
]


def is_work_time() -> bool:
    """Проверка графика: Понедельник-Суббота, с 09:00 до 18:00."""
    now: datetime = datetime.now()
    is_weekday: bool = now.weekday() <= 5
    is_hours: bool = 9 <= now.hour < 18
    return is_weekday and is_hours


def anti_sleep_worker() -> None:
    """
    Рабочая функция для фонового потока.
    Каждые 30 секунд нажимает F15 и устанавливает флаг
    бодрствования системы, чтобы предотвратить засыпание
    (независимо от времени суток).
    """
    while True:
        try:
            # Нажимаем F15 (виртуально)
            pyautogui.press("f15")
            # Сообщаем системе, что идет важный процесс (ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
        except Exception as e:
            logger.warning(f"Ошибка в фоновом потоке анти-сна: {e}")
        
        # Пауза 30 секунд до следующей проверки/нажатия
        time.sleep(30)


def generate_traffic() -> bool:
    """
    Создает нагрузку на сеть, скачивая случайный объем данных и отображая прогресс.
    Возвращает True при успехе, False при ошибке.
    """
    url: str = random.choice(FILE_SOURCES)
    user_agents: List[str] = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    ]

    try:
        headers: Dict[str, str] = {"User-Agent": random.choice(user_agents)}
        logger.info(f"Начинаем скачивание с {url.split('/')[2]}...")

        with requests.get(
            url, stream=True, timeout=60, verify=False, headers=headers
        ) as r:
            r.raise_for_status()

            limit: int = random.randint(30, 80) * 1024 * 1024
            downloaded: int = 0
            last_print_time: float = time.time()
            last_downloaded: int = 0

            for chunk in r.iter_content(chunk_size=131072):
                if not chunk:
                    continue

                downloaded += len(chunk)
                current_time: float = time.time()
                time_diff: float = current_time - last_print_time

                if time_diff >= 1.0:
                    speed_mbps: float = (downloaded - last_downloaded) / time_diff / (1024 * 1024)
                    progress_mb: float = downloaded / (1024 * 1024)
                    limit_mb: float = limit / (1024 * 1024)
                    percent: float = (downloaded / limit) * 100

                    sys.stdout.write(
                        f"\r[Прогресс] {progress_mb:.1f}/{limit_mb:.1f} МБ ({percent:.1f}%) | "
                        f"Скорость: {speed_mbps:.2f} МБ/с"
                    )
                    sys.stdout.flush()

                    last_print_time = current_time
                    last_downloaded = downloaded

                if downloaded >= limit:
                    break
            
            sys.stdout.write("\n")
            sys.stdout.flush()
            mb: float = round(downloaded / (1024 * 1024), 2)
            logger.info(f"УСПЕХ: Прокачано {mb} МБ через {url.split('/')[2]}")
            return True

    except Exception as e:
        sys.stdout.write("\n")
        sys.stdout.flush()
        logger.error(f"Ошибка ресурса {url.split('/')[2]}: {e}")
        return False


def main() -> None:
    """Главная функция: запускает фоновый поток и основной цикл генерации трафика."""
    logger.info("=== РАБОТЯГА запущен ===")
    
    # Запускаем фоновый поток для нажатия F15.
    # daemon=True означает, что поток автоматически завершится при выходе из основной программы.
    anti_sleep_thread = threading.Thread(target=anti_sleep_worker, daemon=True)
    anti_sleep_thread.start()
    logger.info("Фоновый поток для поддержки активности запущен (F15 каждые 30 сек).")

    while True:
        try:
            if is_work_time():
                generate_traffic()

                wait_total: int = random.randint(300, 720)  # 5-12 минут
                logger.info(f"Пауза {wait_total // 60} мин. до следующей сессии.")
                time.sleep(wait_total)
            else:
                # В нерабочее время просто ждем (фоновый поток продолжает нажимать F15)
                logger.info("Вне рабочего времени. Режим ожидания (с активностью мыши)...")
                time.sleep(900)  # Проверяем статус раз в 15 минут

        except Exception as e:
            logger.error(f"Критическая ошибка в главном цикле: {e}")
            time.sleep(60)


if __name__ == "__main__":
    main()
