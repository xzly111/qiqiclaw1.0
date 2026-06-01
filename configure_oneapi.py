#!/usr/bin/env python3
"""Compatibility wrapper for scripts/setup/configure_oneapi.py."""

from runpy import run_path
from pathlib import Path

run_path(str(Path(__file__).parent / "scripts" / "setup" / "configure_oneapi.py"), run_name="__main__")
