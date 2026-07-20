"""
Расширенные тесты для модуля препроцессинга.

Включает:
- Тестирование всех экстракторов
- Проверку корректности извлечения
- Тестирование производительности
- Тестирование обработки ошибок
"""

import pytest
import time
from pathlib import Path
from typing import Dict, Any
import pandas as pd
from preprocessor import (
    ExtractorManager,
    TXTExtractor,
    PDFExtractor,
    DOCXExtractor,
    SpreadsheetExtractor,
    ImageExtractor,
    ExtractionResult
)
from tests.generate_test_data import TestDataGenerator


@pytest.fixture(scope="session")
def test_data_dir(tmp_path_factory):
    """
    Фикстура для создания тестовых данных.

    Создает временную директорию с тестовыми файлами всех форматов.
    """
    test_dir = tmp_path_factory.mktemp("test_data")
    generator = TestDataGenerator(test_dir)
    generator.generate_all_test_files()
    return test_dir


@pytest.fixture
def extractor_manager():
    """Фикстура для менеджера экстракции."""
    return ExtractorManager()


@pytest.fixture
def sample_text_file(test_data_dir):
    """Фикстура для текстового файла."""
    return test_data_dir / "test_document.txt"


@pytest.fixture
def sample_pdf_file(test_data_dir):
    """Фикстура для PDF файла."""
    return test_data_dir / "test_document.pdf"


@pytest.fixture
def sample_docx_file(test_data_dir):
    """Фикстура для DOCX файла."""
    return test_data_dir / "test_document.docx"


@pytest.fixture
def sample_excel_file(test_data_dir):
    """Фикстура для Excel файла."""
    return test_data_dir / "test_data.xlsx"


@pytest.fixture
def sample_csv_file(test_data_dir):
    """Фикстура для CSV файла."""
    return test_data_dir / "test_data.csv"


@pytest.fixture
def sample_image_file(test_data_dir):
    """Фикстура для файла изображения."""
    return test_data_dir / "test_image.png"


class TestTXTextractor:
    """Тесты для TXT экстрактора."""

    def test_supports_format(self):
        """Тест поддержки форматов."""
        extractor = TXTExtractor()
        assert extractor.supports_format(Path("test.txt"))
        assert extractor.supports_format(Path("test.TXT"))
        assert not extractor.supports_format(Path("test.pdf"))

    def test_extract_text(self, sample_text_file):
        """Тест извлечения текста."""
        extractor = TXTExtractor()
        result = extractor.extract(sample_text_file)

        assert isinstance(result, ExtractionResult)
        assert not result.is_empty
        assert len(result.text) > 0
        assert not result.used_ocr
        assert result.extraction_time > 0

    def test_extract_content_validation(self, sample_text_file):
        """Тест валидации содержимого."""
        extractor = TXTExtractor()
        result = extractor.extract(sample_text_file)

        # Проверяем наличие ключевых слов в извлеченном тексте
        assert "Платёжное поручение" in result.text or "платеж" in result.text.lower()
        assert "Сумма" in result.text or "сумма" in result.text.lower()
        assert "Клиент" in result.text or "клиент" in result.text.lower()

    def test_extract_nonexistent_file(self):
        """Тест обработки несуществующего файла."""
        extractor = TXTExtractor()
        with pytest.raises(FileNotFoundError):
            extractor.extract(Path("nonexistent.txt"))

    def test_extract_empty_file(self, tmp_path):
        """Тест обработки пустого файла."""
        empty_file = tmp_path / "empty.txt"
        empty_file.write_text("")

        extractor = TXTExtractor()
        result = extractor.extract(empty_file)

        assert result.is_empty
        assert len(result.text) == 0


