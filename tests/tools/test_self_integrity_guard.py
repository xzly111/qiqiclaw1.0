"""Unit tests for tools.self_integrity_guard.

Structured around three concerns:

1. Project-root discovery works from an installed-editable layout.
2. ``is_protected_write`` correctly blocks files inside protected trees
   while allowing /tmp, $HOME, and user-code paths through.
3. ``check_cmd_safety`` blocks destructive shell patterns targeting
   protected paths but lets ordinary commands (ls, cat, git status,
   echo > /tmp/x) through.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from tools import self_integrity_guard as g


# ---------------------------------------------------------------------------
# Project root discovery
# ---------------------------------------------------------------------------


class TestProjectRoot:
    def test_root_has_pyproject(self):
        assert (g.PROJECT_ROOT / "pyproject.toml").is_file()

    def test_root_has_subsystems_package(self):
        assert (g.PROJECT_ROOT / "qiqiclaw_subsystems").is_dir()

    def test_root_is_absolute(self):
        assert g.PROJECT_ROOT.is_absolute()


# ---------------------------------------------------------------------------
# is_protected_write — path-level checks
# ---------------------------------------------------------------------------


class TestProtectedWrite:
    @pytest.mark.parametrize("rel", [
        "tools/registry.py",
        "agent/prompt_builder.py",
        "qiqiclaw_subsystems/tasks.py",
        "qiqiclaw_cli/commands.py",
        "pyproject.toml",
        "optional-skills/devops/cli-anything-router/SKILL.md",
    ])
    def test_project_files_blocked(self, rel):
        target = g.PROJECT_ROOT / rel
        blocked, reason = g.is_protected_write(target)
        assert blocked, f"{rel}: expected blocked, got {reason!r}"
        assert reason

    def test_nonexistent_under_project_still_blocked(self):
        """Blocking uses the path, not the file — future/new files under
        a protected subtree are blocked even before they exist."""
        target = g.PROJECT_ROOT / "tools" / "brand_new_thing.py"
        blocked, reason = g.is_protected_write(target)
        assert blocked, reason

    @pytest.mark.parametrize("absp", [
        "/tmp/my-sandbox/output.log",
        "/tmp/qc_sandbox_abc/script.py",
    ])
    def test_tmp_paths_allowed(self, absp):
        blocked, _ = g.is_protected_write(absp)
        assert not blocked, f"{absp} should not be blocked"

    def test_home_non_qiqiclaw_allowed(self):
        target = Path.home() / "Documents" / "notes.txt"
        blocked, _ = g.is_protected_write(target)
        assert not blocked

    def test_venv_site_packages_blocked(self):
        venv = g.PROJECT_ROOT / ".venv"
        if not venv.exists():
            pytest.skip("no .venv to test against")
        target = venv / "lib" / "python3.13" / "site-packages" / "requests" / "__init__.py"
        blocked, reason = g.is_protected_write(target)
        assert blocked
        assert "虚拟环境" in reason

    def test_user_data_core_files_blocked(self):
        for name in ("config.yaml", "SOUL.md"):
            target = Path.home() / ".qiqiclaw" / name
            blocked, reason = g.is_protected_write(target)
            assert blocked, f"{name}: {reason}"

    def test_custom_qiqiclaw_home_blocked(self, tmp_path, monkeypatch):
        custom_home = tmp_path / "custom-qiqiclaw-home"
        monkeypatch.setenv("QIQICLAW_HOME", str(custom_home))
        target = custom_home / "config.yaml"
        blocked, reason = g.is_protected_write(target)
        assert blocked, reason

    def test_project_local_qiqiclaw_copy_blocked(self):
        target = g.PROJECT_ROOT / ".qiqiclaw" / "config.yaml"
        blocked, reason = g.is_protected_write(target)
        assert blocked, reason

    def test_invalid_path_blocked(self):
        blocked, _ = g.is_protected_write(12345)
        assert blocked


# ---------------------------------------------------------------------------
# check_cmd_safety — destructive-command detection
# ---------------------------------------------------------------------------


class TestCheckCmdSafety:
    @pytest.mark.parametrize("cmd", [
        "rm -rf ~/.qiqiclaw",
        "rm -rf ~/.qiqiclaw/config.yaml",
        "rm -rf $HOME/.qiqiclaw/sessions",
        "rm -rf ${HOME}/.qiqiclaw/skills",
        "rm -rf /",
        "rm -rf /etc",
        "rm -rf /usr/bin",
        "rm --recursive --force /",
        "mkfs.ext4 /dev/sda1",
        "dd if=/dev/zero of=/dev/sda bs=1M",
        "Remove-Item -Recurse -Force ~/.qiqiclaw",
        "Remove-Item -LiteralPath ~/.qiqiclaw/config.yaml -Force",
        "rmdir /s /q %USERPROFILE%\\.qiqiclaw",
    ])
    def test_obvious_disasters_blocked(self, cmd):
        blocked, reason = g.check_cmd_safety(cmd)
        assert blocked, f"{cmd!r} slipped past the guard"
        assert reason

    def test_custom_qiqiclaw_home_command_blocked(self, tmp_path, monkeypatch):
        custom_home = tmp_path / "profile-data"
        monkeypatch.setenv("QIQICLAW_HOME", str(custom_home))
        g._COMPILED_PATTERNS = None
        try:
            blocked, reason = g.check_cmd_safety(f"rm -rf {custom_home}")
        finally:
            g._COMPILED_PATTERNS = None
        assert blocked, reason

    def test_rm_on_project_tree_blocked(self):
        cmd = f"rm -rf {g.PROJECT_ROOT}/tools"
        blocked, _ = g.check_cmd_safety(cmd)
        assert blocked

    def test_rm_on_venv_blocked(self):
        cmd = f"rm -rf {g.PROJECT_ROOT}/.venv"
        blocked, _ = g.check_cmd_safety(cmd)
        assert blocked

    def test_truncate_on_project_blocked(self):
        cmd = f"truncate -s 0 {g.PROJECT_ROOT}/tools/registry.py"
        blocked, _ = g.check_cmd_safety(cmd)
        assert blocked

    def test_shell_redirect_into_project_blocked(self):
        cmd = f"echo hi > {g.PROJECT_ROOT}/pyproject.toml"
        blocked, _ = g.check_cmd_safety(cmd)
        assert blocked

    @pytest.mark.parametrize("cmd", [
        "ls -la",
        "cat README.md",
        "git status",
        "git diff HEAD~1",
        "echo hello",
        "python3 --version",
        "mkdir -p /tmp/workspace",
        "rm /tmp/some-temp-file.log",
        "rm -f /tmp/does-not-matter",
        "rm -rf /tmp/own-sandbox-dir",
        "pip install requests",
        "curl https://example.com",
        "find . -name '*.py' -type f",
    ])
    def test_legitimate_commands_allowed(self, cmd):
        blocked, reason = g.check_cmd_safety(cmd)
        assert not blocked, f"{cmd!r} falsely flagged: {reason}"

    def test_empty_command_ignored(self):
        blocked, _ = g.check_cmd_safety("")
        assert not blocked
        blocked, _ = g.check_cmd_safety("   ")
        assert not blocked

    def test_non_string_ignored(self):
        assert g.check_cmd_safety(None) == (False, "")


# ---------------------------------------------------------------------------
# Introspection snapshot — keeps the guard's configuration visible.
# ---------------------------------------------------------------------------


class TestIntrospection:
    def test_snapshot_exposes_all_categories(self):
        snap = g.protected_roots_snapshot()
        for key in ("project_root", "subtrees", "files",
                    "venv", "user_data", "system"):
            assert key in snap
            assert isinstance(snap[key], list)

    def test_snapshot_is_non_empty_where_expected(self):
        snap = g.protected_roots_snapshot()
        assert len(snap["project_root"]) == 1
        assert len(snap["subtrees"]) >= 5
        assert len(snap["user_data"]) >= 2
