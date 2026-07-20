"""
Модуль проверки цитат для защиты от галлюцинаций LLM.

Проверяет, что извлеченные значения действительно присутствуют
в исходном тексте документа.
"""

import re
from typing import Optional

from loguru import logger


class CitationChecker:
    """
    Проверяет наличие извлеченных значений в исходном тексте.

    Защищает от галлюцинаций LLM путем верификации каждого
    извлеченного поля через поиск в исходном документе.
    """

    def __init__(self, fuzzy_threshold: float = 0.8):
        """
        Args:
            fuzzy_threshold: Порог для нечеткого сравнения (0.0 - 1.0)
        """
        self.fuzzy_threshold = fuzzy_threshold

    def check_field(
        self, field_name: str, extracted_value: Optional[str], raw_text: str
    ) -> tuple[bool, str]:
        """
        Проверяет наличие извлеченного значения в исходном тексте.

        Args:
            field_name: Название поля
            extracted_value: Извлеченное значение
            raw_text: Исходный текст документа

        Returns:
            (найдено, сообщение об ошибке)
        """
        if extracted_value is None:
            return True, ""

        # Очищаем значения для сравнения
        value_str = str(extracted_value).strip()
        text_lower = raw_text.lower()
        value_lower = value_str.lower()

        # 1. Прямое вхождение
        if value_lower in text_lower:
            return True, ""

        # 2. Поиск без пробелов
        value_no_spaces = re.sub(r"\s+", "", value_lower)
        text_no_spaces = re.sub(r"\s+", "", text_lower)
        if value_no_spaces in text_no_spaces:
            return True, ""

        # 3. Поиск отдельных слов (для составных значений)
        words = value_lower.split()
        if len(words) > 1:
            found_words = sum(
                1 for word in words if len(word) > 2 and word in text_lower
            )
            if found_words / len(words) >= self.fuzzy_threshold:
                logger.debug(
                    f"Fuzzy match for '{field_name}': "
                    f"{found_words}/{len(words)} words found"
                )
                return True, ""

        # 4. Поиск числа в тексте (для сумм)
        if field_name in ("payment_amount", "amount"):
            try:
                amount = float(value_str)
                # Ищем число рядом с обозначением валюты
                amount_patterns = [
                    rf"{re.escape(value_str)}\s*(?:руб|rub|usd|eur)",
                    rf"(?:сумма|amount|total)\D*{re.escape(value_str)}",
                ]
                for pattern in amount_patterns:
                    if re.search(pattern, text_lower):
                        return True, ""
            except ValueError:
                pass

        # 5. Поиск даты в разных форматах
        if field_name in ("transaction_date", "date"):
            date_formats = [
                value_str,
                value_str.replace("-", "."),
                value_str.replace(".", "/"),
            ]
            for date_fmt in date_formats:
                if date_fmt in text_lower:
                    return True, ""

        error_msg = (
            f"Citation check failed for '{field_name}': "
            f"'{value_str}' not found in source text"
        )
        logger.warning(error_msg)
        return False, error_msg

    def validate_extraction(
        self, extracted_data: dict, raw_text: str
    ) -> tuple[bool, list[str]]:
        """
        Проверяет все поля извлеченных данных.

        Args:
            extracted_data: Словарь с извлеченными данными
            raw_text: Исходный текст документа

        Returns:
            (все_поля_валидны, список_ошибок)
        """
        errors = []

        fields_to_check = {
            "client_name": extracted_data.get("client_name"),
            "payment_amount": extracted_data.get("payment_amount"),
            "transaction_date": extracted_data.get("transaction_date"),
        }

        for field_name, value in fields_to_check.items():
            found, error = self.check_field(field_name, value, raw_text)
            if not found:
                errors.append(error)

        return len(errors) == 0, errors

    def extract_citation(
        self, value: str, raw_text: str, context_chars: int = 50
    ) -> Optional[str]:
        """
        Извлекает цитату из текста с контекстом вокруг значения.

        Args:
            value: Искомое значение
            raw_text: Исходный текст
            context_chars: Количество символов контекста

        Returns:
            Строка с цитатой или None
        """
        if not value:
            return None

        value_lower = value.lower()
        text_lower = raw_text.lower()

        # Ищем позицию значения в тексте
        pos = text_lower.find(value_lower)
        if pos == -1:
            # Пробуем без пробелов
            value_compact = re.sub(r"\s+", "", value_lower)
            text_compact = re.sub(r"\s+", "", text_lower)
            pos = text_compact.find(value_compact)
            if pos == -1:
                return None

        # Извлекаем контекст
        start = max(0, pos - context_chars)
        end = min(len(raw_text), pos + len(value) + context_chars)

        citation = raw_text[start:end].strip()

        # Добавляем маркеры обрезки
        if start > 0:
            citation = "..." + citation
        if end < len(raw_text):
            citation = citation + "..."

        return citation
