"""
Модуль конфигурации LLM-driven ETL парсера.

Содержит все настройки проекта с поддержкой переменных окружения.
Следует принципу единственной ответственности - только конфигурация.
"""

import os
from pathlib import Path
from typing import Literal, Optional
from dataclasses import dataclass, field
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
load_dotenv()


@dataclass
class LLMConfig:
    """Конфигурация для LLM провайдеров."""

    # Режим работы: local_only, cloud_only, hybrid
    mode: Literal["local_only", "cloud_only", "hybrid"] = "hybrid"

    # Настройки для локальных моделей (Ollama)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:0.5b"
    ollama_temperature: float = 0.0
    ollama_timeout: int = 300  # секунд

    # Настройки для облачных моделей (OpenAI)
    openai_api_key: Optional[str] = field(default_factory=lambda: os.getenv("OPENAI_API_KEY"))
    openai_model: str = "gpt-4o-mini"
    openai_temperature: float = 0.0
    openai_max_tokens: int = 2000

    # Общие настройки
    max_retries: int = 2  # количество повторных попыток при ошибке валидации
    context_window: int = 20000  # максимальная длина контекста в символах


@dataclass
class PreprocessorConfig:
    """Конфигурация для модуля препроцессинга."""

    # Настройки OCR
    tesseract_cmd: str = "tesseract"  # путь к tesseract, если не в PATH
    ocr_language: str = "eng+rus"  # языки для распознавания
    ocr_dpi: int = 300  # качество конвертации PDF в изображения

    # Лимиты текста
    max_text_length: int = 20000  # максимальная длина извлеченного текста

    # Поддерживаемые форматы
    supported_formats: tuple = (
        '.pdf', '.xlsx', '.xls', '.csv',
        '.png', '.jpg', '.jpeg', '.txt', '.docx'
    )


@dataclass
class ValidatorConfig:
    """Конфигурация для модуля валидации."""

    # Требования к полям
    required_fields: tuple = (
        'client_name',
        'payment_amount',
        'transaction_date'
    )

    # Допустимые форматы дат
    date_formats: tuple = (
        '%Y-%m-%d',
        '%d.%m.%Y',
        '%m/%d/%Y'
    )

    # Минимальная допустимая сумма
    min_payment_amount: float = 0.0

    # Строгость проверки цитат
    citation_fuzzy_threshold: float = 0.8  # порог для fuzzy matching


@dataclass
class BenchmarkConfig:
    """Конфигурация для бенчмаркинга."""

    benchmark_data_dir: Path = field(default_factory=lambda: Path("data/benchmark"))
    output_dir: Path = field(default_factory=lambda: Path("output/benchmark_results"))
    metrics: tuple = ('precision', 'recall', 'f1_score', 'time_seconds')


@dataclass
class AppConfig:
    """Главный класс конфигурации приложения."""

    # Корневые пути
    base_dir: Path = field(default_factory=lambda: Path(__file__).parent.parent)
    input_dir: Path = field(default_factory=lambda: Path("data/input"))
    output_dir: Path = field(default_factory=lambda: Path("data/output"))
    logs_dir: Path = field(default_factory=lambda: Path("logs"))

    # Подконфигурации - используем default_factory
    llm: LLMConfig = field(default_factory=LLMConfig)
    preprocessor: PreprocessorConfig = field(default_factory=PreprocessorConfig)
    validator: ValidatorConfig = field(default_factory=ValidatorConfig)
    benchmark: BenchmarkConfig = field(default_factory=BenchmarkConfig)

    # Настройки логирования
    log_level: str = "INFO"
    log_format: str = "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
    log_rotation: str = "1 day"
    log_retention: str = "7 days"

    def __post_init__(self):
        """Создание необходимых директорий."""
        for dir_path in [self.input_dir, self.output_dir, self.logs_dir]:
            Path(self.base_dir / dir_path).mkdir(parents=True, exist_ok=True)


# Создаем синглтон конфигурации
config = AppConfig()
