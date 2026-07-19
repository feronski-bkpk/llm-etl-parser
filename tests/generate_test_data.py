"""
Генератор тестовых данных для проверки препроцессинга.

Создает файлы различных форматов с известным содержимым
для проверки корректности извлечения текста.
"""

import os
import random
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime, timedelta
import pandas as pd
from faker import Faker
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image, ImageDraw, ImageFont
import docx


class TestDataGenerator:
    """
    Генератор тестовых файлов для проверки препроцессинга.
    """
    
    def __init__(self, output_dir: Path):
        """
        Инициализация генератора.
        
        Args:
            output_dir: Директория для сохранения тестовых файлов
        """
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.faker = Faker(['en_US', 'ru_RU'])
        Faker.seed(42)  # Для воспроизводимости
        random.seed(42)
        
        # Ищем кириллический шрифт для PDF
        self.font_registered = False
        self._register_fonts()
    
    def _register_fonts(self):
        """Регистрирует шрифты с поддержкой кириллицы для PDF."""
        font_paths = [
            "/usr/share/fonts/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/google-noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/gnu-free/FreeSans.ttf",
        ]
        
        for font_path in font_paths:
            if Path(font_path).exists():
                try:
                    pdfmetrics.registerFont(TTFont('CyrillicFont', font_path))
                    self.font_registered = True
                    print(f"[OK] Зарегистрирован шрифт: {font_path}")
                    return
                except Exception as e:
                    print(f"WARN️  Не удалось зарегистрировать шрифт {font_path}: {e}")
        
        print("WARN️  Кириллический шрифт не найден. PDF может отображаться некорректно.")
        
    def generate_txt_file(self, filename: str = "test_document.txt") -> Path:
        """
        Генерирует текстовый файл с тестовым контентом.
        
        Args:
            filename: Имя файла
        
        Returns:
            Путь к созданному файлу
        """
        file_path = self.output_dir / filename
        
        # Генерируем реалистичный текст документа
        content = f"""
        Платёжное поручение № {random.randint(1000, 9999)}
        
        Дата: {datetime.now().strftime('%d.%m.%Y')}
        
        Плательщик: {self.faker.company()}
        ИНН: {self.faker.random_number(digits=10)}
        Счёт плательщика: {self.faker.random_number(digits=20)}
        
        Получатель: {self.faker.company()}
        ИНН получателя: {self.faker.random_number(digits=10)}
        Счёт получателя: {self.faker.random_number(digits=20)}
        
        Сумма платежа: {random.randint(1000, 100000)}.{random.randint(0, 99):02d} руб.
        Назначение платежа: Оплата по договору №{random.randint(100, 999)} от {self.faker.date()}
        
        Клиент: {self.faker.company()}
        Транзакция №: TRX-{random.randint(10000, 99999)}
        """
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
            
        print(f"[OK] Создан текстовый файл: {file_path}")
        return file_path
    
    def generate_pdf_file(self, filename: str = "test_document.pdf") -> Path:
        """
        Генерирует PDF файл с тестовым контентом (с кириллицей).
        
        Args:
            filename: Имя файла
        
        Returns:
            Путь к созданному файлу
        """
        file_path = self.output_dir / filename
        
        c = canvas.Canvas(str(file_path), pagesize=A4)
        width, height = A4
        
        # Заголовок
        if self.font_registered:
            c.setFont("CyrillicFont", 16)
        else:
            c.setFont("Helvetica-Bold", 16)
        c.drawString(50, height - 50, "Платёжное поручение")
        
        # Основной текст
        if self.font_registered:
            c.setFont("CyrillicFont", 12)
        else:
            c.setFont("Helvetica", 12)
        
        y_position = height - 100
        
        # Используем транслит для латинских шрифтов
        if self.font_registered:
            lines = [
                f"Номер: {random.randint(1000, 9999)}",
                f"Дата: {datetime.now().strftime('%d.%m.%Y')}",
                f"Плательщик: {self.faker.company()}",
                f"ИНН: {self.faker.random_number(digits=10)}",
                f"Получатель: {self.faker.company()}",
                f"Сумма: {random.randint(1000, 100000)}.{random.randint(0, 99):02d} руб.",
                f"Назначение: Оплата по договору №{random.randint(100, 999)}",
                f"Клиент: {self.faker.company()}",
                f"Транзакция: TRX-{random.randint(10000, 99999)}"
            ]
        else:
            # Если нет кириллического шрифта, используем латиницу
            lines = [
                f"Platezhnoe poruchenie № {random.randint(1000, 9999)}",
                f"Date: {datetime.now().strftime('%d.%m.%Y')}",
                f"Payer: {self.faker.company()}",
                f"INN: {self.faker.random_number(digits=10)}",
                f"Receiver: {self.faker.company()}",
                f"Amount: {random.randint(1000, 100000)}.{random.randint(0, 99):02d} RUB",
                f"Purpose: Payment under contract №{random.randint(100, 999)}",
                f"Client: {self.faker.company()}",
                f"Transaction: TRX-{random.randint(10000, 99999)}"
            ]
        
        for line in lines:
            c.drawString(50, y_position, line)
            y_position -= 25
        
        c.save()
        print(f"[OK] Создан PDF файл: {file_path}")
        return file_path
    
    def generate_docx_file(self, filename: str = "test_document.docx") -> Path:
        """
        Генерирует DOCX файл с тестовым контентом.
        """
        file_path = self.output_dir / filename
        
        doc = docx.Document()
        
        # Заголовок
        doc.add_heading('Платёжное поручение', 0)
        
        # Основная информация
        doc.add_paragraph(f"Номер: {random.randint(1000, 9999)}")
        doc.add_paragraph(f"Дата: {datetime.now().strftime('%d.%m.%Y')}")
        
        # Таблица с деталями
        table = doc.add_table(rows=4, cols=2)
        table.style = 'Light Grid Accent 1'
        
        data = [
            ("Плательщик", self.faker.company()),
            ("ИНН", str(self.faker.random_number(digits=10))),
            ("Получатель", self.faker.company()),
            ("Сумма", f"{random.randint(1000, 100000)}.{random.randint(0, 99):02d} руб.")
        ]
        
        for i, (key, value) in enumerate(data):
            table.rows[i].cells[0].text = key
            table.rows[i].cells[1].text = value
        
        doc.add_paragraph(f"Назначение: Оплата по договору №{random.randint(100, 999)}")
        doc.add_paragraph(f"Клиент: {self.faker.company()}")
        doc.add_paragraph(f"Транзакция: TRX-{random.randint(10000, 99999)}")
        
        doc.save(str(file_path))
        print(f"[OK] Создан DOCX файл: {file_path}")
        return file_path
    
    def generate_excel_file(self, filename: str = "test_data.xlsx") -> Path:
        """Генерирует Excel файл с тестовыми данными."""
        file_path = self.output_dir / filename
        
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            # Лист с платежами
            payments_data = {
                'client_name': [self.faker.company() for _ in range(5)],
                'payment_amount': [round(random.randint(1000, 100000) + random.random(), 2) for _ in range(5)],
                'transaction_date': [
                    (datetime.now() - timedelta(days=random.randint(0, 30))).strftime('%Y-%m-%d')
                    for _ in range(5)
                ],
                'transaction_id': [f"TRX-{random.randint(10000, 99999)}" for _ in range(5)]
            }
            df_payments = pd.DataFrame(payments_data)
            df_payments.to_excel(writer, sheet_name='Платежи', index=False)
        
        print(f"[OK] Создан Excel файл: {file_path}")
        return file_path
    
    def generate_csv_file(self, filename: str = "test_data.csv") -> Path:
        """Генерирует CSV файл с тестовыми данными."""
        file_path = self.output_dir / filename
        
        data = {
            'client_name': [self.faker.company() for _ in range(5)],
            'payment_amount': [round(random.randint(1000, 100000) + random.random(), 2) for _ in range(5)],
            'transaction_date': [
                (datetime.now() - timedelta(days=random.randint(0, 30))).strftime('%Y-%m-%d')
                for _ in range(5)
            ],
            'description': [f"Payment for services #{random.randint(100, 999)}" for _ in range(5)]
        }
        
        df = pd.DataFrame(data)
        df.to_csv(file_path, index=False, encoding='utf-8')
        
        print(f"[OK] Создан CSV файл: {file_path}")
        return file_path
    
    def generate_image_file(self, filename: str = "test_image.png") -> Path:
        """Генерирует изображение с текстом для тестирования OCR."""
        file_path = self.output_dir / filename
        
        # Создаем изображение
        img = Image.new('RGB', (800, 400), color='white')
        draw = ImageDraw.Draw(img)
        
        # Пытаемся использовать системный шрифт с кириллицей
        try:
            font_paths = [
                "/usr/share/fonts/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
                "/usr/share/fonts/gnu-free/FreeSans.ttf",
            ]
            
            font_path = None
            for path in font_paths:
                if Path(path).exists():
                    font_path = path
                    break
            
            if font_path:
                font = ImageFont.truetype(font_path, 20)
            else:
                font = ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        # Рисуем текст
        text_lines = [
            "Платёжное поручение № 1234",
            f"Дата: {datetime.now().strftime('%d.%m.%Y')}",
            f"Плательщик: {self.faker.company()}",
            f"Получатель: {self.faker.company()}",
            f"Сумма: {random.randint(1000, 100000)}.{random.randint(0, 99):02d} руб.",
            f"Клиент: {self.faker.company()}",
            f"Транзакция: TRX-{random.randint(10000, 99999)}"
        ]
        
        y_position = 20
        for line in text_lines:
            draw.text((20, y_position), line, fill='black', font=font)
            y_position += 40
        
        img.save(file_path)
        print(f"[OK] Создано изображение: {file_path}")
        return file_path
    
    def generate_all_test_files(self) -> Dict[str, Path]:
        """
        Генерирует все типы тестовых файлов.
        
        Returns:
            Словарь с путями к созданным файлам
        """
        print("\n" + "="*50)
        print("Генерация тестовых файлов")
        print("="*50 + "\n")
        
        files = {
            'txt': self.generate_txt_file(),
            'pdf': self.generate_pdf_file(),
            'docx': self.generate_docx_file(),
            'excel': self.generate_excel_file(),
            'csv': self.generate_csv_file(),
            'image': self.generate_image_file()
        }
        
        print(f"\n[OK] Всего создано {len(files)} тестовых файлов")
        return files


def main():
    """Главная функция для генерации тестовых данных."""
    test_data_dir = Path(__file__).parent / "test_data"
    generator = TestDataGenerator(test_data_dir)
    
    files = generator.generate_all_test_files()
    
    print("\nСозданные файлы:")
    for file_type, file_path in files.items():
        size = file_path.stat().st_size
        print(f"  {file_type:8s}: {file_path.name:30s} ({size:>8,d} байт)")


if __name__ == "__main__":
    main()
