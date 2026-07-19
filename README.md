# LLM-driven ETL Parser

Программный прототип парсера неструктурированных данных для ETL-конвейеров с использованием больших языковых моделей (LLM).

## Основные возможности

- **Извлечение текста** из документов различных форматов:
  - PDF (текстовые и сканированные, с OCR)
  - Microsoft Word (DOCX)
  - Excel (XLSX, XLS)
  - CSV (с автоопределением разделителя)
  - Изображения (PNG, JPG, TIFF, BMP) через Tesseract OCR
  - Текст (TXT, LOG)

- **Семантический парсинг** через LLM:
  - Локальные модели через Ollama (Llama 3, Qwen 2.5, Mistral)
  - Облачные модели через OpenAI API (GPT-4o-mini)
  - Гибридный режим с приоритетом локальных вычислений

- **Строгая валидация** выходных данных:
  - Проверка типов и форматов через Pydantic
  - Защита от галлюцинаций через проверку цитат (citation validation)
  - Автоматические повторные запросы при ошибках

- **Бенчмаркинг**:
  - Сравнение с классическими парсерами на регулярных выражениях
  - Замеры точности (Precision/Recall) и времени обработки

## Установка

### Системные зависимости (Fedora)

```bash
sudo dnf install -y tesseract tesseract-langpack-rus tesseract-langpack-eng poppler-utils
```

### Python окружение

```bash
git clone git@github.com:feronski-bkpk/llm-etl-parser.git
cd llm-etl-parser

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Отредактируйте .env, указав нужную модель Ollama
```

### Ollama (для локальной обработки)

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:0.5b  # Легкая модель (400 MB)
# или
ollama pull llama3         # Тяжелая модель (4.7 GB)
```

## Быстрый старт

```bash
# Проверка работоспособности
python scripts/check_all.py

# Тестирование препроцессинга
python tests/manual_test.py

# Тестирование LLM
python tests/test_llm_quick.py

# Запуск юнит-тестов
python -m pytest tests/test_preprocessor.py -v
```

## Структура проекта

```
llm-etl-parser/
├── config/                       # Конфигурация приложения
│   └── settings.py               # Dataclass-конфигурация (LLM, препроцессинг, валидация)
│
├── preprocessor/                 # Модуль извлечения текста из файлов
│   ├── base.py                   # Базовый класс экстрактора
│   ├── extractor_manager.py      # Менеджер экстракции (автовыбор формата)
│   ├── txt_extractor.py          # TXT, LOG
│   ├── pdf_extractor.py          # PDF (текстовые + OCR для сканов)
│   ├── docx_extractor.py         # DOCX
│   ├── spreadsheet_extractor.py  # XLSX, XLS, CSV
│   └── image_extractor.py        # PNG, JPG, TIFF, BMP (OCR)
│
├── llm/                          # Интеграция с LLM
│   ├── base.py                   # Базовый класс LLM клиента
│   ├── ollama_client.py          # Клиент для Ollama (локальные модели)
│   ├── openai_client.py          # Клиент для OpenAI API
│   └── factory.py                # Фабрика клиентов (автовыбор провайдера)
│
├── validator/                    # Валидация и схемы данных
│   └── __init__.py
│
├── pipeline/                    # Основной ETL пайплайн
│   └── __init__.py
│
├── benchmarking/                # Бенчмаркинг и сравнение парсеров
│   └── __init__.py
│
├── utils/                       # Вспомогательные утилиты
│   ├── helpers.py               # Работа с файлами, декораторы
│   └── logger.py                # Настройка логирования (loguru)
│
├── tests/                       # Тесты и генераторы тестовых данных
│   ├── test_preprocessor.py     # Юнит-тесты препроцессинга
│   ├── test_preprocessor_extended.py  # Расширенные тесты
│   ├── test_llm.py              # Тесты LLM (фабрика, Ollama, OpenAI)
│   ├── test_llm_quick.py        # Быстрый тест LLM
│   ├── manual_test.py           # Ручное тестирование препроцессинга
│   └── generate_test_data.py    # Генератор тестовых файлов
│
├── scripts/                     # Скрипты обслуживания
│   └── check_all.py             # Полная проверка работоспособности
│
├── data/                        # Данные (не отслеживаются git)
│   ├── input/                   # Входные файлы
│   ├── output/                  # Результаты обработки
│   └── benchmark/               # Данные для бенчмарков
│
├── logs/                        # Логи приложения (не отслеживаются)
│
├── .env.example                 # Пример конфигурации
├── .gitignore                   # Игнорируемые файлы
├── .gitattributes               # Настройки Git
├── requirements.txt             # Python зависимости
├── setup.sh                     # Скрипт установки
└── README.md                    # Этот файл
```

## Конфигурация

Настройки хранятся в классе `AppConfig` (`config/settings.py`) и переопределяются через переменные окружения (`.env`).

### Основные параметры

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `LLM_MODE` | Режим работы LLM | `hybrid` |
| `OLLAMA_MODEL` | Модель Ollama | `qwen2.5:0.5b` |
| `OLLAMA_BASE_URL` | URL сервера Ollama | `http://localhost:11434` |
| `OPENAI_API_KEY` | Ключ OpenAI API | - |

### Пример `.env`

```env
LLM_MODE=hybrid
OLLAMA_MODEL=qwen2.5:0.5b
OLLAMA_BASE_URL=http://localhost:11434
OPENAI_API_KEY=sk-...
LOG_LEVEL=INFO
```

## Использование

### Обработка файлов

```python
from preprocessor import ExtractorManager

manager = ExtractorManager()
result = manager.extract_from_file("document.pdf")
print(result.text)  # Извлеченный текст
print(result.metadata)  # Метаданные файла
```

### LLM парсинг

```python
from llm import LLMFactory

factory = LLMFactory()
client = factory.get_client()

response = client.generate_sync(
    prompt="Извлеки данные из текста...",
    system_prompt="Ты - ETL парсер."
)
print(response.content)
```

### CLI (в разработке)

```bash
python -m pipeline.cli --input document.pdf
python -m pipeline.cli --input documents/
```

## Тестирование

```bash
# Все тесты
python -m pytest tests/ -v

# Только препроцессинг
python -m pytest tests/test_preprocessor.py -v

# С отчетом о покрытии
python -m pytest tests/ --cov=preprocessor --cov-report=html
```

## Требования

- Python 3.10+
- Tesseract OCR (для изображений и сканов PDF)
- Ollama (для локальной обработки)
- 2+ GB RAM (для qwen2.5:0.5b)
- 8+ GB RAM (для llama3 8B)

## Контакты

- GitHub: [@feronski-bkpk](https://github.com/feronski-bkpk)
