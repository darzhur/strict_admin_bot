import asyncpg
from typing import Optional, List, Dict, Any
from loguru import logger


class Database:
    def __init__(self, host: str, port: int, database: str, user: str, password: str):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.pool: Optional[asyncpg.Pool] = None
    
    async def connect(self):
        try:
            self.pool = await asyncpg.create_pool(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password,
                min_size=2,
                max_size=10
            )
            logger.info(f"Подключение к PostgreSQL ({self.host}:{self.port}/{self.database})")
            await self.init_tables()
        except Exception as e:
            logger.error(f"Ошибка подключения к PostgreSQL: {e}")
            raise
    
    async def close(self):
        if self.pool:
            await self.pool.close()
            logger.info("Подключение к PostgreSQL закрыто")
    
    async def init_tables(self):
        async with self.pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS moderation_actions (
                    id SERIAL PRIMARY KEY,
                    action_type VARCHAR(50) NOT NULL,
                    user_id BIGINT NOT NULL,
                    username VARCHAR(255),
                    chat_id BIGINT NOT NULL,
                    message_text TEXT,
                    reason VARCHAR(255),
                    admin_id BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS user_warnings (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    chat_id BIGINT NOT NULL,
                    warning_count INTEGER DEFAULT 1,
                    last_warning_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_banned BOOLEAN DEFAULT FALSE,
                    UNIQUE(user_id, chat_id)
                )
            """)
            
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS chat_stats (
                    id SERIAL PRIMARY KEY,
                    chat_id BIGINT UNIQUE NOT NULL,
                    chat_title VARCHAR(255),
                    total_messages INTEGER DEFAULT 0,
                    deleted_messages INTEGER DEFAULT 0,
                    banned_users INTEGER DEFAULT 0,
                    warned_users INTEGER DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS bad_words (
                    id SERIAL PRIMARY KEY,
                    word VARCHAR(255) UNIQUE NOT NULL,
                    added_by BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            logger.info("Таблицы БД инициализированы")
    
    async def log_moderation_action(self, action_type: str, user_id: int, username: Optional[str], 
                                     chat_id: int, message_text: Optional[str] = None, 
                                     reason: Optional[str] = None, admin_id: Optional[int] = None):
        async with self.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO moderation_actions 
                   (action_type, user_id, username, chat_id, message_text, reason, admin_id)
                   VALUES ($1, $2, $3, $4, $5, $6, $7)""",
                action_type, user_id, username, chat_id, message_text, reason, admin_id
            )
    
    async def get_moderation_history(self, user_id: Optional[int] = None, 
                                      chat_id: Optional[int] = None, limit: int = 100) -> List[Dict]:
        async with self.pool.acquire() as conn:
            query = "SELECT * FROM moderation_actions WHERE 1=1"
            params = []
            if user_id:
                params.append(user_id)
                query += f" AND user_id = ${len(params)}"
            if chat_id:
                params.append(chat_id)
                query += f" AND chat_id = ${len(params)}"
            params.append(limit)
            query += f" ORDER BY created_at DESC LIMIT ${len(params)}"
            return await conn.fetch(query, *params)
    
    async def add_warning(self, user_id: int, chat_id: int) -> int:
        async with self.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO user_warnings (user_id, chat_id, warning_count)
                   VALUES ($1, $2, 1)
                   ON CONFLICT (user_id, chat_id)
                   DO UPDATE SET warning_count = user_warnings.warning_count + 1,
                   last_warning_at = CURRENT_TIMESTAMP""",
                user_id, chat_id
            )
            count = await conn.fetchval(
                "SELECT warning_count FROM user_warnings WHERE user_id = $1 AND chat_id = $2",
                user_id, chat_id
            )
            await self.log_moderation_action("warning", user_id, None, chat_id, reason=f"Предупреждение #{count}")
            return count
    
    async def get_warnings(self, user_id: int, chat_id: int) -> int:
        async with self.pool.acquire() as conn:
            return await conn.fetchval(
                "SELECT warning_count FROM user_warnings WHERE user_id = $1 AND chat_id = $2",
                user_id, chat_id
            ) or 0
    
    async def reset_warnings(self, user_id: int, chat_id: int):
        async with self.pool.acquire() as conn:
            await conn.execute("DELETE FROM user_warnings WHERE user_id = $1 AND chat_id = $2", user_id, chat_id)
    
    async def ban_user(self, user_id: int, chat_id: int):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE user_warnings SET is_banned = TRUE WHERE user_id = $1 AND chat_id = $2",
                user_id, chat_id
            )
            await self.log_moderation_action("ban", user_id, None, chat_id, reason="Превышение лимита предупреждений")
    
    async def is_user_banned(self, user_id: int, chat_id: int) -> bool:
        async with self.pool.acquire() as conn:
            return await conn.fetchval(
                "SELECT is_banned FROM user_warnings WHERE user_id = $1 AND chat_id = $2",
                user_id, chat_id
            ) or False
    
    async def update_chat_stats(self, chat_id: int, chat_title: str = None):
        async with self.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO chat_stats (chat_id, chat_title)
                   VALUES ($1, $2)
                   ON CONFLICT (chat_id)
                   DO UPDATE SET chat_title = COALESCE($2, chat_stats.chat_title),
                   updated_at = CURRENT_TIMESTAMP""",
                chat_id, chat_title
            )
    
    async def increment_stat(self, chat_id: int, stat_type: str):
        async with self.pool.acquire() as conn:
            column = f"{stat_type}_messages" if stat_type == "deleted" else f"{stat_type}_users"
            await conn.execute(
                f"UPDATE chat_stats SET {column} = {column} + 1, updated_at = CURRENT_TIMESTAMP WHERE chat_id = $1",
                chat_id
            )
    
    async def get_chat_stats(self, chat_id: int) -> Optional[Dict]:
        async with self.pool.acquire() as conn:
            return await conn.fetchrow("SELECT * FROM chat_stats WHERE chat_id = $1", chat_id)
    
    async def add_bad_word(self, word: str, added_by: int):
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO bad_words (word, added_by) VALUES ($1, $2) ON CONFLICT (word) DO NOTHING",
                word, added_by
            )
    
    async def get_bad_words(self) -> List[str]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("SELECT word FROM bad_words")
            return [row["word"] for row in rows]
    
    async def remove_bad_word(self, word: str):
        async with self.pool.acquire() as conn:
            await conn.execute("DELETE FROM bad_words WHERE word = $1", word)