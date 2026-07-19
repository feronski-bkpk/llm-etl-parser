#!/bin/bash
# Скрипт установки и настройки LLM-driven ETL парсера

set -e  # Выход при ошибке

echo "========================================="
echo "Установка LLM-driven ETL парсера"
echo "========================================="

# Проверка версии Python
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Обнаружен Python $python_version"

# Создание виртуального окружения
echo "Создание виртуального окружения..."
python3 -m venv venv
source venv/bin/activate

# Обновление pip
echo "Обновление pip..."
pip install --upgrade pip

# Установка системных зависимостей (для Fedora)
echo "Установка системных зависимостей..."
sudo dnf install -y \
    tesseract \
    tesseract-langpack-rus \
    tesseract-langpack-eng \
    poppler-utils \
    python3-devel \
    gcc \
    gcc-c++

# Установка Python зависимостей
echo "Установка Python зависимостей..."
pip install -r requirements.txt

# Проверка установки Tesseract
echo "Проверка установки Tesseract OCR..."
if command -v tesseract &> /dev/null; then
    echo "✓ Tesseract установлен"
    tesseract --version
else
    echo "✗ Tesseract не установлен. Пожалуйста, установите вручную."
fi

# Создание .env файла если не существует
if [ ! -f .env ]; then
    echo "Создание .env файла..."
    cat > .env << EOF
# OpenAI API ключ (опционально)
OPENAI_API_KEY=your_api_key_here

# Настройки Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3

# Режим работы: local_only, cloud_only, hybrid
LLM_MODE=hybrid
EOF
    echo "✓ .env файл создан. Пожалуйста, отредактируйте его при необходимости."
fi

# Проверка наличия Ollama
echo "Проверка наличия Ollama..."
if command -v ollama &> /dev/null; then
    echo "✓ Ollama установлен"
    # Проверка доступных моделей
    echo "Доступные модели Ollama:"
    ollama list
else
    echo "✗ Ollama не установлен."
    echo "Для установки Ollama выполните:"
    echo "curl -fsSL https://ollama.com/install.sh | sh"
fi

echo ""
echo "========================================="
echo "Установка завершена!"
echo "Для активации окружения: source venv/bin/activate"
echo "========================================="
