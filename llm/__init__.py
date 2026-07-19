"""
Модуль интеграции с LLM (Large Language Models).

Поддерживаемые провайдеры:
- Ollama: Локальные модели (llama3, mistral, qwen2.5 и др.)
- OpenAI: Облачные модели (gpt-4o-mini, gpt-4o и др.)

Основной интерфейс:
    from llm import LLMFactory

    factory = LLMFactory()
    client = factory.get_client()
    response = client.generate_sync("Привет!")
    print(response.content)
"""

from .base import BaseLLMClient, LLMResponse
from .ollama_client import OllamaClient
from .openai_client import OpenAIClient
from .factory import LLMFactory

__all__ = [
    'BaseLLMClient',
    'LLMResponse',
    'OllamaClient',
    'OpenAIClient',
    'LLMFactory'
]

__version__ = '1.0.0'
