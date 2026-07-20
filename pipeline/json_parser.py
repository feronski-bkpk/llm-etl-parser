"""Парсер JSON ответов от LLM."""

import json
import re
from typing import Optional


def parse_llm_response(content: str) -> Optional[dict]:
    """
    Извлекает JSON из ответа LLM.
    
    Обрабатывает:
    - Чистый JSON
    - JSON в Markdown блоках (```json ... ```)
    - JSON с комментариями
    - Сломанный JSON (двойные кавычки, ключи без кавычек)
    
    Args:
        content: Текстовый ответ LLM
    
    Returns:
        Словарь с данными или None
    """
    if not content:
        return None
    
    content = content.strip()
    
    # Убираем Markdown-обертки
    if content.startswith('```json'):
        content = content[7:]
    elif content.startswith('```'):
        content = content[3:]
    if content.endswith('```'):
        content = content[:-3]
    
    content = content.strip()
    
    # Попытка 1: прямой парсинг
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    
    # Попытка 2: извлечение JSON из текста
    json_patterns = [
        r'\{[^{}]*\}',           # Простой объект
        r'\{.*\}',                # Жадный поиск объекта
        r'\[.*\]',                # Массив
    ]
    
    for pattern in json_patterns:
        match = re.search(pattern, content, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                continue
    
    # Попытка 3: исправление распространенных ошибок
    try:
        # Замена одинарных кавычек
        fixed = content.replace("'", '"')
        # Ключи без кавычек: name: -> "name":
        fixed = re.sub(r'(\w+):', r'"\1":', fixed)
        # null/None
        fixed = fixed.replace(': None', ': null')
        fixed = fixed.replace(': True', ': true')
        fixed = fixed.replace(': False', ': false')
        # Удаление комментариев
        fixed = re.sub(r'//.*', '', fixed)
        fixed = re.sub(r'#.*', '', fixed)
        # Удаление запятых перед закрывающими скобками
        fixed = re.sub(r',\s*}', '}', fixed)
        fixed = re.sub(r',\s*]', ']', fixed)
        
        return json.loads(fixed)
    except json.JSONDecodeError:
        pass
    
    return None
