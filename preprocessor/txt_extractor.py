"""
Экстрактор для текстовых файлов (.txt).

Обрабатывает:
- Обычные текстовые файлы в различных кодировках
- Автоматическое определение кодировки
"""

from pathlib import Path
from typing import Set
import chardet
from loguru import logger
from .base import BaseExtractor, ExtractionResult


class TXTExtractor(BaseExtractor):
    """Экстрактор для текстовых файлов."""
    
    SUPPORTED_FORMATS: Set[str] = {'.txt', '.text', '.log', '.csv', '.tsv'}
    
    def supports_format(self, file_path: Path) -> bool:
        """
        Проверяет, является ли файл текстовым.
        
        Args:
            file_path: Путь к файлу
        
        Returns:
            True если файл имеет поддерживаемое расширение
        """
        return file_path.suffix.lower() in self.SUPPORTED_FORMATS
    
    def detect_encoding(self, file_path: Path) -> str:
        """
        Автоматически определяет кодировку файла.
        
        Args:
            file_path: Путь к файлу
        
        Returns:
            Название кодировки
        """
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read(10000)  # Читаем первые 10KB для определения
                result = chardet.detect(raw_data)
                encoding = result.get('encoding', 'utf-8')
                confidence = result.get('confidence', 0)
                
                logger.debug(
                    f"Определена кодировка {encoding} с уверенностью {confidence:.2%}"
                )
                return encoding if confidence > 0.7 else 'utf-8'
        except Exception as e:
            logger.warning(f"Ошибка определения кодировки: {e}. Использую utf-8")
            return 'utf-8'
    
    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Извлекает текст из текстового файла.
        
        Args:
            file_path: Путь к текстовому файлу
        
        Returns:
            ExtractionResult с извлеченным текстом
        
        Raises:
            FileNotFoundError: Если файл не найден
        """
        import time
        start_time = time.time()
        errors = []
        
        # Проверяем существование файла ДО создания метаданных
        if not file_path.exists():
            raise FileNotFoundError(f"Файл не найден: {file_path}")
        
        metadata = self.get_file_metadata(file_path)
        
        try:
            # Определяем кодировку
            encoding = self.detect_encoding(file_path)
            
            # Читаем файл
            with open(file_path, 'r', encoding=encoding) as f:
                text = f.read()
            
            # Очищаем текст
            cleaned_text = self.clean_text(text)
            
            metadata.update({
                'encoding': encoding,
                'text_length_original': len(text),
                'text_length_cleaned': len(cleaned_text)
            })
            
            logger.info(
                f"Успешно извлечен текст из {file_path.name}: "
                f"{len(cleaned_text)} символов"
            )
            
        except Exception as e:
            error_msg = f"Ошибка при извлечении текста из {file_path}: {e}"
            logger.error(error_msg)
            errors.append(error_msg)
            cleaned_text = ""
        
        extraction_time = time.time() - start_time
        
        return ExtractionResult(
            text=cleaned_text,
            metadata=metadata,
            used_ocr=False,
            extraction_time=extraction_time,
            errors=errors
        )
