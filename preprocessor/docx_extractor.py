"""
Экстрактор для Microsoft Word документов (.docx).

Извлекает:
- Основной текст документа
- Текст из таблиц
- Текст из колонтитулов (опционально)
"""

from pathlib import Path
from typing import Set, List
import docx
from loguru import logger
from .base import BaseExtractor, ExtractionResult


class DOCXExtractor(BaseExtractor):
    """Экстрактор для Word документов."""

    SUPPORTED_FORMATS: Set[str] = {'.docx'}

    def supports_format(self, file_path: Path) -> bool:
        """Проверяет, является ли файл документом Word."""
        return file_path.suffix.lower() in self.SUPPORTED_FORMATS

    def extract_paragraphs(self, doc: docx.Document) -> List[str]:
        """
        Извлекает текст из параграфов документа.

        Args:
            doc: Объект документа Word

        Returns:
            Список текстов параграфов
        """
        paragraphs = []

        for para in doc.paragraphs:
            if para.text.strip():  # Пропускаем пустые параграфы
                # Сохраняем информацию о стиле для структурирования
                if para.style.name.startswith('Heading'):
                    paragraphs.append(f"\n## {para.text}\n")
                else:
                    paragraphs.append(para.text)

        return paragraphs

    def extract_tables(self, doc: docx.Document) -> List[str]:
        """
        Извлекает текст из таблиц документа.

        Args:
            doc: Объект документа Word

        Returns:
            Список текстовых представлений таблиц
        """
        tables = []

        for i, table in enumerate(doc.tables):
            table_text = []
            table_text.append(f"\n--- Таблица {i+1} ---\n")

            for row in table.rows:
                row_cells = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_cells.append(cell_text)

                if row_cells:
                    table_text.append(" | ".join(row_cells))

            tables.append("\n".join(table_text))

        return tables

    def extract_headers_footers(self, doc: docx.Document) -> List[str]:
        """
        Извлекает текст из колонтитулов.

        Args:
            doc: Объект документа Word

        Returns:
            Список текстов из колонтитулов
        """
        headers_footers = []

        for section in doc.sections:
            # Извлекаем верхний колонтитул
            if section.header and section.header.paragraphs:
                for para in section.header.paragraphs:
                    if para.text.strip():
                        headers_footers.append(f"[Header] {para.text}")

            # Извлекаем нижний колонтитул
            if section.footer and section.footer.paragraphs:
                for para in section.footer.paragraphs:
                    if para.text.strip():
                        headers_footers.append(f"[Footer] {para.text}")

        return headers_footers

    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Извлекает текст из Word документа.

        Args:
            file_path: Путь к файлу .docx

        Returns:
            ExtractionResult с извлеченным текстом
        """
        import time
        start_time = time.time()
        errors = []
        metadata = self.get_file_metadata(file_path)
        all_text_parts = []

        try:
            if not file_path.exists():
                raise FileNotFoundError(f"Файл не найден: {file_path}")

            # Открываем документ
            doc = docx.Document(file_path)

            logger.debug(f"Открыт документ: {len(doc.paragraphs)} параграфов, "
                        f"{len(doc.tables)} таблиц, "
                        f"{len(doc.sections)} секций")

            # Извлекаем основной текст
            paragraphs = self.extract_paragraphs(doc)
            all_text_parts.extend(paragraphs)
            logger.debug(f"Извлечено {len(paragraphs)} параграфов")

            # Извлекаем таблицы
            tables = self.extract_tables(doc)
            all_text_parts.extend(tables)
            logger.debug(f"Извлечено {len(tables)} таблиц")

            # Извлекаем колонтитулы
            headers = self.extract_headers_footers(doc)
            all_text_parts.extend(headers)
            logger.debug(f"Извлечено {len(headers)} колонтитулов")

            # Объединяем весь текст
            full_text = "\n\n".join(all_text_parts)

            # Очищаем текст
            cleaned_text = self.clean_text(full_text)

            metadata.update({
                'paragraphs_count': len(paragraphs),
                'tables_count': len(tables),
                'headers_footers_count': len(headers),
                'text_length_original': len(full_text),
                'text_length_cleaned': len(cleaned_text)
            })

            logger.info(
                f"Успешно извлечен текст из {file_path.name}: "
                f"{len(cleaned_text)} символов"
            )

        except Exception as e:
            error_msg = f"Ошибка при обработке DOCX файла {file_path}: {e}"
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
