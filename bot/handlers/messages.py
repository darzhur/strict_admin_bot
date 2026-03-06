from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import ChatMemberUpdatedFilter, IS_NOT_MEMBER, IS_MEMBER
from aiogram.types.chat_member_updated import ChatMemberUpdated

from config import Config
from database.db import Database
from filters.bad_words import BadWordFilter
from utils.logger import logger


router = Router()


@router.message()
async def handle_message(message: Message, db: Database, bad_word_filter: BadWordFilter):
    """Обработчик всех сообщений"""
    # Пропускаем группы и супергруппы
    if message.chat.type not in ("group", "supergroup"):
        return
    
    chat_id = message.chat.id
    chat_title = message.chat.title or "Неизвестный чат"
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.full_name
    
    # Обновляем статистику чата
    await db.update_chat_stats(chat_id, chat_title)
    
    # Проверка на бан
    if await db.is_user_banned(user_id, chat_id):
        try:
            await message.delete()
            logger.info(f"Удалено сообщение от заблокированного пользователя {user_id}")
        except Exception as e:
            logger.error(f"Ошибка удаления сообщения: {e}")
        return
    
    # Проверка на запрещённые слова
    text = message.text or message.caption or ""
    
    if bad_word_filter.check_message(text):
        try:
            await message.delete()
            logger.info(f"Удалено сообщение с запрещёнными словами от пользователя {user_id}")
            
            # Увеличиваем счётчик предупреждений
            warning_count = await db.add_warning(user_id, chat_id)
            await db.increment_stat(chat_id, "deleted")
            
            # Логируем действие
            matched_words = bad_word_filter.get_matched_words(text)
            await db.log_moderation_action(
                action_type="message_deleted",
                user_id=user_id,
                username=username,
                chat_id=chat_id,
                message_text=text[:200],
                reason=f"Запрещённые слова: {', '.join(matched_words)}"
            )
            
            # Уведомляем пользователя
            await message.answer(
                f"⚠️ {username}, ваше сообщение было удалено за использование запрещённых слов.\n"
                f"Предупреждение #{warning_count}/{Config.BAN_ON_REPEAT}"
            )
            
            # Проверка на бан
            if warning_count >= Config.BAN_ON_REPEAT:
                try:
                    await message.chat.ban(user_id)
                    await db.ban_user(user_id, chat_id)
                    await db.increment_stat(chat_id, "banned")
                    
                    await message.answer(
                        f"🚫 Пользователь {username} был заблокирован за превышение лимита предупреждений."
                    )
                    logger.warning(f"Пользователь {user_id} заблокирован за превышение лимита предупреждений")
                except Exception as e:
                    logger.error(f"Ошибка бана пользователя: {e}")
            
        except Exception as e:
            logger.error(f"Ошибка при обработке сообщения: {e}")


@router.my_chat_member(ChatMemberUpdatedFilter(IS_NOT_MEMBER >> IS_MEMBER))
async def bot_added_to_chat(event: ChatMemberUpdated, db: Database):
    """Обработчик добавления бота в чат"""
    chat_id = event.chat.id
    chat_title = event.chat.title or "Неизвестный чат"
    
    await db.update_chat_stats(chat_id, chat_title)
    logger.info(f"Бот добавлен в чат: {chat_title} ({chat_id})")
    
    # Уведомление в чат
    try:
        await event.answer(
            "👋 Спасибо за добавление меня в чат!\n\n"
            "Я буду модерировать сообщения и следить за порядком.\n"
            "Используйте /help для просмотра доступных команд."
        )
    except:
        pass


@router.my_chat_member(ChatMemberUpdatedFilter(IS_MEMBER >> IS_NOT_MEMBER))
async def bot_removed_from_chat(event: ChatMemberUpdated):
    """Обработчик удаления бота из чата"""
    chat_id = event.chat.id
    chat_title = event.chat.title or "Неизвестный чат"
    logger.info(f"Бот удалён из чата: {chat_title} ({chat_id})")