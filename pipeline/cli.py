"""
CLI интерфейс для ETL пайплайна.

Использование:
    python -m pipeline.cli --input document.pdf
    python -m pipeline.cli --input documents/ --recursive
    python -m pipeline.cli --input document.pdf --provider openai
"""

import sys
import time
import json
from pathlib import Path
from typing import Optional

import click
from loguru import logger

from config.settings import config
from utils.logger import setup_logger
from preprocessor import ExtractorManager
from llm import LLMFactory


@click.command()
@click.option(
    '--input', '-i', 'input_path',
    required=True,
    type=click.Path(exists=True),
    help='Path to file or directory'
)
@click.option(
    '--output', '-o', 'output_dir',
    default=None,
    type=click.Path(),
    help='Output directory (default: data/output)'
)
@click.option(
    '--provider', '-p',
    default=None,
    type=click.Choice(['ollama', 'openai']),
    help='LLM provider (default: auto)'
)
@click.option(
    '--recursive', '-r',
    is_flag=True,
    help='Process directories recursively'
)
@click.option(
    '--no-llm',
    is_flag=True,
    help='Skip LLM processing (extract text only)'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose output'
)
def main(
    input_path: str,
    output_dir: Optional[str],
    provider: Optional[str],
    recursive: bool,
    no_llm: bool,
    verbose: bool
):
    """
    LLM-driven ETL Parser
    
    Извлекает структурированные данные из документов с помощью LLM.
    """
    # Настройка логирования
    setup_logger(console_output=verbose)
    
    input_path = Path(input_path)
    output_dir = Path(output_dir or config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Инициализация компонентов
    extractor = ExtractorManager()
    llm_factory = LLMFactory() if not no_llm else None
    llm_client = llm_factory.get_client(provider) if llm_factory else None
    
    if not no_llm and llm_client is None:
        click.echo("ERROR: No LLM provider available", err=True)
        click.echo("Check your configuration or use --no-llm", err=True)
        sys.exit(1)
    
    # Собираем файлы для обработки
    if input_path.is_file():
        files = [input_path]
    else:
        pattern = "**/*" if recursive else "*"
        files = sorted(input_path.glob(pattern))
        files = [f for f in files if f.is_file()]
    
    if not files:
        click.echo(f"No files found in {input_path}")
        return
    
    click.echo(f"Processing {len(files)} file(s)...")
    
    results = []
    total_start = time.time()
    
    for i, file_path in enumerate(files, 1):
        click.echo(f"\n[{i}/{len(files)}] {file_path.name}")
        
        try:
            result = process_file(
                file_path=file_path,
                extractor=extractor,
                llm_client=llm_client,
                output_dir=output_dir,
                no_llm=no_llm
            )
            results.append(result)
        except Exception as e:
            logger.error(f"Failed to process {file_path.name}: {e}")
            click.echo(f"  ERROR: {e}")
    
    # Итоги
    total_time = time.time() - total_start
    successful = sum(1 for r in results if r.get('status') == 'success')
    
    click.echo(f"\n{'='*50}")
    click.echo(f"Done: {successful}/{len(files)} files processed in {total_time:.1f}s")
    
    if output_dir:
        click.echo(f"Results saved to: {output_dir}")


def process_file(
    file_path: Path,
    extractor: ExtractorManager,
    llm_client,
    output_dir: Path,
    no_llm: bool = False
) -> dict:
    """
    Обрабатывает один файл через полный пайплайн.
    
    Returns:
        Словарь с результатом обработки
    """
    from validator import ValidationPipeline
    
    validator = ValidationPipeline()
    result = {
        'file': str(file_path),
        'status': 'error',
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }
    
    # Этап 1: Извлечение текста
    extraction = extractor.extract_from_file(file_path)
    
    if extraction is None or extraction.is_empty:
        click.echo("  SKIP: No text extracted")
        result['status'] = 'no_text'
        return result
    
    text = extraction.text
    result['text_length'] = len(text)
    result['used_ocr'] = extraction.used_ocr
    click.echo(f"  Text: {len(text)} chars" + (" (OCR)" if extraction.used_ocr else ""))
    
    # Этап 2: LLM парсинг
    if no_llm or llm_client is None:
        # Сохраняем только текст
        output_file = output_dir / f"{file_path.stem}_text.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'file': str(file_path),
                'text': text,
                'metadata': extraction.metadata
            }, f, ensure_ascii=False, indent=2)
        click.echo(f"  Text saved to: {output_file}")
        result['status'] = 'text_only'
        return result
    
    # Формируем промпт
    prompt = build_etl_prompt(text)
    
    click.echo(f"  LLM: {llm_client.model_name} ({llm_client.__class__.__name__})")
    
    response = llm_client.generate_sync(
        prompt=prompt,
        system_prompt=(
            "You are an ETL parser. Extract payment data from documents. "
            "Return ONLY valid JSON without any explanation."
        ),
        max_tokens=500
    )
    
    if not response.is_success:
        click.echo(f"  ERROR: LLM generation failed - {response.error}")
        result['status'] = 'llm_error'
        result['error'] = response.error
        return result
    
    # Этап 3: Парсинг JSON ответа
    extracted_data = parse_llm_response(response.content)
    
    if extracted_data is None:
        click.echo(f"  ERROR: Failed to parse LLM response as JSON")
        click.echo(f"  Raw response: {response.content[:200]}")
        result['status'] = 'parse_error'
        return result
    
    # Этап 4: Валидация
    validation_result = validator.validate(
        extracted_data=extracted_data,
        raw_text=text,
        source_file=file_path.name,
        model_used=response.model_name,
        extraction_time=response.response_time
    )
    
    if validation_result.is_valid:
        click.echo(f"  OK: {validation_result.fields_extracted} fields extracted")
    else:
        click.echo(f"  WARN: {len(validation_result.errors)} validation errors")
        for error in validation_result.errors:
            click.echo(f"    - {error}")
    
    # Сохранение результата
    output_data = {
        'file': str(file_path),
        'model': response.model_name,
        'provider': response.provider,
        'timestamp': result['timestamp'],
        'processing_time': response.response_time,
        'text_length': len(text),
        'used_ocr': extraction.used_ocr,
        'data': validation_result.model_dump() if hasattr(validation_result, 'model_dump') else {
            'client_name': extracted_data.get('client_name'),
            'payment_amount': extracted_data.get('payment_amount'),
            'transaction_date': extracted_data.get('transaction_date'),
        },
        'errors': validation_result.errors
    }
    
    output_file = output_dir / f"{file_path.stem}_result.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    click.echo(f"  Saved: {output_file}")
    result['status'] = 'success'
    return result


