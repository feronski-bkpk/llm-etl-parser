"""
Pydantic модели для валидации выходных данных ETL парсера.

Определяет структуру извлекаемых данных с проверкой типов,
форматов и бизнес-логики.
"""

from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class PaymentData(BaseModel):
    """
    Модель данных платежного поручения.
    
    Attributes:
        client_name: Наименование клиента/плательщика
        payment_amount: Сумма платежа
        transaction_date: Дата транзакции
        citation: Цитата из исходного текста, подтверждающая извлечение
    """
    
    client_name: Optional[str] = Field(
        default=None,
        description="Наименование клиента или плательщика"
    )
    
    payment_amount: Optional[float] = Field(
        default=None,
        description="Сумма платежа",
        ge=0  # Больше или равно нулю
    )
    
    transaction_date: Optional[str] = Field(
        default=None,
        description="Дата транзакции в формате YYYY-MM-DD"
    )
    
    citation: Optional[str] = Field(
        default=None,
        description="Цитата из исходного текста для верификации"
    )
    
    @field_validator('transaction_date')
    @classmethod
    def validate_date_format(cls, value: str) -> str:
        """
        Проверяет и нормализует формат даты.
        
        Поддерживаемые форматы:
        - YYYY-MM-DD
        - DD.MM.YYYY
        - MM/DD/YYYY
        
        Всегда возвращает YYYY-MM-DD.
        """
        if value is None:
            return value
        
        formats = [
            '%Y-%m-%d',
            '%d.%m.%Y',
            '%m/%d/%Y',
        ]
        
        for fmt in formats:
            try:
                parsed = datetime.strptime(value.strip(), fmt)
                return parsed.strftime('%Y-%m-%d')
            except ValueError:
                continue
        
        raise ValueError(
            f"Date '{value}' does not match supported formats: "
            f"YYYY-MM-DD, DD.MM.YYYY, MM/DD/YYYY"
        )
    
    @field_validator('payment_amount')
    @classmethod
    def validate_amount(cls, value: float) -> float:
        """Проверяет что сумма не отрицательная и округляет до 2 знаков."""
        if value is None:
            return value
        if value < 0:
            raise ValueError(f"Payment amount cannot be negative: {value}")
        return round(value, 2)
    
    @field_validator('client_name')
    @classmethod
    def validate_client_name(cls, value: str) -> str:
        """Очищает и проверяет наименование клиента."""
        if value is None:
            return value
        # Убираем лишние пробелы и кавычки
        cleaned = value.strip().strip('"').strip("'")
        if len(cleaned) < 2:
            raise ValueError(f"Client name too short: '{cleaned}'")
        return cleaned


class ExtractionResult(BaseModel):
    """
    Результат извлечения данных из документа.
    
    Attributes:
        data: Список извлеченных записей
        source_file: Имя исходного файла
        extraction_time: Время извлечения в секундах
        model_used: Использованная модель LLM
        errors: Список ошибок валидации
    """
    
    data: list[PaymentData] = Field(
        default_factory=list,
        description="Извлеченные данные"
    )
    
    source_file: str = Field(
        default="",
        description="Имя исходного файла"
    )
    
    extraction_time: float = Field(
        default=0.0,
        description="Время извлечения в секундах"
    )
    
    model_used: str = Field(
        default="",
        description="Использованная модель LLM"
    )
    
    errors: list[str] = Field(
        default_factory=list,
        description="Ошибки валидации"
    )
    
    @property
    def is_valid(self) -> bool:
        """Проверяет, успешно ли извлечение."""
        return len(self.data) > 0 and len(self.errors) == 0
    
    @property
    def fields_extracted(self) -> int:
        """Количество заполненных полей."""
        if not self.data:
            return 0
        first = self.data[0]
        filled = 0
        if first.client_name:
            filled += 1
        if first.payment_amount is not None:
            filled += 1
        if first.transaction_date:
            filled += 1
        return filled
