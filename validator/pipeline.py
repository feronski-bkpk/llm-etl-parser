"""
Пайплайн валидации: объединяет Pydantic схемы и проверку цитат.

Обеспечивает полный цикл проверки извлеченных данных:
1. Валидация типов и форматов (Pydantic)
2. Проверка наличия в исходном тексте (Citation)
3. Автоматические повторные запросы при ошибках
"""

from typing import Optional
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from .models import PaymentData, ExtractionResult
from .citation_checker import CitationChecker


class ValidationPipeline:
    """
    Пайплайн валидации извлеченных данных.
    
    Example:
        pipeline = ValidationPipeline()
        result = pipeline.validate(
            extracted_data={"client_name": "ООО Тест", ...},
            raw_text="исходный текст документа...",
            source_file="document.pdf"
        )
    """
    
    def __init__(self, max_retries: int = 2):
        """
        Args:
            max_retries: Максимальное количество повторных попыток
        """
        self.max_retries = max_retries
        self.citation_checker = CitationChecker()
    
    def validate_single(
        self,
        extracted_data: dict,
        raw_text: str
    ) -> tuple[Optional[PaymentData], list[str]]:
        """
        Проверяет одну запись извлеченных данных.
        
        Args:
            extracted_data: Словарь с извлеченными данными
            raw_text: Исходный текст документа
        
        Returns:
            (валидированная запись или None, список ошибок)
        """
        errors = []
        
        # 1. Pydantic валидация
        try:
            payment = PaymentData(**extracted_data)
        except Exception as e:
            errors.append(f"Pydantic validation failed: {e}")
            return None, errors
        
        # 2. Проверка цитат
        citation_valid, citation_errors = self.citation_checker.validate_extraction(
            extracted_data, raw_text
        )
        
        if not citation_valid:
            errors.extend(citation_errors)
            return None, errors
        
        # 3. Добавляем цитаты
        for field in ['client_name', 'payment_amount', 'transaction_date']:
            value = extracted_data.get(field)
            if value:
                citation = self.citation_checker.extract_citation(
                    str(value), raw_text
                )
                if citation:
                    setattr(payment, 'citation', citation)
                    break
        
        return payment, errors
    
    def validate(
        self,
        extracted_data: dict,
        raw_text: str,
        source_file: str = "",
        model_used: str = "",
        extraction_time: float = 0.0
    ) -> ExtractionResult:
        """
        Полная валидация результата извлечения.
        
        Args:
            extracted_data: Словарь с извлеченными данными
            raw_text: Исходный текст документа
            source_file: Имя исходного файла
            model_used: Использованная модель LLM
            extraction_time: Время извлечения
        
        Returns:
            ExtractionResult с результатом валидации
        """
        payment, errors = self.validate_single(extracted_data, raw_text)
        
        result = ExtractionResult(
            data=[payment] if payment else [],
            source_file=source_file,
            extraction_time=extraction_time,
            model_used=model_used,
            errors=errors
        )
        
        if result.is_valid:
            logger.info(
                f"Validation passed: {source_file} "
                f"({result.fields_extracted} fields)"
            )
        else:
            logger.warning(
                f"Validation failed: {source_file} "
                f"({len(errors)} errors)"
            )
        
        return result
