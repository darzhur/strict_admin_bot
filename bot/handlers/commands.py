from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import Config
from database.db import Database
from utils.logger import logger


router = Router()


class AdminStates(StatesGroup):
    waiting_for_ban_user = State()
    waiting_for_unban_user = State()
    waiting_for_bad_word = State()
    waiting_for_remove_word = State()


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    await message.answer(
        "👋 Привет! Я бот-модератор.\n\n"
        "Я помогаю поддерживать порядок в чате:\n"
        "• Фильтрую нецензурные выражения\n"
        "• Удаляю нарушителей\n"
        "• Ведю логирование действий\n\n"
        "Используйте /help для получения списка команд."
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    await message.answer(
        "📋 <b>Доступные команды:</b>\n\n"
        "<b>Общие:</b>\n"
        "/start - Запуск бота\n"
        "/help - Справка\n"
        "/stats - Статистика чата\n\n"
        "<b>Администраторы:</b>\n"
        "/ban &lt;user_id&gt; - Заблокировать пользователя\n"
        "/unban &lt;user_id&gt; - Разблокировать пользователя\n"
        "/addword &lt;слово&gt; - Добавить слово в фильтр\n"
        "/removeword &lt;слово&gt; - Удалить слово из фильтра\n"
        "/wordlist - Список запрещённых слов\n"
        "/history &lt;user_id&gt; - История модерации пользователя\n"
        "/broadcast &lt;сообщение&gt; - Рассылка по чатам"
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message, db: Database):
    """Обработчик команды /stats"""
    chat_id = message.chat.id
    chat_title = message.chat.title
    
    stats = await db.get_chat_stats(chat_id)
    
    if stats:
        await message.answer(
            f"📊 <b>Статистика чата:</b>\n\n"
            f"📌 Название: {stats['chat_title']}\n"
            f"💬 Всего сообщений: {stats['total_messages']}\n"
            f"🗑️ Удалено сообщений: {stats['deleted_messages']}\n"
            f"🚫 Заблокировано пользователей: {stats['banned_users']}\n"
            f"⚠️ Предупреждений выдано: {stats['warned_users']}"
        )
    else:
        await message.answer("📊 Статистика пока недоступна.")


# === Административные команды ===

@router.message(Command("ban"))
async def cmd_ban(message: Message, db: Database):
    """Обработчик команды /ban"""
    if message.from_user.id not in Config.ADMIN_IDS:
        await message.answer("⛔ У вас нет прав администратора.")
        return
    
    try:
        # Извлекаем user_id из команды
        parts = message.text.split()
        if len(parts) < 2:
            await message.answer("Использование: /ban <user_id>")
            return
        
        user_id = int(parts[1])
        chat_id = message.chat.id
        
        await db.ban_user(user_id, chat_id)
        await db.increment_stat(chat_id, "banned")
        
        await message.answer(f"✅ Пользователь {user_id} заблокирован.")
        logger.info(f"Пользователь {user_id} заблокирован администратором {message.from_user.id}")
        
    except ValueError:
        await message.answer("Неверный формат user_id.")


@router.message(Command("unban"))
async def cmd_unban(message: Message, db: Database):
    """Обработчик команды /unban"""
    if message.from_user.id not in Config.ADMIN_IDS:
        await message.answer("⛔ У вас нет прав администратора.")
        return
    
    try:
        parts = message.text.split()
        if len(parts) < 2:
            await message.answer("Использование: /unban <user_id>")
            return
        
        user_id = int(parts[1])
        chat_id = message.chat.id
        
        await db.reset_warnings(user_id, chat_id)
        
        await message.answer(f"✅ Пользователь {user_id} разблокирован.")
        logger.info(f"Пользователь {user_id} разблокирован администратором {message.from_user.id}")
        
    except ValueError:
        await message.answer("Неверный формат user_id.")


@router.message(Command("addword"))
async def cmd_addword(message: Message, db: Database):
    """Обработчик команды /addword"""
    if message.from_user.id not in Config.ADMIN_IDS:
        await message.answer("⛔ У вас нет прав администратора.")
        return
    
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Использование: /addword <слово>")
        return
    
    word = parts[1].strip().lower()
    await db.add_bad_word(word, message.from_user.id)
    
    await message.answer(f"✅ Слово '{word}' добавлено в фильтр.")
    logger.info(f"Слово '{word}' добавлено в фильтр администратором {message.from_user.id}")


@router.message(Command("removeword"))
async def cmd_removeword(message: Message, db: Database):
    """Обработчик команды /removeword"""
    if message.from_user.id not in Config.ADMIN_IDS:
        await message.answer("⛔ У вас нет прав администратора.")
        return
    
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Использование: /removeword <слово>")
        return
    
    word = parts[1].strip().lower()
    await db.remove_bad_word(word)
    
    await message.answer(f"✅ Слово '{word}' удалено из фильтра.")
    logger.info(f"Слово '{word}' удалено из фильтра администратором {message.from_user.id}")


@router.message(Command("wordlist"))
async def cmd_wordlist(message: Message, db: Database):
    """Обработчик команды /wordlist"""
    words = await db.get_bad_words()
    
    if words:
        words_text = "\n".join(f"• {word}" for word in words)
        await message.answer(f"🚫 <b>Запрещённые слова:</b>\n\n{words_text}")
    else:
        await message.answer("Список запрещённых слов пуст.")


@router.message(Command("history"))
async def cmd_history(message: Message, db: Database):
    """Обработчик команды /history"""
    if message.from_user.id not in Config.ADMIN_IDS:
        await message.answer("⛔ У вас нет прав администратора.")
        return
    
    parts = message.text.split()
    if len(parts) < 2:
        await message.answer("Использование: /history <user_id>")
        return
    
    try:
        user_id = int(parts[1])
        history = await db.get_moderation_history(user_id=user_id, limit=10)
        
        if history:
            text = f"📋 <b>История модерации пользователя {user_id}:</b>\n\n"
            for item in history:
                text += f"• {item['action_type']} - {item['created_at']}\n"
                if item['reason']:
                    text += f"  Причина: {item['reason']}\n"
            await message.answer(text)
        else:
            await message.answer("История модерации пуста.")
            
    except ValueError:
        await message.answer("Неверный формат user_id.")