"""
Экстрактор для PDF файлов.

Поддерживает:
- Текстовые PDF (извлечение через pypdf)
- Сканированные PDF (OCR через pytesseract)
- Автоматическое определение необходимости OCR
"""

from pathlib import Path
from typing import Set, List
import tempfile
import pypdf
from pdf2image import convert_from_path
import pytesseract
from PIL import Image
from loguru import logger
from config.settings import config
from .base import BaseExtractor, ExtractionResult


class PDFExtractor(BaseExtractor):
    """Экстрактор для PDF файлов с поддержкой OCR."""

    SUPPORTED_FORMATS: Set[str] = {'.pdf'}

    def __init__(self):
        """Инициализация PDF экстрактора."""
        super().__init__()
        # Настройка tesseract если указан путь в конфиге
        if config.preprocessor.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = config.preprocessor.tesseract_cmd

    def supports_format(self, file_path: Path) -> bool:
        """Проверяет, является ли файл PDF."""
        return file_path.suffix.lower() in self.SUPPORTED_FORMATS

    def is_scanned_pdf(self, file_path: Path) -> bool:
        """
        Определяет, является ли PDF сканированным (требуется OCR).

        Args:
            file_path: Путь к PDF файлу

        Returns:
            True если PDF сканированный и требует OCR
        """
        try:
            with open(file_path, 'rb') as f:
                reader = pypdf.PdfReader(f)

                # Проверяем первые несколько страниц
                total_text = ""
                pages_to_check = min(3, len(reader.pages))

                for i in range(pages_to_check):
                    page = reader.pages[i]
                    text = page.extract_text()
                    if text:
                        total_text += text

                # Если текст очень короткий, скорее всего это скан
                is_scanned = len(total_text.strip()) < 100

                logger.debug(
                    f"PDF {file_path.name}: "
                    f"текст {len(total_text)} символов, "
                    f"скан: {is_scanned}"
                )

                return is_scanned

        except Exception as e:
            logger.warning(f"Ошибка при проверке PDF: {e}. Предполагаем скан.")
            return True

    def extract_text_from_text_pdf(self, file_path: Path) -> tuple[str, list]:
        """
        Извлекает текст из текстового PDF.

        Args:
            file_path: Путь к PDF файлу

        Returns:
            Кортеж (текст, список ошибок)
        """
        text_parts = []
        errors = []

        try:
            with open(file_path, 'rb') as f:
                reader = pypdf.PdfReader(f)
                metadata = reader.metadata

                logger.info(f"PDF содержит {len(reader.pages)} страниц")

                for i, page in enumerate(reader.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                            logger.debug(f"Страница {i}: извлечено {len(page_text)} символов")
                    except Exception as e:
                        errors.append(f"Ошибка на странице {i}: {e}")
                        logger.warning(f"Не удалось извлечь текст со страницы {i}")

        except Exception as e:
            errors.append(f"Ошибка чтения PDF: {e}")
            logger.error(f"Ошибка при работе с PDF файлом: {e}")

        return '\n\n'.join(text_parts), errors

    def extract_text_with_ocr(self, file_path: Path) -> tuple[str, list]:
        """
        Извлекает текст из PDF с помощью OCR.

        Args:
            file_path: Путь к PDF файлу

        Returns:
            Кортеж (текст, список ошибок)
        """
        text_parts = []
        errors = []
        temp_dir = None

        try:
            # Конвертируем PDF в изображения
            logger.info(f"Запуск OCR для файла {file_path.name}")

            images = convert_from_path(
                file_path,
                dpi=config.preprocessor.ocr_dpi,
                first_page=1,
                last_page=None  # Все страницы
            )

            logger.info(f"PDF конвертирован в {len(images)} изображений")

            # Распознаем текст на каждом изображении
            for i, image in enumerate(images, 1):
                try:
                    # Предварительная обработка изображения
                    processed_image = self.preprocess_image(image)

                    # OCR распознавание
                    text = pytesseract.image_to_string(
                        processed_image,
                        lang=config.preprocessor.ocr_language,
                        config='--psm 3'  # Fully automatic page segmentation
                    )

                    if text.strip():
                        text_parts.append(text)
                        logger.debug(f"Страница {i}: распознано {len(text)} символов")
                    else:
                        logger.warning(f"Страница {i}: текст не распознан")

                except Exception as e:
                    errors.append(f"OCR ошибка на странице {i}: {e}")
                    logger.error(f"Ошибка OCR на странице {i}: {e}")

        except Exception as e:
            errors.append(f"Ошибка конвертации PDF: {e}")
            logger.error(f"Ошибка при OCR обработке PDF: {e}")

        return '\n\n'.join(text_parts), errors

    def preprocess_image(self, image: Image) -> Image:
        """
        Предварительная обработка изображения для улучшения OCR.

        Args:
            image: Изображение PIL

        Returns:
            Обработанное изображение
        """
        try:
            # Конвертация в оттенки серого
            if image.mode != 'L':
                image = image.convert('L')

            # Увеличение контрастности (простой метод)
            from PIL import ImageEnhance
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(2.0)

            # Увеличение резкости
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(2.0)

            return image

        except Exception as e:
            logger.warning(f"Ошибка при预处理 изображения: {e}")
            return image

    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Извлекает текст из PDF файла.

        Args:
            file_path: Путь к PDF файлу

        Returns:
            ExtractionResult с извлеченным текстом
        """
        import time
        start_time = time.time()
        errors = []
        metadata = self.get_file_metadata(file_path)

        try:
            if not file_path.exists():
                raise FileNotFoundError(f"PDF файл не найден: {file_path}")

            # Проверяем, нужен ли OCR
            needs_ocr = self.is_scanned_pdf(file_path)

            if needs_ocr:
                logger.info(f"Обнаружен сканированный PDF: {file_path.name}")
                text, ocr_errors = self.extract_text_with_ocr(file_path)
                errors.extend(ocr_errors)
                used_ocr = True
            else:
                logger.info(f"Обработка текстового PDF: {file_path.name}")
                text, extract_errors = self.extract_text_from_text_pdf(file_path)
                errors.extend(extract_errors)
                used_ocr = False

            # Очищаем текст
            cleaned_text = self.clean_text(text)

            metadata.update({
                'used_ocr': used_ocr,
                'text_length_original': len(text),
                'text_length_cleaned': len(cleaned_text),
                'needs_ocr': needs_ocr
            })

            logger.info(
                f"Успешно извлечен текст из {file_path.name}: "
                f"{len(cleaned_text)} символов (OCR: {used_ocr})"
            )

        except Exception as e:
            error_msg = f"Критическая ошибка при обработке PDF {file_path}: {e}"
            logger.error(error_msg)
            errors.append(error_msg)
            cleaned_text = ""
            used_ocr = False

        extraction_time = time.time() - start_time

        return ExtractionResult(
            text=cleaned_text,
            metadata=metadata,
            used_ocr=used_ocr,
            extraction_time=extraction_time,
            errors=errors
        )
