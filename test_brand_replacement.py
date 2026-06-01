#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QiQi Claw Self-Check Script
Verify core functionality after brand replacement
"""

import sys
import os
from pathlib import Path

def test_imports():
    """Test core module imports"""
    print("=" * 60)
    print("Test 1: Core Module Imports")
    print("=" * 60)

    try:
        from qiqiclaw_constants import (
            get_qiqiclaw_home,
            get_config_path,
            get_skills_dir,
            display_qiqiclaw_home,
            get_subprocess_home
        )
        print("[PASS] hermes_constants imported successfully")

        # Test default path
        home = get_qiqiclaw_home()
        print(f"[PASS] Default home path: {home}")

        # Test QIQICLAW_HOME environment variable
        os.environ['QIQICLAW_HOME'] = '/tmp/test_qiqiclaw'
        from importlib import reload
        import qiqiclaw_constants
        reload(hermes_constants)
        test_home = hermes_constants.get_qiqiclaw_home()
        print(f"[PASS] QIQICLAW_HOME env var test: {test_home}")

        # Cleanup
        del os.environ['QIQICLAW_HOME']

        return True
    except Exception as e:
        print(f"[FAIL] Import failed: {e}")
        return False

def test_pyproject():
    """Test pyproject.toml configuration"""
    print("\n" + "=" * 60)
    print("Test 2: pyproject.toml Configuration")
    print("=" * 60)

    try:
        # Try to import tomli for parsing
        try:
            import tomli
        except ImportError:
            # Fallback to manual parsing
            print("[WARN] tomli not installed, using manual parsing")
            pyproject_path = Path(__file__).parent / "pyproject.toml"
            with open(pyproject_path, 'r', encoding='utf-8') as f:
                content = f.read()

            if 'name = "qiqiclaw"' in content:
                print('[PASS] Package name is correct: qiqiclaw')
            else:
                print('[FAIL] Package name is incorrect')
                return False

            if 'qiqiclaw = "qiqiclaw_cli.main:main"' in content:
                print('[PASS] qiqiclaw command entry point exists')
            else:
                print('[FAIL] qiqiclaw command entry point missing')
                return False

            if 'qiqiclaw = "qiqiclaw_cli.main:main"' in content:
                print('[PASS] qiqiclaw command entry point preserved (backward compat)')

            return True

        # Use tomli if available
        pyproject_path = Path(__file__).parent / "pyproject.toml"
        with open(pyproject_path, "rb") as f:
            data = tomli.load(f)

        package_name = data.get("project", {}).get("name")
        if package_name == "qiqiclaw":
            print(f"[PASS] Package name correct: {package_name}")
        else:
            print(f"[FAIL] Package name incorrect: {package_name} (should be qiqiclaw)")
            return False

        scripts = data.get("project", {}).get("scripts", {})
        if "qiqiclaw" in scripts:
            print(f"[PASS] qiqiclaw command entry point exists: {scripts['qiqiclaw']}")
        else:
            print("[FAIL] qiqiclaw command entry point missing")
            return False

        if "qiqiclaw" in scripts:
            print(f"[PASS] qiqiclaw command entry point preserved: {scripts['qiqiclaw']}")

        return True
    except Exception as e:
        print(f"[FAIL] pyproject.toml validation failed: {e}")
        return False

def test_scripts():
    """Test launcher scripts"""
    print("\n" + "=" * 60)
    print("Test 3: Launcher Scripts")
    print("=" * 60)

    try:
        qiqiclaw_script = Path(__file__).parent / "qiqiclaw"
        hermes_script = Path(__file__).parent / "qiqiclaw"

        if qiqiclaw_script.exists():
            print(f"[PASS] qiqiclaw script exists: {qiqiclaw_script}")
        else:
            print("[FAIL] qiqiclaw script does not exist")
            return False

        if hermes_script.exists():
            print(f"[PASS] qiqiclaw script exists (backward compat): {hermes_script}")

        # Check script content
        with open(qiqiclaw_script, 'r', encoding='utf-8') as f:
            content = f.read()
            if 'qiqiclaw_cli.main:main' in content or 'from qiqiclaw_cli.main import main' in content:
                print("[PASS] qiqiclaw script entry point correct")
            else:
                print("[FAIL] qiqiclaw script entry point incorrect")
                return False

        return True
    except Exception as e:
        print(f"[FAIL] Script validation failed: {e}")
        return False

def test_backward_compatibility():
    """Test backward compatibility"""
    print("\n" + "=" * 60)
    print("Test 4: Backward Compatibility")
    print("=" * 60)

    try:
        from qiqiclaw_constants import get_qiqiclaw_home

        # Test QIQICLAW_HOME env var (backward compat)
        os.environ['QIQICLAW_HOME'] = '/tmp/test_hermes'
        from importlib import reload
        import qiqiclaw_constants
        reload(hermes_constants)
        test_home = hermes_constants.get_qiqiclaw_home()

        if 'test_hermes' in str(test_home):
            print(f"[PASS] QIQICLAW_HOME backward compat: {test_home}")
        else:
            print(f"[FAIL] QIQICLAW_HOME backward compat failed: {test_home}")
            del os.environ['QIQICLAW_HOME']
            return False

        del os.environ['QIQICLAW_HOME']

        # Test QIQICLAW_HOME priority
        os.environ['QIQICLAW_HOME'] = '/tmp/qiqiclaw_priority'
        os.environ['QIQICLAW_HOME'] = '/tmp/hermes_priority'
        reload(hermes_constants)
        priority_home = hermes_constants.get_qiqiclaw_home()

        if 'qiqiclaw_priority' in str(priority_home):
            print(f"[PASS] QIQICLAW_HOME priority correct: {priority_home}")
        else:
            print(f"[FAIL] QIQICLAW_HOME priority incorrect: {priority_home}")
            del os.environ['QIQICLAW_HOME']
            del os.environ['QIQICLAW_HOME']
            return False

        # Cleanup
        del os.environ['QIQICLAW_HOME']
        del os.environ['QIQICLAW_HOME']

        return True
    except Exception as e:
        print(f"[FAIL] Backward compatibility test failed: {e}")
        # Cleanup
        if 'QIQICLAW_HOME' in os.environ:
            del os.environ['QIQICLAW_HOME']
        if 'QIQICLAW_HOME' in os.environ:
            del os.environ['QIQICLAW_HOME']
        return False

def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("QiQi Claw Brand Replacement Self-Check")
    print("=" * 60)

    results = []

    # Run tests
    results.append(("Core Module Imports", test_imports()))
    results.append(("pyproject.toml Configuration", test_pyproject()))
    results.append(("Launcher Scripts", test_scripts()))
    results.append(("Backward Compatibility", test_backward_compatibility()))

    # Summary
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status}: {name}")

    print("\n" + "=" * 60)
    print(f"Total: {passed}/{total} tests passed")
    print("=" * 60)

    if passed == total:
        print("\n[SUCCESS] All tests passed! Brand replacement successful.")
        return 0
    else:
        print(f"\n[ERROR] {total - passed} test(s) failed, needs fixing.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
