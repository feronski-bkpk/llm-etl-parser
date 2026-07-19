"""
Модуль препроцессинга для извлечения текста из различных форматов документов.

Поддерживаемые форматы:
- TXT: Текстовые файлы
- PDF: PDF документы (текстовые и сканированные)
- DOCX: Microsoft Word документы
- XLSX/CSV: Электронные таблицы
- PNG/JPG/JPEG: Изображения с OCR

Основной интерфейс:
    from preprocessor import ExtractorManager

    manager = ExtractorManager()
    result = manager.extract_from_file(Path("document.pdf"))
    print(result.text)
"""

from .base import BaseExtractor, ExtractionResult
from .extractor_manager import ExtractorManager
from .txt_extractor import TXTExtractor
from .pdf_extractor import PDFExtractor
from .docx_extractor import DOCXExtractor
from .spreadsheet_extractor import SpreadsheetExtractor
from .image_extractor import ImageExtractor

__all__ = [
    'BaseExtractor',
    'ExtractionResult',
    'ExtractorManager',
    'TXTExtractor',
    'PDFExtractor',
    'DOCXExtractor',
    'SpreadsheetExtractor',
    'ImageExtractor'
]

__version__ = '1.0.0'
