import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Telegram
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    
    # PostgreSQL (новые переменные)
    DB_HOST = os.getenv("DB_HOST", "postgres")
    DB_PORT = int(os.getenv("DB_PORT", 5432))
    DB_NAME = os.getenv("DB_NAME", "root_db")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    
    # Aliases для совместимости
    POSTGRES_HOST = DB_HOST
    POSTGRES_PORT = DB_PORT
    POSTGRES_DB = DB_NAME
    POSTGRES_USER = DB_USER
    POSTGRES_PASSWORD = DB_PASSWORD
    
    # NocoDB
    # NOCODB_URL = os.getenv("NOCODB_URL", "http://nocodb:3000")
    # NOCODB_API_KEY = os.getenv("NOCODB_API_KEY")
    
    # Администраторы
    ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
    
    # Логирование
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # Запрещённые слова
    BAD_WORDS = {
        "мат1", "мат2", "мат3",
        "ругательство", "оскорбление"
    }
    
    # Настройки модерации
    DELETE_MESSAGES = True
    BAN_ON_REPEAT = 3
    WARN_DURATION = 300