"""
Модуль валидации и защиты от галлюцинаций (Guardrails).

Обеспечивает:
- Проверку типов и форматов через Pydantic
- Верификацию через поиск цитат в исходном тексте
- Автоматические повторные запросы при ошибках

Основной интерфейс:
    from validator import ValidationPipeline
    
    pipeline = ValidationPipeline()
    result = pipeline.validate(
        extracted_data={"client_name": "ООО Тест", ...},
        raw_text="исходный текст...",
        source_file="document.pdf"
    )
    print(result.is_valid)
"""

from .models import PaymentData, ExtractionResult
from .citation_checker import CitationChecker
from .pipeline import ValidationPipeline

__all__ = [
    'PaymentData',
    'ExtractionResult',
    'CitationChecker',
    'ValidationPipeline'
]
