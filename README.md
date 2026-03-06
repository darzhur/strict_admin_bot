telegram-moderator-bot/
├── bot/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── messages.py
│   │   ├── commands.py
│   │   └── callbacks.py
│   ├── filters/
│   │   ├── __init__.py
│   │   └── bad_words.py
│   ├── database/
│   │   ├── __init__.py
│   │   └── db.py
│   ├── utils/
│   │   ├── __init__.py
│   │   └── logger.py
│   └── requirements.txt
├── docker-compose.yml
├── Dockerfile
└── .env.example

# 1. Копирование и настройка переменных окружения
cp .env.example .env
# Отредактируйте .env файл, указав реальные значения

# 2. Сборка и запуск контейнеров
docker-compose up -d --build

# 3. Просмотр логов
docker-compose logs -f bot

# 4. Доступ к NocoDB
# Откройте http://localhost:3000
# Войдите с администратором из .env


# NocoDB - настройка таблиц
# После запуска NocoDB:

# Создайте проект "ModeratorBot"
# Создайте таблицы (или они автоматически создадутся при первом запуске бота):
# moderation_actions - логи модерации
# user_warnings - предупреждения пользователей
# chat_stats - статистика чатов
# bad_words - фильтруемые слова

# Функциональность
# Функция - Описание
# Фильтрация мата - Удаление сообщений с запрещёнными словами
# Система предупреждений - 3 предупреждения = бан
# Логирование - Все действия сохраняются в PostgreSQL
# Статистика - Подсчёт удалённых сообщений, банов, предупреждений
# Управление словами - Добавление/удаление слов в чёрный список
# Docker - Полная контейнеризация через docker-compose