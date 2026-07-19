"""Единый скрипт проверки работоспособности проекта."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import setup_logger
logger = setup_logger(console_output=False)


def check_imports():
    """Проверка всех импортов."""
    modules = [
        ("config.settings", "config"),
        ("utils.helpers", "timing_decorator"),
        ("preprocessor", "ExtractorManager"),
        ("preprocessor.txt_extractor", "TXTExtractor"),
        ("preprocessor.pdf_extractor", "PDFExtractor"),
        ("preprocessor.docx_extractor", "DOCXExtractor"),
        ("preprocessor.spreadsheet_extractor", "SpreadsheetExtractor"),
        ("preprocessor.image_extractor", "ImageExtractor"),
        ("llm", "LLMFactory"),
        ("llm.ollama_client", "OllamaClient"),
        ("llm.openai_client", "OpenAIClient"),
    ]
    
    errors = []
    for module_name, class_name in modules:
        try:
            module = __import__(module_name, fromlist=[class_name])
            getattr(module, class_name)
        except Exception as e:
            errors.append(f"{module_name}: {e}")
    
    return errors


def check_preprocessor():
    """Проверка препроцессинга."""
    from preprocessor import ExtractorManager
    
    manager = ExtractorManager()
    test_dir = Path("tests/test_data")
    
    if not test_dir.exists():
        return ["Test data not found"]
    
    files = list(test_dir.glob("*"))
    results = {}
    errors = []
    
    for file_path in sorted(files):
        if not file_path.is_file():
            continue
        result = manager.extract_from_file(file_path)
        if result is None:
            errors.append(f"Failed: {file_path.name}")
        elif result.is_empty:
            errors.append(f"Empty: {file_path.name}")
        else:
            results[file_path.name] = len(result.text)
    
    # Проверка кириллицы в PDF
    pdf_result = results.get("test_document.pdf", 0)
    if pdf_result < 50:
        errors.append("PDF: text too short or missing")
    
    return errors, results


def check_llm():
    """Проверка LLM."""
    from llm import OllamaClient
    from config.settings import config
    
    try:
        client = OllamaClient(
            model_name=config.llm.ollama_model,
            base_url=config.llm.ollama_base_url,
            timeout=60
        )
        
        if not client.check_connection():
            return ["Ollama server not available"]
        
        if not client.is_model_available():
            return [f"Model {config.llm.ollama_model} not found"]
        
        # Быстрый тест
        response = client.generate_sync(
            prompt="Say 'OK'",
            max_tokens=3
        )
        
        if not response.is_success:
            return [f"Generation failed: {response.error}"]
        
        return None, response.response_time
        
    except Exception as e:
        return [str(e)]


def main():
    """Главная функция проверки."""
    print("Project Health Check")
    print("=" * 50)
    
    # 1. Импорты
    print("\n[1] Imports")
    import_errors = check_imports()
    if import_errors:
        for e in import_errors:
            print(f"  FAIL: {e}")
    else:
        print("  OK: All modules imported")
    
    # 2. Препроцессинг
    print("\n[2] Preprocessor")
    pp_errors, pp_results = check_preprocessor()
    if pp_errors:
        for e in pp_errors:
            print(f"  FAIL: {e}")
    else:
        print(f"  OK: {len(pp_results)} files extracted")
        for name, length in pp_results.items():
            print(f"    {name}: {length} chars")
    
    # 3. LLM
    print("\n[3] LLM")
    llm_result = check_llm()
    if isinstance(llm_result, list):
        for e in llm_result:
            print(f"  FAIL: {e}")
    else:
        _, llm_time = llm_result
        print(f"  OK: Response in {llm_time:.1f}s")
    
    # 4. Файловая система
    print("\n[4] Filesystem")
    root = Path.cwd()
    issues = []
    
    # Проверка на мусорные файлы
    for item in root.iterdir():
        if item.name.startswith('=') or item.name.startswith('check_'):
            issues.append(f"Junk file: {item.name}")
    
    # Проверка структуры
    required_dirs = ['config', 'preprocessor', 'llm', 'validator', 'pipeline', 
                     'benchmarking', 'utils', 'tests', 'data', 'logs']
    for d in required_dirs:
        if not (root / d).is_dir():
            issues.append(f"Missing directory: {d}")
    
    if issues:
        for i in issues:
            print(f"  ISSUE: {i}")
    else:
        print("  OK: Structure clean")
    
    # Итог
    total_issues = len(import_errors) + len(pp_errors) + (1 if isinstance(llm_result, list) else 0) + len(issues)
    
    print("\n" + "=" * 50)
    if total_issues == 0:
        print("RESULT: All checks passed")
    else:
        print(f"RESULT: {total_issues} issues found")
    print("=" * 50)


if __name__ == "__main__":
    main()
