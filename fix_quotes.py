#!/usr/bin/env python3
"""Compatibility wrapper for scripts/tools/fix_quotes.py."""

from runpy import run_path
from pathlib import Path

run_path(str(Path(__file__).parent / "scripts" / "tools" / "fix_quotes.py"), run_name="__main__")
