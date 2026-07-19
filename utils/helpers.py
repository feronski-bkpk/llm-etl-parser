"""
Вспомогательные утилиты для ETL парсера.

Содержит функции для:
- Работы с файловой системой
- Обработки времени
- Безопасного выполнения операций
"""

import json
import time
from pathlib import Path
from typing import Any, Dict, Optional, Union
from datetime import datetime
from functools import wraps
from loguru import logger


def timing_decorator(func):
    """
    Декоратор для измерения времени выполнения функций.

    Args:
        func: Декорируемая функция

    Returns:
        Обертка с измерением времени выполнения
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()

        elapsed_time = end_time - start_time
        logger.debug(
            f"Функция '{func.__name__}' выполнена за {elapsed_time:.3f} секунд"
        )

        return result, elapsed_time
    return wrapper


def safe_file_read(file_path: Path) -> Optional[str]:
    """
    Безопасное чтение файла с обработкой ошибок.

    Args:
        file_path: Путь к файлу для чтения

    Returns:
        Содержимое файла или None в случае ошибки

    Example:
        >>> content = safe_file_read(Path("test.txt"))
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"Файл не найден: {file_path}")
        return None
    except UnicodeDecodeError:
        # Пробуем другие кодировки
        for encoding in ['cp1251', 'latin-1', 'utf-16']:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    logger.warning(f"Файл {file_path} прочитан с кодировкой {encoding}")
                    return f.read()
            except UnicodeDecodeError:
                continue
        logger.error(f"Не удалось определить кодировку файла: {file_path}")
        return None
    except Exception as e:
        logger.error(f"Ошибка при чтении файла {file_path}: {e}")
        return None


def save_json_file(
    data: Dict[str, Any],
    output_path: Path,
    indent: int = 4,
    ensure_ascii: bool = False
) -> bool:
    """
    Сохранение данных в JSON файл с проверкой и созданием директорий.

    Args:
        data: Данные для сохранения
        output_path: Путь для сохранения файла
        indent: Отступ в JSON файле
        ensure_ascii: Экранировать не-ASCII символы

    Returns:
        True если сохранение успешно, иначе False
    """
    try:
        # Создаем директорию, если не существует
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, ensure_ascii=ensure_ascii)

        logger.info(f"Данные успешно сохранены в {output_path}")
        return True

    except Exception as e:
        logger.error(f"Ошибка при сохранении JSON файла {output_path}: {e}")
        return False


def get_timestamp() -> str:
    """
    Возвращает текущую временную метку в формате ISO 8601.

    Returns:
        Строка с временной меткой
    """
    return datetime.now().isoformat()


def human_readable_size(size_bytes: int) -> str:
    """
    Конвертирует размер в байтах в человекочитаемый формат.

    Args:
        size_bytes: Размер в байтах

    Returns:
        Строка с человекочитаемым размером
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def validate_file_path(file_path: Union[str, Path]) -> Optional[Path]:
    """
    Проверка существования файла и преобразование в Path.

    Args:
        file_path: Путь к файлу (строка или Path)

    Returns:
        Объект Path если файл существует, иначе None
    """
    path = Path(file_path)
    if not path.exists():
        logger.error(f"Файл не существует: {path}")
        return None
    return path
