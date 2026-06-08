"""Tests for Windows compatibility of process management code.

Verifies that os.setsid and os.killpg are never called unconditionally,
and that each module uses a platform guard before invoking POSIX-only functions.
"""

import ast
from unittest.mock import MagicMock, patch

import pytest
from pathlib import Path

# Files that must have Windows-safe process management
GUARDED_FILES = [
    "tools/environments/local.py",
    "tools/process_registry.py",
    "tools/code_execution_tool.py",
    "gateway/platforms/whatsapp.py",
]

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def _get_preexec_fn_values(filepath: Path) -> list:
    """Find all preexec_fn= keyword arguments in Popen calls."""
    source = filepath.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(filepath))
    values = []
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "preexec_fn":
            values.append(ast.dump(node.value))
    return values


class TestNoUnconditionalSetsid:
    """preexec_fn must never be a bare os.setsid reference."""

    @pytest.mark.parametrize("relpath", GUARDED_FILES)
    def test_preexec_fn_is_guarded(self, relpath):
        filepath = PROJECT_ROOT / relpath
        if not filepath.exists():
            pytest.skip(f"{relpath} not found")
        values = _get_preexec_fn_values(filepath)
        for val in values:
            # A bare os.setsid would be: Attribute(value=Name(id='os'), attr='setsid')
            assert "attr='setsid'" not in val or "IfExp" in val or "None" in val, (
                f"{relpath} has unconditional preexec_fn=os.setsid"
            )


class TestIsWindowsConstant:
    """Each guarded file must define _IS_WINDOWS."""

    @pytest.mark.parametrize("relpath", GUARDED_FILES)
    def test_has_is_windows(self, relpath):
        filepath = PROJECT_ROOT / relpath
        if not filepath.exists():
            pytest.skip(f"{relpath} not found")
        source = filepath.read_text(encoding="utf-8")
        assert "_IS_WINDOWS" in source, (
            f"{relpath} missing _IS_WINDOWS platform guard"
        )


class TestKillpgGuarded:
    """os.killpg must always be behind a platform check."""

    @pytest.mark.parametrize("relpath", GUARDED_FILES)
    def test_no_unguarded_killpg(self, relpath):
        filepath = PROJECT_ROOT / relpath
        if not filepath.exists():
            pytest.skip(f"{relpath} not found")
        source = filepath.read_text(encoding="utf-8")
        lines = source.splitlines()
        for i, line in enumerate(lines):
            stripped = line.strip()
            if "os.killpg" in stripped or "os.getpgid" in stripped:
                # Check that there's an _IS_WINDOWS guard in the surrounding context
                context = "\n".join(lines[max(0, i - 15):i + 1])
                assert "_IS_WINDOWS" in context or "else:" in context, (
                    f"{relpath}:{i + 1} has unguarded os.killpg/os.getpgid call"
                )


