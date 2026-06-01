"""Test env propagation through launcher"""
import os, sys
print(f"QIQICLAW_HOME={os.environ.get('QIQICLAW_HOME', 'NOT SET')}")
print(f"QIQICLAW_HOME={os.environ.get('QIQICLAW_HOME', 'NOT SET')}")
from qiqiclaw_constants import get_qiqiclaw_home
print(f"get_qiqiclaw_home={get_qiqiclaw_home()}")