class TestPDFExtractor:
    """Тесты для PDF экстрактора."""

    def test_supports_format(self):
        """Тест поддержки форматов."""
        extractor = PDFExtractor()
        assert extractor.supports_format(Path("test.pdf"))
        assert extractor.supports_format(Path("test.PDF"))
        assert not extractor.supports_format(Path("test.txt"))

    def test_extract_text(self, sample_pdf_file):
        """Тест извлечения текста из PDF."""
        extractor = PDFExtractor()
        result = extractor.extract(sample_pdf_file)

        assert isinstance(result, ExtractionResult)
        assert len(result.text) > 0
        assert result.extraction_time > 0

    def test_extract_content_validation(self, sample_pdf_file):
        """Тест валидации содержимого PDF."""
        extractor = PDFExtractor()
        result = extractor.extract(sample_pdf_file)

        # Проверяем наличие ключевых данных
        assert "Платёжное" in result.text or "payment" in result.text.lower()

    def test_scanned_pdf_detection(self, sample_pdf_file):
        """Тест определения типа PDF."""
        extractor = PDFExtractor()
        is_scanned = extractor.is_scanned_pdf(sample_pdf_file)

        # Наш сгенерированный PDF должен быть текстовым, не сканированным
        assert isinstance(is_scanned, bool)


class TestDOCXExtractor:
    """Тесты для DOCX экстрактора."""

    def test_supports_format(self):
        """Тест поддержки форматов."""
        extractor = DOCXExtractor()
        assert extractor.supports_format(Path("test.docx"))
        assert extractor.supports_format(Path("test.DOCX"))
        assert not extractor.supports_format(Path("test.doc"))  # Старый формат не поддерживается

    def test_extract_text(self, sample_docx_file):
        """Тест извлечения текста из DOCX."""
        extractor = DOCXExtractor()
        result = extractor.extract(sample_docx_file)

        assert isinstance(result, ExtractionResult)
        assert not result.is_empty
        assert len(result.text) > 0

    def test_extract_tables(self, sample_docx_file):
        """Тест извлечения таблиц из DOCX."""
        extractor = DOCXExtractor()
        result = extractor.extract(sample_docx_file)

        # В DOCX должна быть таблица
        assert "Плательщик" in result.text
        assert "Получатель" in result.text


class TestSpreadsheetExtractor:
    """Тесты для экстрактора таблиц."""

    def test_supports_format(self):
        """Тест поддержки форматов."""
        extractor = SpreadsheetExtractor()
        assert extractor.supports_format(Path("test.xlsx"))
        assert extractor.supports_format(Path("test.csv"))
        assert not extractor.supports_format(Path("test.txt"))

    def test_extract_excel(self, sample_excel_file):
        """Тест извлечения данных из Excel."""
        extractor = SpreadsheetExtractor()
        result = extractor.extract(sample_excel_file)

        assert isinstance(result, ExtractionResult)
        assert not result.is_empty
        assert "Платежи" in result.text or "payment" in result.text.lower()

    def test_extract_csv(self, sample_csv_file):
        """Тест извлечения данных из CSV."""
        extractor = SpreadsheetExtractor()
        result = extractor.extract(sample_csv_file)

        assert isinstance(result, ExtractionResult)
        assert not result.is_empty
        assert "client_name" in result.text or "клиент" in result.text.lower()

    def test_dataframe_conversion(self, tmp_path):
        """Тест конвертации DataFrame в текст."""
        extractor = SpreadsheetExtractor()

        # Создаем тестовый DataFrame
        df = pd.DataFrame({
            'client_name': ['Company A', 'Company B'],
            'payment_amount': [1000.50, 2000.75],
            'transaction_date': ['2024-01-01', '2024-01-02']
        })

        text = extractor.dataframe_to_text(df)

        assert "Company A" in text
        assert "1000.50" in text
        assert "transaction_date" in text


