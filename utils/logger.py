"""
Модуль логирования для LLM-driven ETL парсера.

Обеспечивает структурированное логирование с контролем уровня.
Не выводит логи в консоль во время тестов/проверок.
"""

import sys
from pathlib import Path
from loguru import logger as loguru_logger

# Флаг для контроля вывода в консоль
_console_enabled = True
_initialized = False


def setup_logger(console_output=True):
    """
    Настройка логирования.
    
    Args:
        console_output: Включить вывод в консоль (False для тестов)
    
    Returns:
        Настроенный логгер
    """
    global _initialized, _console_enabled
    
    if _initialized:
        return loguru_logger
    
    _console_enabled = console_output
    
    # Удаляем все существующие обработчики
    loguru_logger.remove()
    
    # Обработчик для файла (всегда активен)
    loguru_logger.add(
        "logs/etl_parser_{time:YYYY-MM-DD}.log",
        format="{time:HH:mm:ss.SSS} | {level: <8} | {name}:{line} - {message}",
        level="DEBUG",
        rotation="1 day",
        retention="3 days",
        compression="zip",
        encoding="utf-8"
    )
    
    # Обработчик для ошибок в отдельный файл
    loguru_logger.add(
        "logs/errors_{time:YYYY-MM-DD}.log",
        format="{time:HH:mm:ss.SSS} | {name}:{line} - {message}",
        level="ERROR",
        rotation="1 day",
        retention="7 days",
        encoding="utf-8"
    )
    
    # Консольный вывод (только если разрешен)
    if console_output:
        loguru_logger.add(
            sys.stderr,
            format="{time:HH:mm:ss} | {level: <8} | {message}",
            level="INFO",
            colorize=False
        )
    
    _initialized = True
    return loguru_logger


def disable_console():
    """Отключает вывод логов в консоль."""
    global _console_enabled
    _console_enabled = False
    loguru_logger.remove()
    setup_logger(console_output=False)


def enable_console():
    """Включает вывод логов в консоль."""
    global _console_enabled
    _console_enabled = True
    loguru_logger.remove()
    setup_logger(console_output=True)


# Создаем логгер по умолчанию (без консольного вывода при импорте)
logger = setup_logger(console_output=False)