class TestWindowsDetachFlags:
    def test_local_detects_msys_windows_environment(self, monkeypatch):
        import tools.environments.local as local_mod

        monkeypatch.setattr(local_mod.os, "name", "posix")
        monkeypatch.setattr(local_mod.sys, "platform", "linux")
        monkeypatch.setattr(local_mod.platform, "system", lambda: "Linux")
        monkeypatch.setenv("MSYSTEM", "MINGW64")

        assert local_mod._detect_windows_host() is True

    def test_msys_drive_root_converts_to_valid_windows_root(self, monkeypatch):
        import tools.environments.local as local_mod

        monkeypatch.setattr(local_mod, "_IS_WINDOWS", True)

        assert local_mod._msys_to_windows_path("/c") == "C:\\"
        assert local_mod._msys_to_windows_path("/c/Users/Admin") == r"C:\Users\Admin"

    def test_resolve_safe_cwd_normalizes_msys_path(self, monkeypatch):
        import tools.environments.local as local_mod

        monkeypatch.setattr(local_mod, "_IS_WINDOWS", True)
        monkeypatch.setattr(
            local_mod.os.path,
            "isdir",
            lambda path: path == r"C:\Users\Admin\Project",
        )

        assert local_mod._resolve_safe_cwd("/c/Users/Admin/Project") == r"C:\Users\Admin\Project"

    def test_extract_cwd_from_output_normalizes_msys_path(self, monkeypatch):
        import tools.environments.local as local_mod
        from tools.environments.local import LocalEnvironment

        monkeypatch.setattr(local_mod, "_IS_WINDOWS", True)
        monkeypatch.setattr(
            local_mod.os.path,
            "isdir",
            lambda path: path == r"C:\Users\Admin\Project",
        )

        with patch.object(LocalEnvironment, "init_session", autospec=True, return_value=None):
            env = LocalEnvironment(cwd=r"C:\Users\Admin", timeout=10)

        marker = env._cwd_marker
        result = {"output": f"payload\n{marker}/c/Users/Admin/Project{marker}\n"}
        env._extract_cwd_from_output(result)

        assert env.cwd == r"C:\Users\Admin\Project"
        assert result["output"] == "payload"

    def test_detach_flags_include_job_breakaway_on_windows(self, monkeypatch):
        import qiqiclaw_cli._subprocess_compat as compat

        monkeypatch.setattr(compat, "IS_WINDOWS", True)

        flags = compat.windows_detach_flags()
        assert flags & 0x00000200
        assert flags & 0x00000008
        assert flags & 0x08000000
        assert flags & 0x01000000

    def test_detach_flags_without_breakaway_keeps_other_detach_bits(self, monkeypatch):
        import qiqiclaw_cli._subprocess_compat as compat

        monkeypatch.setattr(compat, "IS_WINDOWS", True)

        flags = compat.windows_detach_flags_without_breakaway()
        assert flags & 0x00000200
        assert flags & 0x00000008
        assert flags & 0x08000000
        assert not flags & 0x01000000

    def test_windows_hide_flags_do_not_detach_stdio(self, monkeypatch):
        import qiqiclaw_cli._subprocess_compat as compat

        monkeypatch.setattr(compat, "IS_WINDOWS", True)

        flags = compat.windows_hide_flags()
        assert flags == 0x08000000
        assert not flags & 0x00000008

    def test_local_foreground_commands_use_hide_not_detach(self):
        source = (PROJECT_ROOT / "tools/environments/local.py").read_text(encoding="utf-8")
        assert "windows_hide_flags" in source
        assert "windows_detach_flags" not in source
        assert "DETACHED_PROCESS" not in source

    def test_local_foreground_popen_uses_hide_flags_on_windows(self, monkeypatch):
        import qiqiclaw_cli._subprocess_compat as compat
        import tools.environments.local as local_mod
        from tools.environments.local import LocalEnvironment

        captured = {}

        def fake_popen(cmd, **kwargs):
            captured["cmd"] = cmd
            captured["kwargs"] = kwargs
            proc = MagicMock()
            proc.stdout = []
            proc.stdin = MagicMock()
            return proc

        monkeypatch.setattr(compat, "IS_WINDOWS", True)
        monkeypatch.setattr(local_mod, "_IS_WINDOWS", True)

        with patch.object(LocalEnvironment, "init_session", autospec=True, return_value=None), \
             patch("tools.environments.local._find_bash", return_value=r"C:\Program Files\Git\bin\bash.exe"), \
             patch("subprocess.Popen", side_effect=fake_popen):
            env = LocalEnvironment(cwd="/tmp", timeout=10)
            env._run_bash("echo HELLO")

        flags = captured["kwargs"]["creationflags"]
        assert flags == 0x08000000
        assert not flags & 0x00000008

    def test_process_registry_background_popen_uses_hide_flags_on_windows(self, monkeypatch):
        import qiqiclaw_cli._subprocess_compat as compat
        import tools.process_registry as registry_mod
        from tools.process_registry import ProcessRegistry

        captured = {}

        def fake_popen(cmd, **kwargs):
            captured["cmd"] = cmd
            captured["kwargs"] = kwargs
            proc = MagicMock()
            proc.pid = 1234
            proc.stdout = []
            proc.poll.return_value = 0
            proc.wait.return_value = 0
            return proc

        monkeypatch.setattr(compat, "IS_WINDOWS", True)
        monkeypatch.setattr(registry_mod, "_IS_WINDOWS", True)

        with patch("tools.process_registry._find_shell", return_value=r"C:\Program Files\Git\bin\bash.exe"), \
             patch("subprocess.Popen", side_effect=fake_popen):
            ProcessRegistry().spawn_local("echo HELLO", cwd="/tmp")

        flags = captured["kwargs"]["creationflags"]
        assert flags == 0x08000000
        assert not flags & 0x00000008
