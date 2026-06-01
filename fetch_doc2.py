#!/usr/bin/env python3
"""Compatibility wrapper for scripts/dev/fetch_doc2.py."""

from runpy import run_path
from pathlib import Path

run_path(str(Path(__file__).parent / "scripts" / "dev" / "fetch_doc2.py"), run_name="__main__")
