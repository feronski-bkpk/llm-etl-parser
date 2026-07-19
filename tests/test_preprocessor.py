"""
Тесты для модуля препроцессинга.
"""

import pytest
from pathlib import Path
from preprocessor import ExtractorManager
from preprocessor.base import ExtractionResult


@pytest.fixture
def extractor_manager():
    """Фикстура для создания менеджера экстракции."""
    return ExtractorManager()


@pytest.fixture
def test_data_dir():
    """Фикстура для пути к тестовым данным."""
    return Path(__file__).parent / "test_data"


class TestExtractorManager:
    """Тесты для ExtractorManager."""

    def test_initialization(self, extractor_manager):
        """Тест инициализации менеджера."""
        assert extractor_manager is not None
        assert len(extractor_manager.extractors) > 0

    def test_unsupported_format(self, extractor_manager, tmp_path):
        """Тест обработки неподдерживаемого формата."""
        # Создаем файл с неподдерживаемым расширением
        file_path = tmp_path / "test.xyz"
        file_path.write_text("test content")

        result = extractor_manager.extract_from_file(file_path)
        assert result is None

    def test_file_not_found(self, extractor_manager):
        """Тест обработки несуществующего файла."""
        result = extractor_manager.extract_from_file(Path("nonexistent.txt"))
        assert result is None


class TestExtractionResult:
    """Тесты для ExtractionResult."""

    def test_empty_text(self):
        """Тест с пустым текстом."""
        result = ExtractionResult(
            text="",
            metadata={},
            used_ocr=False,
            extraction_time=0.1
        )
        assert result.is_empty
        assert not result.has_errors

    def test_text_truncation(self):
        """Тест обрезания длинного текста."""
        long_text = "x" * 30000  # Больше чем max_text_length
        result = ExtractionResult(
            text=long_text,
            metadata={},
            used_ocr=False,
            extraction_time=0.1
        )
        # Проверяем, что текст обрезан до максимальной длины
        from config.settings import config
        assert len(result.text) <= config.preprocessor.max_text_length
