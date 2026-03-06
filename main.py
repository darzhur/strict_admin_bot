import asyncio
import sys
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import Config
from database.db import Database
from filters.bad_words import BadWordFilter
from handlers import commands, messages
from utils.logger import setup_logger, logger


async def main():
    """Главная функция запуска бота"""
    
    # Настройка логирования
    setup_logger(Config.LOG_LEVEL)
    logger.info("Запуск бота-модератора...")
    
    # Инициализация базы данных
    db = Database(
        host=Config.POSTGRES_HOST,
        port=Config.POSTGRES_PORT,
        database=Config.POSTGRES_DB,
        user=Config.POSTGRES_USER,
        password=Config.POSTGRES_PASSWORD
    )
    
    try:
        await db.connect()
        
        # Загрузка запрещённых слов из БД
        bad_words_from_db = await db.get_bad_words()
        all_bad_words = Config.BAD_WORDS.union(bad_words_from_db)
        
        bad_word_filter = BadWordFilter(all_bad_words)
        logger.info(f"Загружено {len(all_bad_words)} запрещённых слов")
        
    except Exception as e:
        logger.error(f"Не удалось подключиться к базе данных: {e}")
        logger.info("Запуск с базовым списком слов...")
        bad_word_filter = BadWordFilter(Config.BAD_WORDS)
        db = None
    
    # Инициализация бота и диспетчера
    bot = Bot(token=Config.TELEGRAM_BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Регистрация роутеров
    dp.include_router(commands.router)
    dp.include_router(messages.router)
    
    # Добавление зависимостей в FSM
    dp["db"] = db
    dp["bad_word_filter"] = bad_word_filter
    dp["config"] = Config
    
    # Удаление webhook и запуск polling
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Бот запущен и готов к работе!")
    
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Ошибка при работе бота: {e}")
    finally:
        await bot.session.close()
        if db:
            await db.close()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен пользователем")
        sys.exit(0)