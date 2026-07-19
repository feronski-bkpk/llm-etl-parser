"""
Базовый модуль препроцессинга документов.

Определяет абстрактный интерфейс для всех ридеров документов
и общую логику обработки файлов.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
from loguru import logger
from config.settings import config


@dataclass
class ExtractionResult:
    """
    Результат извлечения текста из документа.

    Attributes:
        text: Извлеченный текст
        metadata: Метаданные документа
        used_ocr: Использовалось ли OCR
        extraction_time: Время извлечения в секундах
        errors: Список ошибок при извлечении
    """
    text: str
    metadata: Dict[str, Any]
    used_ocr: bool = False
    extraction_time: float = 0.0
    errors: list = None

    def __post_init__(self):
        """Инициализация после создания объекта."""
        if self.errors is None:
            self.errors = []
        # Обрезаем текст до максимальной длины
        if len(self.text) > config.preprocessor.max_text_length:
            original_length = len(self.text)
            self.text = self.text[:config.preprocessor.max_text_length]
            logger.debug(
                f"Текст обрезан с {original_length} до {config.preprocessor.max_text_length} символов"
            )

    @property
    def is_empty(self) -> bool:
        """Проверяет, пустой ли текст."""
        return len(self.text.strip()) == 0

    @property
    def has_errors(self) -> bool:
        """Проверяет, были ли ошибки при извлечении."""
        return len(self.errors) > 0


class BaseExtractor(ABC):
    """
    Абстрактный базовый класс для извлечения текста из документов.

    Все конкретные экстракторы должны наследоваться от этого класса
    и реализовывать метод extract().
    """

    def __init__(self):
        """Инициализация экстрактора."""
        self.logger = logger.bind(extractor=self.__class__.__name__)

    @abstractmethod
    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Извлекает текст из документа.

        Args:
            file_path: Путь к файлу для обработки

        Returns:
            ExtractionResult с извлеченным текстом и метаданными

        Raises:
            FileNotFoundError: Если файл не найден
            ValueError: Если формат файла не поддерживается
        """
        pass

    @abstractmethod
    def supports_format(self, file_path: Path) -> bool:
        """
        Проверяет, поддерживает ли экстрактор данный формат файла.

        Args:
            file_path: Путь к файлу

        Returns:
            True если формат поддерживается
        """
        pass

    def get_file_metadata(self, file_path: Path) -> Dict[str, Any]:
        """
        Получает базовые метаданные файла.

        Args:
            file_path: Путь к файлу

        Returns:
            Словарь с метаданными
        """
        try:
            stat = file_path.stat()
            return {
                'filename': file_path.name,
                'extension': file_path.suffix.lower(),
                'size_bytes': stat.st_size,
                'modified_time': stat.st_mtime,
                'created_time': stat.st_ctime,
                'absolute_path': str(file_path.absolute())
            }
        except Exception as e:
            self.logger.error(f"Ошибка при получении метаданных: {e}")
            return {
                'filename': file_path.name,
                'extension': file_path.suffix.lower(),
                'error': str(e)
            }

    def clean_text(self, text: str) -> str:
        """
        Очищает извлеченный текст от лишних пробелов и спецсимволов.

        Args:
            text: Исходный текст

        Returns:
            Очищенный текст
        """
        if not text:
            return ""

        # Заменяем множественные пробелы и переносы строк
        cleaned = ' '.join(text.split())

        # Удаляем специальные символы, которые могут помешать LLM
        replacements = {
            '\u0000': '',  # Null character
            '\u000b': '',  # Vertical tab
            '\u000c': '',  # Form feed
            '\u0085': '',  # Next line
            '\u2028': '\n',  # Line separator
            '\u2029': '\n\n',  # Paragraph separator
        }

        for old, new in replacements.items():
            cleaned = cleaned.replace(old, new)

        # Обрезаем до максимальной длины
        if len(cleaned) > config.preprocessor.max_text_length:
            cleaned = cleaned[:config.preprocessor.max_text_length]
            self.logger.debug(f"Текст обрезан до {config.preprocessor.max_text_length} символов")

        return cleaned
