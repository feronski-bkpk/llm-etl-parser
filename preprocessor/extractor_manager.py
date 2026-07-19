"""
Менеджер экстракции текста из различных форматов файлов.

Автоматически выбирает подходящий экстрактор на основе типа файла.
"""

from pathlib import Path
from typing import Optional, Dict
from loguru import logger

from .base import BaseExtractor, ExtractionResult
from .txt_extractor import TXTExtractor
from .pdf_extractor import PDFExtractor
from .docx_extractor import DOCXExtractor
from .spreadsheet_extractor import SpreadsheetExtractor
from .image_extractor import ImageExtractor


class ExtractorManager:
    """Менеджер экстракции с единым интерфейсом."""
    
    # Приоритет экстракторов (первый совпавший используется)
    EXTRACTOR_ORDER = [
        PDFExtractor,       # .pdf
        DOCXExtractor,      # .docx
        SpreadsheetExtractor,  # .xlsx, .xls
        ImageExtractor,     # .png, .jpg, .jpeg, .tiff, .bmp, .gif
        TXTExtractor,       # .txt, .csv, .tsv, .log, .text (в последнюю очередь)
    ]
    
    def __init__(self):
        """Инициализация менеджера."""
        self.extractors = {}
        self._init_extractors()
    
    def _init_extractors(self):
        """Регистрирует экстракторы в порядке приоритета."""
        for extractor_class in self.EXTRACTOR_ORDER:
            extractor = extractor_class()
            for fmt in extractor.SUPPORTED_FORMATS:
                if fmt not in self.extractors:  # Не перезаписываем уже зарегистрированные
                    self.extractors[fmt] = extractor
    
    def get_extractor(self, file_path: Path) -> Optional[BaseExtractor]:
        """Возвращает подходящий экстрактор для файла."""
        ext = file_path.suffix.lower()
        return self.extractors.get(ext)
    
    def extract_from_file(self, file_path: Path) -> Optional[ExtractionResult]:
        """Извлекает текст из одного файла."""
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return None
        
        extractor = self.get_extractor(file_path)
        if extractor is None:
            logger.error(f"Unsupported format: {file_path.suffix}")
            return None
        
        try:
            import time
            start = time.time()
            result = extractor.extract(file_path)
            elapsed = time.time() - start
            
            if result.is_empty:
                logger.warning(f"Empty text: {file_path.name}")
            else:
                logger.info(f"Extracted: {file_path.name} ({len(result.text)} chars, {elapsed:.2f}s)")
            
            return result
        except Exception as e:
            logger.error(f"Extraction failed: {file_path.name} - {e}")
            return ExtractionResult(
                text="",
                metadata={'filename': file_path.name, 'error': str(e)},
                errors=[str(e)]
            )
    
    def extract_from_directory(self, dir_path: Path, recursive: bool = False) -> Dict[Path, ExtractionResult]:
        """Извлекает текст из всех поддерживаемых файлов в директории."""
        results = {}
        
        if not dir_path.is_dir():
            logger.error(f"Directory not found: {dir_path}")
            return results
        
        pattern = "**/*" if recursive else "*"
        files = [f for f in dir_path.glob(pattern) if f.is_file()]
        
        for file_path in files:
            result = self.extract_from_file(file_path)
            if result is not None:
                results[file_path] = result
        
        return results
    
    def get_statistics(self, results: Dict[Path, ExtractionResult]) -> Dict:
        """Собирает статистику по результатам."""
        if not results:
            return {}
        
        successful = sum(1 for r in results.values() if not r.is_empty)
        total_chars = sum(len(r.text) for r in results.values())
        total_time = sum(r.extraction_time for r in results.values())
        
        return {
            'total_files': len(results),
            'successful': successful,
            'empty': len(results) - successful,
            'total_chars': total_chars,
            'avg_chars': total_chars // max(successful, 1),
            'total_time': round(total_time, 3),
            'ocr_used': sum(1 for r in results.values() if r.used_ocr)
        }
