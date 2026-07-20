"""
Основной ETL пайплайн.

Объединяет:
1. Извлечение текста (preprocessor)
2. LLM парсинг (llm)
3. Валидацию данных (validator)
4. Сохранение результатов

Использование:
    python -m pipeline.cli --input document.pdf
"""

from .cli import main, process_file, build_etl_prompt

__all__ = ['main', 'process_file', 'build_etl_prompt']
