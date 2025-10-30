import asyncio
import os


from aiogram import Bot, Dispatcher
from dotenv import load_dotenv

from app.database.models import async_main
from app.handlers import router

load_dotenv()
TOKEN = os.getenv('TOKEN')

from app.utils.logger import logger


async def main():
    logger.info("Запуск бота...")
    try:
        await async_main()
        bot = Bot(token=TOKEN)
        dp = Dispatcher()
        dp.include_router(router)
        logger.info("Бот успешно запущен")
        await dp.start_polling(bot)
    except Exception as e:
        logger.critical(f"КРИТИЧЕСКАЯ ОШИБКА: Бот упал - {e}")


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Бот выключен')
