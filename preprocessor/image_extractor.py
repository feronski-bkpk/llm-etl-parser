"""
Экстрактор для изображений с OCR.

Поддерживает:
- Различные форматы изображений (PNG, JPG, JPEG, TIFF, BMP)
- Предварительную обработку для улучшения распознавания
- Многоязычное распознавание
"""

from pathlib import Path
from typing import Set
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
from loguru import logger
from config.settings import config
from .base import BaseExtractor, ExtractionResult


class ImageExtractor(BaseExtractor):
    """Экстрактор для изображений с OCR распознаванием."""

    SUPPORTED_FORMATS: Set[str] = {'.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.gif'}

    def __init__(self):
        """Инициализация экстрактора изображений."""
        super().__init__()
        # Настройка tesseract если указан путь в конфиге
        if config.preprocessor.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = config.preprocessor.tesseract_cmd

    def supports_format(self, file_path: Path) -> bool:
        """Проверяет, является ли файл изображением."""
        return file_path.suffix.lower() in self.SUPPORTED_FORMATS

    def preprocess_for_ocr(self, image: Image) -> Image:
        """
        Предварительная обработка изображения для улучшения OCR.

        Методы обработки:
        1. Конвертация в оттенки серого
        2. Повышение контрастности
        3. Увеличение резкости
        4. Бинаризация (при необходимости)
        5. Удаление шума

        Args:
            image: Исходное изображение

        Returns:
            Обработанное изображение
        """
        try:
            # Конвертация в оттенки серого
            if image.mode != 'L':
                image = image.convert('L')

            # Повышение контрастности
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(2.0)

            # Увеличение резкости
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(2.0)

            # Увеличение яркости (если слишком темное)
            enhancer = ImageEnhance.Brightness(image)
            image = enhancer.enhance(1.2)

            # Применение медианного фильтра для удаления шума
            image = image.filter(ImageFilter.MedianFilter(size=3))

            return image

        except Exception as e:
            logger.warning(f"Ошибка при обработке изображения: {e}")
            return image

    def extract_text_with_multiple_settings(self, image: Image) -> str:
        """
        Пробует распознать текст с разными настройками для лучшего результата.

        Args:
            image: Изображение для распознавания

        Returns:
            Распознанный текст
        """
        results = []

        # Пробуем разные режимы сегментации
        psm_modes = [3, 6, 4]  # Full auto, Uniform block, Single column

        for psm in psm_modes:
            try:
                text = pytesseract.image_to_string(
                    image,
                    lang=config.preprocessor.ocr_language,
                    config=f'--psm {psm}'
                )
                results.append(text)
                logger.debug(f"PSM {psm}: {len(text)} символов")
            except Exception as e:
                logger.warning(f"Ошибка OCR с PSM {psm}: {e}")

        # Выбираем результат с максимальной длиной текста
        if results:
            best_result = max(results, key=len)
            return best_result

        return ""

    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Извлекает текст из изображения с помощью OCR.

        Args:
            file_path: Путь к файлу изображения

        Returns:
            ExtractionResult с распознанным текстом
        """
        import time
        start_time = time.time()
        errors = []
        metadata = self.get_file_metadata(file_path)

        try:
            if not file_path.exists():
                raise FileNotFoundError(f"Изображение не найдено: {file_path}")

            # Открываем изображение
            image = Image.open(file_path)

            # Получаем информацию об изображении
            metadata.update({
                'image_size': image.size,
                'image_mode': image.mode,
                'image_format': image.format
            })

            logger.info(
                f"Обработка изображения {file_path.name}: "
                f"{image.size[0]}x{image.size[1]}, {image.mode}"
            )

            # Предобработка для улучшения OCR
            processed_image = self.preprocess_for_ocr(image)

            # Распознавание текста
            text = self.extract_text_with_multiple_settings(processed_image)

            # Очищаем текст
            cleaned_text = self.clean_text(text)

            metadata.update({
                'text_length_original': len(text),
                'text_length_cleaned': len(cleaned_text),
                'ocr_confidence': 'unknown'  # Можно добавить через image_to_data
            })

            if len(cleaned_text.strip()) > 0:
                logger.info(
                    f"Успешно распознан текст из {file_path.name}: "
                    f"{len(cleaned_text)} символов"
                )
            else:
                logger.warning(f"Текст не распознан на изображении {file_path.name}")
                errors.append("OCR не распознал текст на изображении")

        except Exception as e:
            error_msg = f"Ошибка при обработке изображения {file_path}: {e}"
            logger.error(error_msg)
            errors.append(error_msg)
            cleaned_text = ""

        extraction_time = time.time() - start_time

        return ExtractionResult(
            text=cleaned_text,
            metadata=metadata,
            used_ocr=True,
            extraction_time=extraction_time,
            errors=errors
        )
