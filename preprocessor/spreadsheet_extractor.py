"""
Экстрактор для табличных данных (Excel, CSV).

Преобразует табличные данные в текстовое представление,
понятное для LLM анализа.
"""

from pathlib import Path
from typing import Set, Optional
import pandas as pd
from loguru import logger
from .base import BaseExtractor, ExtractionResult


class SpreadsheetExtractor(BaseExtractor):
    """Экстрактор для электронных таблиц."""

    SUPPORTED_FORMATS: Set[str] = {'.xlsx', '.xls', '.csv', '.tsv'}

    def supports_format(self, file_path: Path) -> bool:
        """Проверяет, является ли файл таблицей."""
        return file_path.suffix.lower() in self.SUPPORTED_FORMATS

    def read_file(self, file_path: Path) -> pd.DataFrame:
        """
        Читает файл в DataFrame с автоматическим определением параметров.

        Args:
            file_path: Путь к файлу

        Returns:
            DataFrame с данными

        Raises:
            ValueError: Если не удалось прочитать файл
        """
        ext = file_path.suffix.lower()

        try:
            if ext == '.csv':
                # Пробуем разные разделители
                for sep in [',', ';', '\t', '|']:
                    try:
                        df = pd.read_csv(file_path, sep=sep, encoding='utf-8')
                        if df.shape[1] > 1:  # Если больше одной колонки
                            logger.debug(f"CSV прочитан с разделителем '{sep}'")
                            return df
                    except:
                        continue

                # Последняя попытка с автоопределением
                df = pd.read_csv(file_path, sep=None, engine='python')

            elif ext == '.tsv':
                df = pd.read_csv(file_path, sep='\t')

            elif ext in ['.xlsx', '.xls']:
                # Для Excel читаем все листы
                excel_file = pd.ExcelFile(file_path)
                sheets_data = []

                for sheet_name in excel_file.sheet_names:
                    df_sheet = pd.read_excel(file_path, sheet_name=sheet_name)
                    df_sheet['_sheet_name_'] = sheet_name  # Добавляем информацию о листе
                    sheets_data.append(df_sheet)

                df = pd.concat(sheets_data, ignore_index=True)

            else:
                raise ValueError(f"Неподдерживаемый формат: {ext}")

            return df

        except Exception as e:
            raise ValueError(f"Ошибка чтения файла {file_path}: {e}")

    def dataframe_to_text(self, df: pd.DataFrame) -> str:
        """
        Преобразует DataFrame в текстовое представление.

        Args:
            df: DataFrame для преобразования

        Returns:
            Текстовое представление данных
        """
        text_parts = []

        # Добавляем информацию о структуре
        text_parts.append(f"Табличные данные:")
        text_parts.append(f"Количество строк: {len(df)}")
        text_parts.append(f"Количество колонок: {len(df.columns)}")
        text_parts.append(f"Колонки: {', '.join(df.columns.astype(str))}")
        text_parts.append("")

        # Показываем первые строки для контекста
        text_parts.append("Первые 5 строк данных:")
        text_parts.append(df.head().to_string(index=False))

        # Если данных много, добавляем статистику
        if len(df) > 5:
            text_parts.append(f"\n... и еще {len(df) - 5} строк")

            # Статистика по числовым колонкам
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                text_parts.append("\nСтатистика по числовым колонкам:")
                stats = df[numeric_cols].describe()
                text_parts.append(stats.to_string())

        # Для поиска платежных данных, делаем акцент на колонках с суммами
        amount_cols = [col for col in df.columns
                      if any(word in col.lower()
                            for word in ['amount', 'sum', 'платеж', 'сумм', 'цена'])]

        if amount_cols:
            text_parts.append(f"\nКолонки с суммами: {', '.join(amount_cols)}")
            for col in amount_cols:
                if pd.api.types.is_numeric_dtype(df[col]):
                    values = df[col].dropna()
                    if len(values) > 0:
                        text_parts.append(
                            f"  {col}: min={values.min()}, max={values.max()}, "
                            f"mean={values.mean():.2f}"
                        )

        return '\n'.join(text_parts)

    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Извлекает данные из табличного файла.

        Args:
            file_path: Путь к файлу таблицы

        Returns:
            ExtractionResult с текстовым представлением данных
        """
        import time
        start_time = time.time()
        errors = []
        metadata = self.get_file_metadata(file_path)

        try:
            if not file_path.exists():
                raise FileNotFoundError(f"Файл не найден: {file_path}")

            # Читаем файл
            df = self.read_file(file_path)

            # Преобразуем в текст
            text = self.dataframe_to_text(df)

            # Очищаем текст
            cleaned_text = self.clean_text(text)

            metadata.update({
                'rows_count': len(df),
                'columns_count': len(df.columns),
                'columns_list': list(df.columns),
                'text_length_original': len(text),
                'text_length_cleaned': len(cleaned_text),
                'numeric_columns': list(df.select_dtypes(include=['number']).columns)
            })

            logger.info(
                f"Успешно извлечены данные из {file_path.name}: "
                f"{len(df)} строк, {len(df.columns)} колонок, "
                f"{len(cleaned_text)} символов текста"
            )

        except Exception as e:
            error_msg = f"Ошибка при обработке таблицы {file_path}: {e}"
            logger.error(error_msg)
            errors.append(error_msg)
            cleaned_text = ""

        extraction_time = time.time() - start_time

        return ExtractionResult(
            text=cleaned_text,
            metadata=metadata,
            used_ocr=False,
            extraction_time=extraction_time,
            errors=errors
        )
