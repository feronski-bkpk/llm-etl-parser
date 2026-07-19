"""Быстрый тест LLM."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from llm import OllamaClient
from config.settings import config
from utils.logger import setup_logger

logger = setup_logger(console_output=False)


def main():
    client = OllamaClient(
        model_name=config.llm.ollama_model,
        base_url=config.llm.ollama_base_url,
        timeout=60
    )
    
    print(f"LLM Test: {client.model_name}")
    print("-" * 40)
    
    # Тест 1: Простой ответ
    response = client.generate_sync(
        prompt="Say 'OK' and nothing else.",
        max_tokens=3
    )
    
    if response.is_success:
        print(f"  [OK] Basic response: '{response.content.strip()}' ({response.response_time:.1f}s)")
    else:
        print(f"  [FAIL] {response.error}")
        return
    
    # Тест 2: JSON извлечение
    json_prompt = """
    Extract data from this text as JSON:
    
    Payment #1234
    Date: 19.07.2026
    Payer: Test Company LLC
    Amount: 15000.50 RUB
    
    Return ONLY JSON with fields: client_name, payment_amount, transaction_date
    """
    
    response = client.generate_sync(
        prompt=json_prompt,
        system_prompt="You are an ETL parser. Return ONLY valid JSON without any explanation.",
        max_tokens=150
    )
    
    if response.is_success:
        print(f"  [OK] JSON extraction ({response.response_time:.1f}s)")
        print(f"  Response: {response.content.strip()[:200]}")
    else:
        print(f"  [FAIL] {response.error}")


if __name__ == "__main__":
    main()
