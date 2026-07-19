"""
Клиент для работы с Ollama (локальные LLM).

Поддерживает:
- Синхронные и асинхронные запросы
- Потоковую генерацию
- Получение списка доступных моделей
- Управление моделями (загрузка, удаление)
"""

import time
import json
from typing import Optional, Dict, Any, List
import requests
from loguru import logger
from .base import BaseLLMClient, LLMResponse


class OllamaClient(BaseLLMClient):
    """
    Клиент для работы с Ollama API.

    Example:
        client = OllamaClient(model_name="llama3")
        response = client.generate_sync("Привет, как дела?")
        print(response.content)
    """

    def __init__(
        self,
        model_name: str = "llama3",
        base_url: str = "http://localhost:11434",
        temperature: float = 0.0,
        timeout: int = 120
    ):
        """
        Инициализация клиента Ollama.

        Args:
            model_name: Название модели (llama3, mistral, qwen2.5 и др.)
            base_url: URL Ollama сервера
            temperature: Температура генерации
            timeout: Таймаут запроса в секундах
        """
        super().__init__(model_name, temperature)
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.api_generate = f"{self.base_url}/api/generate"
        self.api_chat = f"{self.base_url}/api/chat"
        self.api_list = f"{self.base_url}/api/tags"

        self.logger.info(
            f"Инициализирован Ollama клиент: {model_name} ({base_url})"
        )

    def check_connection(self) -> bool:
        """
        Проверяет соединение с Ollama сервером.

        Returns:
            True если сервер доступен
        """
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=5
            )
            if response.status_code == 200:
                models = response.json().get('models', [])
                self.logger.info(
                    f"Ollama сервер доступен. "
                    f"Доступно моделей: {len(models)}"
                )
                return True
            return False
        except Exception as e:
            self.logger.warning(f"Ollama сервер недоступен: {e}")
            return False

    def list_models(self) -> List[Dict[str, Any]]:
        """
        Получает список доступных моделей.

        Returns:
            Список моделей с метаданными
        """
        try:
            response = requests.get(self.api_list, timeout=10)
            if response.status_code == 200:
                return response.json().get('models', [])
            return []
        except Exception as e:
            self.logger.error(f"Ошибка получения списка моделей: {e}")
            return []

    def is_model_available(self) -> bool:
        """
        Проверяет, доступна ли указанная модель.

        Returns:
            True если модель доступна
        """
        models = self.list_models()
        for model in models:
            if model.get('name') == self.model_name or \
               model.get('name') == f"{self.model_name}:latest":
                return True
        return False

    def generate_sync(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Синхронная генерация ответа через Ollama.
        """
        start_time = time.time()

        try:
            # Проверяем соединение
            if not self.check_connection():
                raise ConnectionError("Ollama сервер недоступен")

            # Проверяем наличие модели
            if not self.is_model_available():
                self.logger.warning(
                    f"Модель {self.model_name} не найдена. "
                    f"Попытка автоматической загрузки..."
                )
                self.pull_model()

            # Формируем запрос
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                    "num_predict": max_tokens or 256,  # Ограничиваем длину ответа
                }
            }

            if system_prompt:
                payload["system"] = system_prompt

            # Добавляем keep_alive чтобы модель не выгружалась
            payload["keep_alive"] = "5m"

            # Отправляем запрос
            self.logger.debug(f"Отправка запроса к Ollama: {len(prompt)} символов")

            # Используем увеличенный таймаут для первого запроса (модель может загружаться)
            timeout = kwargs.get('timeout', self.timeout)

            response = requests.post(
                self.api_generate,
                json=payload,
                timeout=timeout
            )

            response.raise_for_status()
            result = response.json()

            # Извлекаем ответ
            content = result.get('response', '')

            # Оцениваем количество токенов
            tokens_used = result.get('eval_count', 0)

            response_time = time.time() - start_time

            llm_response = LLMResponse(
                content=content,
                model_name=self.model_name,
                provider="ollama",
                tokens_used=tokens_used,
                response_time=response_time,
                raw_response=result
            )

            self.log_response(llm_response)
            return llm_response

        except requests.exceptions.Timeout:
            error_msg = f"Таймаут запроса к Ollama (>{self.timeout}с). Возможно, модель слишком большая для системы."
            self.logger.error(error_msg)
            return LLMResponse(
                content="",
                model_name=self.model_name,
                provider="ollama",
                response_time=time.time() - start_time,
                error=error_msg
            )
        except Exception as e:
            error_msg = f"Ошибка запроса к Ollama: {e}"
            self.logger.error(error_msg)
            return LLMResponse(
                content="",
                model_name=self.model_name,
                provider="ollama",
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
        Асинхронная генерация ответа через Ollama.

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

    def pull_model(self) -> bool:
        """
        Загружает модель в Ollama.

        Returns:
            True если загрузка успешна
        """
        try:
            self.logger.info(f"Загрузка модели {self.model_name}...")

            response = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": self.model_name},
                timeout=300  # Долгий таймаут для загрузки
            )

            if response.status_code == 200:
                self.logger.info(f"Модель {self.model_name} успешно загружена")
                return True
            else:
                self.logger.error(
                    f"Ошибка загрузки модели: {response.status_code}"
                )
                return False

        except Exception as e:
            self.logger.error(f"Ошибка загрузки модели: {e}")
            return False

    def generate_with_structured_output(
        self,
        prompt: str,
        output_schema: type,
        system_prompt: Optional[str] = None,
        max_retries: int = 2
    ) -> Optional[Dict[str, Any]]:
        """
        Генерирует ответ и пытается распарсить его по схеме.

        Args:
            prompt: Текстовый запрос
            output_schema: Pydantic модель для валидации
            system_prompt: Системный промпт
            max_retries: Максимальное количество попыток

        Returns:
            Словарь с данными или None при ошибке
        """
        import json

        # Добавляем инструкцию вернуть JSON
        json_instruction = (
            f"\n\nВАЖНО: Верни ответ только в формате JSON, "
            f"соответствующий следующей схеме:\n"
            f"{output_schema.model_json_schema()}\n"
            f"Не добавляй пояснений, только JSON."
        )

        full_prompt = prompt + json_instruction

        for attempt in range(max_retries + 1):
            response = self.generate_sync(full_prompt, system_prompt)

            if not response.is_success:
                self.logger.warning(
                    f"Попытка {attempt + 1}: ошибка генерации"
                )
                continue

            # Пытаемся извлечь JSON из ответа
            try:
                # Ищем JSON в ответе
                content = response.content.strip()

                # Убираем маркеры Markdown если есть
                if content.startswith("```json"):
                    content = content[7:]
                if content.startswith("```"):
                    content = content[3:]
                if content.endswith("```"):
                    content = content[:-3]

                data = json.loads(content.strip())

                # Валидируем через Pydantic
                validated = output_schema(**data)

                self.logger.info(
                    f"Успешная валидация JSON (попытка {attempt + 1})"
                )
                return validated.model_dump()

            except json.JSONDecodeError as e:
                self.logger.warning(
                    f"Попытка {attempt + 1}: ошибка парсинга JSON: {e}"
                )
            except Exception as e:
                self.logger.warning(
                    f"Попытка {attempt + 1}: ошибка валидации: {e}"
                )

        self.logger.error("Не удалось получить валидный JSON после всех попыток")
        return None
