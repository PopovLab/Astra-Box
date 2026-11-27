"""Конфигурация pytest для headless-тестов Astra-Box.

Гарантирует, что корень репозитория есть в ``sys.path`` (импорты ``AstraBox.*``
и ``core.*``) даже без editable-установки проекта.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
