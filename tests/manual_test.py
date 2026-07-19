"""Лаконичное тестирование препроцессинга."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from preprocessor import ExtractorManager
from utils.logger import setup_logger

# Отключаем консольный вывод логов
logger = setup_logger(console_output=False)


def main():
    manager = ExtractorManager()
    test_dir = Path("tests/test_data")
    
    if not test_dir.exists():
        print("ERROR: Test data not found. Run tests/generate_test_data.py first")
        return
    
    print("Preprocessor Test")
    print("-" * 40)
    
    results = {}
    for file_path in sorted(test_dir.glob("*")):
        if not file_path.is_file():
            continue
        
        result = manager.extract_from_file(file_path)
        if result and not result.is_empty:
            status = "OK"
            info = f"{len(result.text)} chars"
            results[file_path.name] = result
        elif result:
            status = "EMPTY"
            info = "no text"
        else:
            status = "FAIL"
            info = "extraction error"
        
        print(f"  [{status}] {file_path.name:25s} {info}")
    
    # Статистика
    print("-" * 40)
    print(f"Files processed: {len(results)}")
    print(f"OCR used: {sum(1 for r in results.values() if r.used_ocr)}")
    
    total_chars = sum(len(r.text) for r in results.values())
    total_time = sum(r.extraction_time for r in results.values())
    print(f"Total text: {total_chars} chars")
    print(f"Total time: {total_time:.2f}s")


if __name__ == "__main__":
    main()
