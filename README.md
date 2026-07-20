# LLM-driven ETL Parser

Прототип парсера неструктурированных данных для ETL-конвейеров с использованием больших языковых моделей (LLM). Извлекает структурированные данные (JSON) из документов любых форматов без предварительной настройки схемы.

## Демонстрация работы

```
Вход: payment.pdf (528 chars)
  "Платёжное поручение N 777 Дата: 15.07.2026 Плательщик: АО «Солнечный Берег»..."

LLM (qwen2.5:0.5b, CPU-only, 7.1s):
  {
    "client_name": "Солнечный Берег",
    "payment_amount": 125000.00,
    "transaction_date": "2026-07-15"
  }

Валидация: PASSED
  Name: Солнечный Берег     (found in source)
  Amount: 125000.00          (found in source)
  Date: 2026-07-15           (found in source as 15.07.2026)
```

## Архитектура

```
┌──────────┐    ┌──────────────┐    ┌─────────────┐    ┌──────────┐    ┌──────────┐
│  Входной │──▶│ Препроцессор │──▶│    LLM      │──▶│ Валидатор│──▶│   JSON   │
│   файл   │    │   (Extract)  │    │ (Transform) │    │  (Guard) │    │  (Load)  │
└──────────┘    └──────────────┘    └─────────────┘    └──────────┘    └──────────┘
                       │                  │                 │               │
                ┌──────┴───────┐   ┌──────┴───────┐   ┌─────┴─────┐    ┌────┴────┐
                │ PDF (text)   │   │ Ollama       │   │ Pydantic  │    │ .json   │
                │ PDF (OCR)    │   │ OpenAI       │   │ Citation  │    │ output/ │
                │ DOCX         │   │ Qwen 2.5     │   │ Retry     │    └─────────┘
                │ XLSX/CSV     │   │ Llama 3      │   └───────────┘
                │ PNG/JPG      │   └──────────────┘
                │ TXT          │
                └──────────────┘
```

## Возможности

### Извлечение текста (6 форматов)

| Формат | Метод | Инструмент |
|--------|------|------------|
| PDF (текстовый) | Прямое извлечение | pypdf |
| PDF (скан) | OCR распознавание | pdf2image + Tesseract |
| DOCX | Параграфы + таблицы | python-docx |
| XLSX/XLS/CSV | Таблицы как текст | pandas + openpyxl |
| PNG/JPG/TIFF | OCR распознавание | Tesseract |
| TXT/LOG | Чтение с автоопределением кодировки | chardet |

### LLM парсинг

- **Локально**: Ollama (Llama 3, Qwen 2.5, Mistral, TinyLlama)
- **Облако**: OpenAI API (GPT-4o-mini, GPT-4o)
- **Гибрид**: приоритет локальных моделей, fallback на облако
- **CPU-only режим**: для систем без GPU (5-10 сек на запрос)

### Валидация и защита

- Pydantic схемы — проверка типов, форматов дат, отрицательных сумм
- Citation validation — каждое поле проверяется на наличие в исходном тексте
- Автоматический retry при ошибках валидации

## Быстрый старт

```bash
# Установка системных зависимостей (Fedora)
sudo dnf install -y tesseract tesseract-langpack-rus tesseract-langpack-eng poppler-utils

# Клонирование и установка
git clone git@github.com:feronski-bkpk/llm-etl-parser.git
cd llm-etl-parser
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Установка Ollama (локальная LLM)
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:0.5b  # легкая модель, 400 MB

# Настройка
cp .env.example .env

# Проверка работоспособности
python scripts/check_all.py
```

## Использование

### CLI

```bash
# Обработка одного файла (полный пайплайн)
python -m pipeline.cli --input payment.pdf

# Только извлечение текста (без LLM)
python -m pipeline.cli --input documents/ --no-llm

# Выбор провайдера
python -m pipeline.cli --input file.pdf --provider openai
```

### Python API

```python
from preprocessor import ExtractorManager
from llm import OllamaClient
from validator import ValidationPipeline
from pipeline.json_parser import parse_llm_response

# 1. Извлечение текста
mgr = ExtractorManager()
result = mgr.extract_from_file("payment.pdf")

# 2. LLM парсинг
client = OllamaClient(model_name="qwen2.5:0.5b")
response = client.generate_sync(
    prompt=f"Extract JSON from:\n{result.text}",
    max_tokens=100
)

# 3. Парсинг и валидация
data = parse_llm_response(response.content)
validation = ValidationPipeline().validate(data, result.text)

print(f"Valid: {validation.is_valid}")
print(f"Data: {validation.data}")
```

## Структура проекта

```
llm-etl-parser/
├── config/                       # Конфигурация (dataclass + .env)
├── preprocessor/                 # Извлечение текста (6 форматов)
├── llm/                          # LLM клиенты (Ollama, OpenAI) + фабрика
├── validator/                    # Pydantic схемы + citation checker
├── pipeline/                     # CLI + полный ETL пайплайн
├── utils/                        # Логирование, хелперы
├── tests/                        # 48 тестов
├── scripts/                      # check_all.py — проверка работоспособности
├── data/input/  data/output/     # Входные/выходные файлы (gitignore)
└── logs/                         # Логи (gitignore)
```

## Тестирование

```bash
# Все тесты (48 шт.)
python -m pytest tests/ -v --ignore=tests/test_llm.py

# Health check
python scripts/check_all.py
```

## Конфигурация (.env)

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `LLM_MODE` | `local_only`, `cloud_only`, `hybrid` | `local_only` |
| `OLLAMA_MODEL` | Модель Ollama | `qwen2.5:0.5b` |
| `OLLAMA_BASE_URL` | URL сервера | `http://localhost:11434` |

## Требования

- Python 3.10+
- Tesseract OCR (для сканов/изображений)
- Ollama (локальная LLM)
- RAM: 2+ GB (qwen2.5:0.5b) / 8+ GB (llama3 8B)
- Linux/macOS/Windows
