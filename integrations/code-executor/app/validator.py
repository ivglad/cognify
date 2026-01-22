from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field


# Запрещённые модули для импорта
FORBIDDEN_IMPORTS: frozenset[str] = frozenset({
    # Системные и файловые операции
    "os", "sys", "subprocess", "shutil", "pathlib",
    # Сетевые операции
    "socket", "requests", "urllib", "http", "ftplib", "smtplib",
    "httpx", "aiohttp",
    # Сериализация (потенциально опасная)
    "pickle", "marshal", "shelve", "dbm",
    # Многопоточность/многопроцессность
    "multiprocessing", "threading", "asyncio", "_thread", "concurrent",
    # Низкоуровневый доступ
    "ctypes", "cffi", "mmap",
    # Другие потенциально опасные
    "importlib", "builtins", "code", "codeop",
})

# Запрещённые встроенные функции
FORBIDDEN_BUILTINS: frozenset[str] = frozenset({
    "exec", "eval", "compile",
    "open", "input",
    "__import__",
    "globals", "locals", "vars",
    "getattr", "setattr", "delattr", "hasattr",
    "breakpoint",
    "memoryview",
})

# Запрещённые паттерны в коде (regex)
FORBIDDEN_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"subprocess\."),      # Subprocess вызовы
    re.compile(r"os\.system"),        # Системные команды
    re.compile(r"os\.popen"),         # Пайпы
)

# Безопасные dunder атрибуты (разрешены)
SAFE_DUNDER_ATTRS: frozenset[str] = frozenset({
    "__version__", "__name__", "__doc__", "__len__",
    "__str__", "__repr__", "__iter__", "__next__",
})

# Опасные dunder атрибуты (запрещены)
FORBIDDEN_DUNDER_ATTRS: frozenset[str] = frozenset({
    "__class__", "__bases__", "__subclasses__", "__mro__",
    "__globals__", "__code__", "__builtins__", "__import__",
    "__dict__", "__module__", "__reduce__", "__reduce_ex__",
})


@dataclass
class ValidationResult:
    """Результат валидации кода."""

    is_valid: bool
    errors: list[str] = field(default_factory=list)


class CodeValidator(ast.NodeVisitor):
    """Валидатор Python-кода через AST-анализ."""

    def __init__(self) -> None:
        self.violations: list[str] = []

    def visit_Import(self, node: ast.Import) -> None:
        """Проверка import statements."""
        for alias in node.names:
            module_name = alias.name.split(".")[0]
            if module_name in FORBIDDEN_IMPORTS:
                self.violations.append(f"Запрещённый импорт: {alias.name}")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        """Проверка from ... import statements."""
        if node.module:
            module_name = node.module.split(".")[0]
            if module_name in FORBIDDEN_IMPORTS:
                self.violations.append(f"Запрещённый импорт: from {node.module}")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        """Проверка вызовов функций."""
        if isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_BUILTINS:
                self.violations.append(f"Запрещённая функция: {node.func.id}()")
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        """Проверка доступа к атрибутам."""
        # Проверка опасных dunder атрибутов
        if node.attr in FORBIDDEN_DUNDER_ATTRS:
            self.violations.append(f"Запрещённый атрибут: {node.attr}")
        self.generic_visit(node)


def validate_code(code: str) -> ValidationResult:
    """
    Валидирует Python-код на наличие опасных конструкций.

    Args:
        code: Исходный Python-код для проверки.

    Returns:
        ValidationResult с флагом валидности и списком ошибок.
    """
    errors: list[str] = []

    # Проверка синтаксиса и AST-анализ
    try:
        tree = ast.parse(code)
        validator = CodeValidator()
        validator.visit(tree)
        errors.extend(validator.violations)
    except SyntaxError as e:
        errors.append(f"Синтаксическая ошибка: {e.msg} (строка {e.lineno})")
        return ValidationResult(is_valid=False, errors=errors)

    # Проверка паттернов регулярными выражениями
    for pattern in FORBIDDEN_PATTERNS:
        if pattern.search(code):
            errors.append(f"Запрещённый паттерн: {pattern.pattern}")

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
    )
