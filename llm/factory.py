"""
Фабрика для создания LLM клиентов.

Автоматически выбирает подходящего провайдера на основе конфигурации.
Поддерживает режимы: local_only, cloud_only, hybrid
"""

from typing import Optional, List, Dict, Any
from loguru import logger
from config.settings import config
from .base import BaseLLMClient
from .ollama_client import OllamaClient
from .openai_client import OpenAIClient


class LLMFactory:
    """
    Фабрика для создания и управления LLM клиентами.

    Example:
        factory = LLMFactory()
        client = factory.get_client()  # Автовыбор на основе конфига
        response = client.generate_sync("Привет!")
    """

    def __init__(self):
        """Инициализация фабрики."""
        self.clients: Dict[str, BaseLLMClient] = {}
        self.logger = logger.bind(factory="LLMFactory")

        # Инициализируем доступных клиентов
        self._init_clients()

    def _init_clients(self):
        """Инициализирует клиентов на основе конфигурации."""
        mode = config.llm.mode

        if mode in ["local_only", "hybrid"]:
            try:
                ollama_client = OllamaClient(
                    model_name=config.llm.ollama_model,
                    base_url=config.llm.ollama_base_url,
                    temperature=config.llm.ollama_temperature,
                    timeout=config.llm.ollama_timeout
                )

                if ollama_client.check_connection():
                    self.clients["ollama"] = ollama_client
                    self.logger.info("Ollama клиент готов")
                else:
                    self.logger.warning(
                        "Ollama сервер недоступен. "
                        "Локальные модели не будут использоваться."
                    )
            except Exception as e:
                self.logger.warning(f"Ошибка инициализации Ollama: {e}")

        if mode in ["cloud_only", "hybrid"]:
            try:
                if config.llm.openai_api_key:
                    openai_client = OpenAIClient(
                        model_name=config.llm.openai_model,
                        api_key=config.llm.openai_api_key,
                        temperature=config.llm.openai_temperature,
                        max_tokens=config.llm.openai_max_tokens
                    )
                    self.clients["openai"] = openai_client
                    self.logger.info("OpenAI клиент готов")
                else:
                    self.logger.warning(
                        "API ключ OpenAI не найден. "
                        "Облачные модели не будут использоваться."
                    )
            except Exception as e:
                self.logger.warning(f"Ошибка инициализации OpenAI: {e}")

        if not self.clients:
            self.logger.error(
                "Нет доступных LLM клиентов! "
                "Проверьте конфигурацию и соединение."
            )

    def get_client(self, provider: Optional[str] = None) -> Optional[BaseLLMClient]:
        """
        Возвращает клиента по провайдеру или приоритетного.

        Args:
            provider: Название провайдера (ollama, openai) или None для автовыбора

        Returns:
            LLM клиент или None
        """
        if provider and provider in self.clients:
            return self.clients[provider]

        # Приоритет: локальный Ollama, затем OpenAI
        if "ollama" in self.clients:
            self.logger.debug("Выбран Ollama (приоритет локальных моделей)")
            return self.clients["ollama"]

        if "openai" in self.clients:
            self.logger.debug("Выбран OpenAI")
            return self.clients["openai"]

        self.logger.error("Нет доступных клиентов")
        return None

    def get_available_providers(self) -> List[str]:
        """
        Возвращает список доступных провайдеров.

        Returns:
            Список названий провайдеров
        """
        return list(self.clients.keys())

    def get_status(self) -> Dict[str, Any]:
        """
        Возвращает статус всех клиентов.

        Returns:
            Словарь с информацией о состоянии клиентов
        """
        status = {
            "mode": config.llm.mode,
            "available_providers": self.get_available_providers(),
            "clients": {}
        }

        for name, client in self.clients.items():
            status["clients"][name] = {
                "model": client.model_name,
                "temperature": client.temperature,
                "type": client.__class__.__name__
            }

        return status
