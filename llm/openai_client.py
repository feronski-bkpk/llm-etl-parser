"""
Клиент для работы с OpenAI API.

Поддерживает:
- Синхронные и асинхронные запросы
- Structured Outputs через Instructor
- Автоматические повторные попытки
- Обработку ошибок API
"""

import os
import time
from typing import Optional, Dict, Any, Type
from openai import OpenAI
from loguru import logger
from .base import BaseLLMClient, LLMResponse


class OpenAIClient(BaseLLMClient):
    """
    Клиент для работы с OpenAI API.

    Example:
        client = OpenAIClient(model_name="gpt-4o-mini")
        response = client.generate_sync("Привет, как дела?")
        print(response.content)
    """

    def __init__(
        self,
        model_name: str = "gpt-4o-mini",
        api_key: Optional[str] = None,
        temperature: float = 0.0,
        max_tokens: int = 2000
    ):
        """
        Инициализация клиента OpenAI.

        Args:
            model_name: Название модели
            api_key: API ключ (если None, берется из окружения)
            temperature: Температура генерации
            max_tokens: Максимальное количество токенов в ответе
        """
        super().__init__(model_name, temperature)

        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "API ключ OpenAI не найден. "
                "Установите переменную OPENAI_API_KEY или передайте api_key"
            )

        self.max_tokens = max_tokens
        self.client = OpenAI(api_key=self.api_key)

        self.logger.info(
            f"Инициализирован OpenAI клиент: {model_name}"
        )

    def check_connection(self) -> bool:
        """
        Проверяет соединение с OpenAI API.

        Returns:
            True если API доступен
        """
        try:
            # Простой тестовый запрос
            response = self.client.models.list()
            self.logger.info("OpenAI API доступен")
            return True
        except Exception as e:
            self.logger.warning(f"OpenAI API недоступен: {e}")
            return False

    def generate_sync(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Синхронная генерация ответа через OpenAI API.

        Args:
            prompt: Текстовый запрос
            system_prompt: Системный промпт
            max_tokens: Максимальное количество токенов
            **kwargs: Дополнительные параметры

        Returns:
            LLMResponse с ответом модели
        """
        start_time = time.time()

        try:
            # Формируем сообщения
            messages = self.prepare_messages(prompt, system_prompt)

            # Отправляем запрос
            self.logger.debug(
                f"Отправка запроса к OpenAI: {len(prompt)} символов"
            )

            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                **kwargs
            )

            # Извлекаем ответ
            choice = response.choices[0]
            content = choice.message.content or ""

            # Получаем информацию о токенах
            tokens_used = response.usage.total_tokens if response.usage else 0

            response_time = time.time() - start_time

            llm_response = LLMResponse(
                content=content,
                model_name=self.model_name,
                provider="openai",
                tokens_used=tokens_used,
                response_time=response_time,
                raw_response=response
            )

            self.log_response(llm_response)
            return llm_response

        except Exception as e:
            error_msg = f"Ошибка запроса к OpenAI: {e}"
            self.logger.error(error_msg)
            return LLMResponse(
                content="",
                model_name=self.model_name,
                provider="openai",
                response_time=time.time() - start_time,
                error=error_msg
            )

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Асинхронная генерация ответа через OpenAI API.

        Args:
            prompt: Текстовый запрос
            system_prompt: Системный промпт
            max_tokens: Максимальное количество токенов
            **kwargs: Дополнительные параметры

        Returns:
            LLMResponse с ответом модели
        """
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.generate_sync(prompt, system_prompt, max_tokens, **kwargs)
        )

    def generate_with_instructor(
        self,
        prompt: str,
        response_model: Type,
        system_prompt: Optional[str] = None,
        max_retries: int = 2
    ) -> Optional[Any]:
        """
        Генерирует ответ с принудительной валидацией через Instructor.

        Args:
            prompt: Текстовый запрос
            response_model: Pydantic модель для валидации
            system_prompt: Системный промпт
            max_retries: Максимальное количество попыток

        Returns:
            Экземпляр response_model или None при ошибке
        """
        try:
            import instructor

            # Патчим клиент для работы с Instructor
            client = instructor.from_openai(self.client)

            # Формируем сообщения
            messages = self.prepare_messages(prompt, system_prompt)

            # Отправляем запрос с принудительной валидацией
            response = client.chat.completions.create(
                model=self.model_name,
                response_model=response_model,
                messages=messages,
                temperature=self.temperature,
                max_retries=max_retries,
                max_tokens=self.max_tokens
            )

            self.logger.info(
                f"Успешная генерация с валидацией через Instructor"
            )
            return response

        except ImportError:
            self.logger.error(
                "Библиотека instructor не установлена. "
                "Установите: pip install instructor"
            )
            return None
        except Exception as e:
            self.logger.error(f"Ошибка Instructor: {e}")
            return None
