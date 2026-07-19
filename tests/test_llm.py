"""
Скрипт для тестирования LLM интеграции.

Проверяет:
- Доступность провайдеров
- Синхронную генерацию
- Обработку ошибок
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from llm import LLMFactory
from config.settings import config


def test_factory():
    """Тест фабрики LLM клиентов."""
    print("\n" + "="*60)
    print("ТЕСТИРОВАНИЕ LLM ФАБРИКИ")
    print("="*60)

    print(f"\nРежим работы: {config.llm.mode}")
    print(f"Ollama URL: {config.llm.ollama_base_url}")
    print(f"Ollama модель: {config.llm.ollama_model}")
    print(f"OpenAI API ключ: {'✓' if config.llm.openai_api_key else '✗'}")

    factory = LLMFactory()
    status = factory.get_status()

    print(f"\nДоступные провайдеры: {status['available_providers']}")

    for name, info in status['clients'].items():
        print(f"\n{name}:")
        print(f"  Модель: {info['model']}")
        print(f"  Температура: {info['temperature']}")
        print(f"  Класс: {info['type']}")

    return factory


def test_ollama_generation(factory):
    """Тест генерации через Ollama."""
    print("\n" + "="*60)
    print("ТЕСТИРОВАНИЕ OLLAMA ГЕНЕРАЦИИ")
    print("="*60)

    client = factory.get_client("ollama")

    if client is None:
        print("❌ Ollama клиент недоступен")
        return

    print(f"\nМодель: {client.model_name}")
    print(f"URL: {client.base_url}")

    # Проверка соединения
    if not client.check_connection():
        print("❌ Нет соединения с Ollama")
        return

    print("✓ Соединение установлено")

    # Проверка модели
    if client.is_model_available():
        print(f"✓ Модель {client.model_name} доступна")
    else:
        print(f"⚠ Модель {client.model_name} не найдена")
        return

    # Тестовая генерация
    test_prompt = """
    Извлеки данные из текста:

    Платёжное поручение № 1234
    Дата: 19.07.2026
    Плательщик: ООО "Тестовая компания"
    Сумма: 15000.50 руб.
    Клиент: Иванов Иван Иванович

    Верни JSON с полями: client_name, payment_amount, transaction_date
    """

    print(f"\nОтправка тестового запроса...")

    response = client.generate_sync(
        prompt=test_prompt,
        system_prompt="Ты - ETL парсер. Извлекай данные точно как в тексте."
    )

    if response.is_success:
        print(f"✓ Ответ получен за {response.response_time:.2f}с")
        print(f"  Токенов: {response.tokens_used}")
        print(f"  Длина ответа: {len(response.content)} символов")
        print(f"\nОтвет:\n{response.content[:500]}")
    else:
        print(f"❌ Ошибка: {response.error}")


def test_openai_generation(factory):
    """Тест генерации через OpenAI."""
    print("\n" + "="*60)
    print("ТЕСТИРОВАНИЕ OPENAI ГЕНЕРАЦИИ")
    print("="*60)

    client = factory.get_client("openai")

    if client is None:
        print("❌ OpenAI клиент недоступен")
        return

    print(f"\nМодель: {client.model_name}")

    # Тестовая генерация
    test_prompt = "Скажи 'Привет, я работаю!' и больше ничего."

    print(f"\nОтправка тестового запроса...")

    response = client.generate_sync(
        prompt=test_prompt,
        max_tokens=50
    )

    if response.is_success:
        print(f"✓ Ответ получен за {response.response_time:.2f}с")
        print(f"  Токенов: {response.tokens_used}")
        print(f"  Ответ: {response.content}")
    else:
        print(f"❌ Ошибка: {response.error}")


def main():
    """Главная функция тестирования."""
    factory = test_factory()

    # Тестируем Ollama (если доступен)
    test_ollama_generation(factory)

    # Тестируем OpenAI (если доступен)
    if "openai" in factory.get_available_providers():
        test_openai_generation(factory)

    print("\n" + "="*60)
    print("ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("="*60)


if __name__ == "__main__":
    main()
