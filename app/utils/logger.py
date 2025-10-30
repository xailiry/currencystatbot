import logging
import sys
from pathlib import Path

# Создаем папку для логов
Path("logs").mkdir(exist_ok=True)


def setup_logger():
    # создаем логгер
    logger = logging.getLogger("currency_bot")
    logger.setLevel(logging.INFO)

    # формат логов
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # логи в файл
    file_handler = logging.FileHandler('logs/bot.log', encoding='utf-8')
    file_handler.setFormatter(formatter)

    # логи в консоль
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    # добавляем обработчики
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


# глобальный логгер
logger = setup_logger()