def build_etl_prompt(text: str) -> str:
    """Формирует промпт для ETL парсинга с few-shot примером."""
    prompt = f"""Extract payment information from this Russian payment order.

Return ONLY a JSON object with these fields:
- client_name: company name of payer/client (string or null)
- payment_amount: amount as number without currency (float or null)  
- transaction_date: date in YYYY-MM-DD format (string or null)

Example: {{'client_name': 'ООО Тест', 'payment_amount': 15000.50, 'transaction_date': '2026-07-19'}}

Keys to find:
- client_name: Плательщик, Клиент, payer, client
- payment_amount: Сумма, amount, sum
- transaction_date: Дата, date

Rules:
- Convert dates from DD.MM.YYYY to YYYY-MM-DD
- Remove currency symbols and spaces from amounts
- If field not found, output null
- Output ONLY the JSON object, no explanation

Document:
{text[:3000]}
"""
    return prompt


def parse_llm_response(content: str) -> Optional[dict]:
    """
    Извлекает JSON из ответа LLM.
    
    Args:
        content: Текстовый ответ LLM
    
    Returns:
        Словарь с данными или None
    """
    import re
    
    # Очищаем ответ
    content = content.strip()
    
    # Убираем Markdown-обертки
    if content.startswith('```json'):
        content = content[7:]
    elif content.startswith('```'):
        content = content[3:]
    if content.endswith('```'):
        content = content[:-3]
    
    content = content.strip()
    
    # Пытаемся найти JSON в тексте
    json_match = re.search(r'\{[^{}]*\}', content)
    if json_match:
        content = json_match.group()
    
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Пробуем исправить распространенные ошибки
        content = content.replace("'", '"')  # Одинарные кавычки
        content = re.sub(r'(\w+):', r'"\1":', content)  # Ключи без кавычек
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return None


if __name__ == '__main__':
    main()
