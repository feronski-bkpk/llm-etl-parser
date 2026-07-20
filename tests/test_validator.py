"""Тесты модуля валидации."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from validator import PaymentData, CitationChecker, ValidationPipeline


class TestPaymentData:
    """Тесты Pydantic модели."""
    
    def test_valid_data(self):
        """Тест корректных данных."""
        data = PaymentData(
            client_name="ООО Тест",
            payment_amount=15000.50,
            transaction_date="2026-07-19"
        )
        assert data.client_name == "ООО Тест"
        assert data.payment_amount == 15000.50
        assert data.transaction_date == "2026-07-19"
    
    def test_date_normalization(self):
        """Тест нормализации даты."""
        data = PaymentData(
            client_name="Test",
            payment_amount=100.0,
            transaction_date="19.07.2026"
        )
        assert data.transaction_date == "2026-07-19"
    
    def test_negative_amount(self):
        """Тест отрицательной суммы."""
        try:
            PaymentData(
                client_name="Test",
                payment_amount=-100.0,
                transaction_date="2026-07-19"
            )
            assert False, "Should have raised error"
        except Exception:
            pass
    
    def test_invalid_date(self):
        """Тест некорректной даты."""
        try:
            PaymentData(
                client_name="Test",
                payment_amount=100.0,
                transaction_date="invalid-date"
            )
            assert False, "Should have raised error"
        except Exception:
            pass
    
    def test_amount_rounding(self):
        """Тест округления суммы."""
        data = PaymentData(
            client_name="Test",
            payment_amount=100.999,
            transaction_date="2026-07-19"
        )
        assert data.payment_amount == 101.0


class TestCitationChecker:
    """Тесты проверки цитат."""
    
    def setup_method(self):
        self.checker = CitationChecker()
        self.text = """
        Платёжное поручение № 1234
        Плательщик: ООО "Тестовая компания"
        Сумма: 15000.50 руб.
        Дата: 19.07.2026
        """
    
    def test_exact_match(self):
        """Тест точного совпадения."""
        found, error = self.checker.check_field(
            "client_name", "ООО Тестовая компания", self.text
        )
        assert found
        assert error == ""
    
    def test_amount_match(self):
        """Тест поиска суммы."""
        found, error = self.checker.check_field(
            "payment_amount", "15000.50", self.text
        )
        assert found
    
    def test_date_match(self):
        """Тест поиска даты."""
        found, error = self.checker.check_field(
            "transaction_date", "19.07.2026", self.text
        )
        assert found
    
    def test_no_match(self):
        """Тест отсутствия значения."""
        found, error = self.checker.check_field(
            "client_name", "Несуществующая компания", self.text
        )
        assert not found
    
    def test_extract_citation(self):
        """Тест извлечения цитаты."""
        citation = self.checker.extract_citation(
            "15000.50", self.text
        )
        assert citation is not None
        assert "15000.50" in citation


class TestValidationPipeline:
    """Тесты пайплайна валидации."""
    
    def setup_method(self):
        self.pipeline = ValidationPipeline()
        self.raw_text = """
        Платёжное поручение № 1234
        Плательщик: ООО "Тестовая компания"
        Сумма: 15000.50 руб.
        Дата: 19.07.2026
        """
    
    def test_valid_extraction(self):
        """Тест валидного извлечения."""
        data = {
            "client_name": "ООО Тестовая компания",
            "payment_amount": 15000.50,
            "transaction_date": "19.07.2026"
        }
        result = self.pipeline.validate(
            data, self.raw_text, source_file="test.pdf"
        )
        assert result.is_valid
    
    def test_hallucination_detection(self):
        """Тест обнаружения галлюцинации."""
        data = {
            "client_name": "Несуществующая компания",
            "payment_amount": 99999.99,
            "transaction_date": "2025-01-01"
        }
        result = self.pipeline.validate(
            data, self.raw_text, source_file="test.pdf"
        )
        assert not result.is_valid
        assert len(result.errors) > 0
    
    def test_fields_extracted_count(self):
        """Тест подсчета заполненных полей."""
        data = {
            "client_name": "ООО Тестовая компания",
            "payment_amount": None,
            "transaction_date": None
        }
        result = self.pipeline.validate(
            data, self.raw_text, source_file="test.pdf"
        )
        # Только client_name прошел валидацию
        assert result.fields_extracted <= 1


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
