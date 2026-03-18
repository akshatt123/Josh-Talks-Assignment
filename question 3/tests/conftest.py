"""Pytest bootstrap for local imports.

This test configuration inserts the project root into `sys.path` so tests can
import `spell_pipeline` modules without packaging/install steps.
"""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
