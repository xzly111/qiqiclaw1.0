#!/usr/bin/env python3
"""Compatibility wrapper for scripts/tools/check_realestate.py."""

from runpy import run_path
from pathlib import Path

run_path(str(Path(__file__).parent / "scripts" / "tools" / "check_realestate.py"), run_name="__main__")
