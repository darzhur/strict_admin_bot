import re
from typing import List, Set
from loguru import logger


class BadWordFilter:
    def __init__(self, bad_words: Set[str] = None):
        self.bad_words = bad_words or set()
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Компиляция регулярных выражений"""
        self.patterns = []
        for word in self.bad_words:
            # Создаём паттерн с учётом возможных вариаций
            escaped = re.escape(word)
            pattern = re.compile(escaped, re.IGNORECASE)
            self.patterns.append(pattern)
    
    def update_words(self, bad_words: Set[str]):
        """Обновление списка слов"""
        self.bad_words = bad_words
        self._compile_patterns()
    
    def check_message(self, text: str) -> bool:
        """Проверка сообщения на наличие запрещённых слов"""
        if not text:
            return False
        
        for pattern in self.patterns:
            if pattern.search(text):
                return True
        return False
    
    def censor_message(self, text: str) -> str:
        """Цензурирование сообщения"""
        if not text:
            return text
        
        result = text
        for pattern in self.patterns:
            result = pattern.sub(lambda m: "*" * len(m.group()), result)
        return result
    
    def get_matched_words(self, text: str) -> List[str]:
        """Получение списка найденных запрещённых слов"""
        if not text:
            return []
        
        matched = []
        for pattern in self.patterns:
            matches = pattern.findall(text)
            matched.extend(matches)
        return matched