class TestImageExtractor:
    """Тесты для экстрактора изображений."""

    def test_supports_format(self):
        """Тест поддержки форматов."""
        extractor = ImageExtractor()
        assert extractor.supports_format(Path("test.png"))
        assert extractor.supports_format(Path("test.jpg"))
        assert extractor.supports_format(Path("test.jpeg"))
        assert not extractor.supports_format(Path("test.txt"))

    def test_extract_text(self, sample_image_file):
        """Тест OCR извлечения текста из изображения."""
        extractor = ImageExtractor()
        result = extractor.extract(sample_image_file)

        assert isinstance(result, ExtractionResult)
        assert result.used_ocr == True
        # Не требуем непустой текст, так как OCR может не распознать

    def test_image_preprocessing(self, sample_image_file):
        """Тест предобработки изображения."""
        from PIL import Image
        extractor = ImageExtractor()

        image = Image.open(sample_image_file)
        processed = extractor.preprocess_for_ocr(image)

        assert isinstance(processed, Image.Image)
        assert processed.size == image.size  # Размер должен сохраниться


class TestExtractorManager:
    """Тесты для менеджера экстракции."""

    def test_single_file_extraction(self, extractor_manager, sample_text_file):
        """Тест извлечения из одного файла."""
        result = extractor_manager.extract_from_file(sample_text_file)

        assert result is not None
        assert isinstance(result, ExtractionResult)
        assert len(result.text) > 0

    def test_directory_extraction(self, extractor_manager, test_data_dir):
        """Тест извлечения из директории."""
        results = extractor_manager.extract_from_directory(test_data_dir)

        assert len(results) > 0
        assert all(isinstance(r, ExtractionResult) for r in results.values())

    def test_unsupported_format(self, extractor_manager, tmp_path):
        """Тест обработки неподдерживаемого формата."""
        file_path = tmp_path / "test.xyz"
        file_path.write_text("test content")

        result = extractor_manager.extract_from_file(file_path)
        assert result is None

    def test_statistics(self, extractor_manager, test_data_dir):
        """Тест сбора статистики."""
        results = extractor_manager.extract_from_directory(test_data_dir)
        stats = extractor_manager.get_statistics(results)

        assert 'total_files' in stats
        assert stats['total_files'] > 0
        assert 'successful' in stats
        assert 'total_chars' in stats

    def test_performance(self, extractor_manager, sample_text_file):
        """Тест производительности."""
        start_time = time.time()
        result = extractor_manager.extract_from_file(sample_text_file)
        end_time = time.time()

        processing_time = end_time - start_time

        # Обработка должна занимать меньше 5 секунд
        assert processing_time < 5.0
        assert result.extraction_time > 0


class TestExtractionResult:
    """Тесты для класса ExtractionResult."""

    def test_empty_detection(self):
        """Тест определения пустого результата."""
        result = ExtractionResult(
            text="",
            metadata={},
            used_ocr=False,
            extraction_time=0.1
        )
        assert result.is_empty

    def test_error_detection(self):
        """Тест определения ошибок."""
        result = ExtractionResult(
            text="test",
            metadata={},
            used_ocr=False,
            extraction_time=0.1,
            errors=["Test error"]
        )
        assert result.has_errors
        assert len(result.errors) == 1

    def test_text_truncation(self):
        """Тест обрезания текста."""
        from config.settings import config

        long_text = "x" * (config.preprocessor.max_text_length + 1000)
        result = ExtractionResult(
            text=long_text,
            metadata={},
            used_ocr=False,
            extraction_time=0.1
        )

        assert len(result.text) <= config.preprocessor.max_text_length


class TestEncodingHandling:
    """Тесты для обработки различных кодировок."""

    def test_utf8_encoding(self, tmp_path):
        """Тест обработки UTF-8."""
        file_path = tmp_path / "utf8_test.txt"
        content = "Привет, мир! Платёжное поручение №1234"
        file_path.write_text(content, encoding='utf-8')

        extractor = TXTExtractor()
        result = extractor.extract(file_path)

        assert "Платёжное" in result.text

    def test_cp1251_encoding(self, tmp_path):
        """Тест обработки CP1251."""
        file_path = tmp_path / "cp1251_test.txt"
        content = "Тестовый документ с суммой 15000 рублей"
        file_path.write_text(content, encoding='cp1251')

        extractor = TXTExtractor()
        result = extractor.extract(file_path)

        assert len(result.text) > 0
