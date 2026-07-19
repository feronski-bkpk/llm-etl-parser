"""
Базовый модуль для интеграции с LLM.

Определяет абстрактный интерфейс для всех LLM провайдеров
и общую логику обработки запросов.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Type
from dataclasses import dataclass
from pydantic import BaseModel
from loguru import logger
from config.settings import config


@dataclass
class LLMResponse:
    """
    Результат запроса к LLM.

    Attributes:
        content: Текстовый ответ модели
        model_name: Название использованной модели
        provider: Провайдер (ollama, openai)
        tokens_used: Количество использованных токенов
        response_time: Время ответа в секундах
        raw_response: Сырой ответ от API
        error: Ошибка, если была
    """
    content: str
    model_name: str
    provider: str
    tokens_used: int = 0
    response_time: float = 0.0
    raw_response: Any = None
    error: Optional[str] = None

    @property
    def is_success(self) -> bool:
        """Проверяет, успешен ли запрос."""
        return self.error is None and len(self.content) > 0


class BaseLLMClient(ABC):
    """
    Абстрактный базовый класс для LLM клиентов.

    Все конкретные клиенты должны наследоваться от этого класса
    и реализовывать метод generate().
    """

    def __init__(self, model_name: str, temperature: float = 0.0):
        """
        Инициализация клиента.

        Args:
            model_name: Название модели
            temperature: Температура генерации (0.0 для детерминизма)
        """
        self.model_name = model_name
        self.temperature = temperature
        self.logger = logger.bind(client=self.__class__.__name__)

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Генерирует ответ от LLM.

        Args:
            prompt: Текстовый запрос
            system_prompt: Системный промпт
            max_tokens: Максимальное количество токенов в ответе
            **kwargs: Дополнительные параметры

        Returns:
            LLMResponse с ответом модели

        Raises:
            Exception: При ошибке соединения или генерации
        """
        pass

    @abstractmethod
    def generate_sync(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Синхронная версия generate().

        Args:
            prompt: Текстовый запрос
            system_prompt: Системный промпт
            max_tokens: Максимальное количество токенов в ответе
            **kwargs: Дополнительные параметры

        Returns:
            LLMResponse с ответом модели
        """
        pass

    def prepare_messages(
        self,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> list:
        """
        Подготавливает сообщения для отправки в LLM.

        Args:
            prompt: Пользовательский запрос
            system_prompt: Системный промпт

        Returns:
            Список сообщений в формате API
        """
        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        messages.append({
            "role": "user",
            "content": prompt
        })

        return messages

    def estimate_tokens(self, text: str) -> int:
        """
        Приблизительно оценивает количество токенов в тексте.

        Args:
            text: Текст для оценки

        Returns:
            Примерное количество токенов
        """
        # Грубая оценка: 1 токен ≈ 4 символа для английского
        # Для русского может быть больше
        return len(text) // 3

    def log_response(self, response: LLMResponse):
        """
        Логирует результат запроса.

        Args:
            response: Ответ от LLM
        """
        if response.is_success:
            self.logger.info(
                f"[{response.provider}:{response.model_name}] "
                f"Ответ получен за {response.response_time:.2f}с, "
                f"токенов: {response.tokens_used}, "
                f"длина ответа: {len(response.content)} символов"
            )
        else:
            self.logger.error(
                f"[{response.provider}:{response.model_name}] "
                f"Ошибка: {response.error}"
            )
