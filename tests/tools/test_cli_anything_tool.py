"""Unit tests for tools.cli_anything_tool.

Covers:
  - JSON envelope shape
  - Harness name whitelist (rejects rm, curl, path traversal, etc.)
  - Argument validation (rejects shell metacharacters)
  - Timeout clamping
  - list + describe + invoke + install handler contracts
  - Registry integration (four tools registered under cli_anything_core)

No real harness is installed; every test uses fake binaries or patches
subprocess to keep the suite hermetic.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import textwrap
from pathlib import Path
from unittest.mock import patch

import pytest

import tools.cli_anything_tool as cat  # noqa: E402 — module under test
from tools.registry import registry


# ---------------------------------------------------------------------------
# Fixtures — hermetic fake PATH with throwaway cli-anything-* shims
# ---------------------------------------------------------------------------


@pytest.fixture
def fake_bin_dir(tmp_path, monkeypatch):
    """Create a PATH dir with a working cli-anything-mock shim.

    The shim is a tiny shell script that echoes its --json arg presence and
    exits 0.  Lets us exercise the real subprocess path without installing
    anything.
    """
    d = tmp_path / "bin"
    d.mkdir()

    shim = d / "cli-anything-mock"
    shim.write_text(
        textwrap.dedent(
            """\
            #!/usr/bin/env bash
            # Prints a tiny JSON doc so the parser branch is exercised.
            if [[ " $* " == *" --json "* ]]; then
                printf '{"mock": true, "args": %d}\\n' "$#"
            else
                printf 'plain text output args=%d\\n' "$#"
            fi
            """
        )
    )
    shim.chmod(shim.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)

    monkeypatch.setenv("PATH", f"{d}{os.pathsep}{os.environ['PATH']}")
    return d


@pytest.fixture
def empty_path(monkeypatch, tmp_path):
    """Strip PATH to a single empty dir so `which` finds nothing."""
    d = tmp_path / "empty_bin"
    d.mkdir()
    monkeypatch.setenv("PATH", str(d))
    return d


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


class TestNameValidation:
    @pytest.mark.parametrize(
        "name",
        [
            "rm",
            "curl",
            "/bin/sh",
            "cli-anything-",
            "cli-anything-../escape",
            "Cli-Anything-Upper",  # pattern requires lowercase
            "",
            None,
            123,
        ],
    )
    def test_bad_names_rejected(self, name):
        err = cat._validate_harness_name(name)
        assert err is not None, f"{name!r} should have been rejected"

    @pytest.mark.parametrize(
        "name",
        ["cli-anything-mermaid", "cli-anything-ollama", "cli-anything-obs-studio"],
    )
    def test_good_names_pass(self, name):
        assert cat._validate_harness_name(name) is None


class TestArgValidation:
    def test_empty_list_ok(self):
        assert cat._validate_args([]) is None

    def test_plain_args_ok(self):
        assert cat._validate_args(["render", "--input", "x.md"]) is None

    @pytest.mark.parametrize(
        "bad_arg",
        [
            "`whoami`",
            "$(rm -rf /)",
            "with\nnewline",
            "with\rcarriage-return",
        ],
    )
    def test_metacharacters_rejected(self, bad_arg):
        err = cat._validate_args(["ok", bad_arg])
        assert err is not None

    def test_non_string_rejected(self):
        assert cat._validate_args(["ok", 42]) is not None


class TestTimeoutClamp:
    def test_default_when_none(self):
        assert cat._clamp_timeout(None) == cat._DEFAULT_TIMEOUT

    def test_default_when_garbage(self):
        assert cat._clamp_timeout("not-a-number") == cat._DEFAULT_TIMEOUT

    def test_floor(self):
        assert cat._clamp_timeout(0) == 1
        assert cat._clamp_timeout(-100) == 1

    def test_ceiling(self):
        assert cat._clamp_timeout(99_999) == cat._MAX_TIMEOUT


# ---------------------------------------------------------------------------
# _handle_list
# ---------------------------------------------------------------------------


class TestHandleList:
    def test_finds_shim(self, fake_bin_dir):
        out = json.loads(cat._handle_list({}))
        assert out["ok"] is True
        names = [h["name"] for h in out["harnesses"]]
        assert "cli-anything-mock" in names

    def test_empty_when_no_harnesses(self, empty_path):
        out = json.loads(cat._handle_list({}))
        assert out["ok"] is True
        assert out["count"] == 0


# ---------------------------------------------------------------------------
# _handle_describe
# ---------------------------------------------------------------------------


class TestHandleDescribe:
    def test_rejects_bad_name(self):
        out = json.loads(cat._handle_describe({"name": "rm"}))
        assert out["ok"] is False

    def test_reports_missing_binary(self, empty_path):
        out = json.loads(cat._handle_describe({"name": "cli-anything-gimp"}))
        assert out["ok"] is False
        assert "not on PATH" in out["error"]

    def test_executes_help(self, fake_bin_dir):
        out = json.loads(cat._handle_describe({"name": "cli-anything-mock"}))
        assert out["ok"] is True
        # Our shim ignores --help and returns plain text — but returncode is
        # still reported which is the contract we care about.
        assert "returncode" in out


# ---------------------------------------------------------------------------
# _handle_invoke
# ---------------------------------------------------------------------------


class TestHandleInvoke:
    def test_rejects_bad_name(self):
        out = json.loads(cat._handle_invoke({"name": "rm", "args": []}))
        assert out["ok"] is False

    def test_rejects_non_list_args(self):
        out = json.loads(
            cat._handle_invoke({"name": "cli-anything-mock", "args": "a b"})
        )
        assert out["ok"] is False

    def test_rejects_shell_metacharacters_in_args(self, fake_bin_dir):
        out = json.loads(
            cat._handle_invoke(
                {"name": "cli-anything-mock", "args": ["`whoami`"]}
            )
        )
        assert out["ok"] is False

    def test_rejects_missing_binary(self, empty_path):
        out = json.loads(
            cat._handle_invoke(
                {"name": "cli-anything-gimp", "args": ["--version"]}
            )
        )
        assert out["ok"] is False
        assert "not on PATH" in out["error"]

    def test_auto_appends_json_flag(self, fake_bin_dir):
        out = json.loads(
            cat._handle_invoke({"name": "cli-anything-mock", "args": ["run"]})
        )
        # Shim treats presence of --json as the JSON-output branch.
        assert out["ok"] is True
        assert out["returncode"] == 0
        assert out["stdout_json"] is not None
        assert out["stdout_json"]["mock"] is True

    def test_respects_existing_json_flag(self, fake_bin_dir):
        out = json.loads(
            cat._handle_invoke(
                {"name": "cli-anything-mock", "args": ["--json", "run"]}
            )
        )
        assert out["stdout_json"]["args"] == 2  # --json + run, not 3

    def test_cwd_must_exist(self, fake_bin_dir):
        out = json.loads(
            cat._handle_invoke(
                {
                    "name": "cli-anything-mock",
                    "args": [],
                    "cwd": "/definitely/not/a/dir",
                }
            )
        )
        assert out["ok"] is False
        assert "not an existing directory" in out["error"]

    def test_strips_secrets_from_env(self, fake_bin_dir, monkeypatch):
        """Secret env vars must not leak into the subprocess."""
        monkeypatch.setenv("OPENAI_API_KEY", "sk-should-not-leak")
        monkeypatch.setenv("SOMETHING_TOKEN", "secret")

        # Replace the shim with one that prints the env.
        shim = fake_bin_dir / "cli-anything-envdump"
        shim.write_text(
            "#!/usr/bin/env bash\n"
            "printf '{\"env_keys\": \"'; env | cut -d= -f1 | tr '\\n' ',' ; printf '\"}'\n"
        )
        shim.chmod(0o755)

        out = json.loads(
            cat._handle_invoke(
                {"name": "cli-anything-envdump", "args": []}
            )
        )
        assert out["ok"] is True
        env_keys = out["stdout_json"]["env_keys"]
        assert "OPENAI_API_KEY" not in env_keys
        assert "SOMETHING_TOKEN" not in env_keys


# ---------------------------------------------------------------------------
# _handle_install
# ---------------------------------------------------------------------------


class TestHandleInstall:
    def test_rejects_non_harness_package(self):
        out = json.loads(cat._handle_install({"package": "requests"}))
        assert out["ok"] is False

    def test_rejects_version_with_metacharacters(self):
        out = json.loads(
            cat._handle_install(
                {"package": "cli-anything-mermaid", "version": ";rm -rf /"}
            )
        )
        assert out["ok"] is False

    def test_defaults_to_dry_run(self):
        # Patch subprocess.run so we never actually touch pip.
        with patch("tools.cli_anything_tool.subprocess.run") as mock:
            mock.return_value = subprocess.CompletedProcess(
                args=[], returncode=0, stdout="Would install cli-anything-mermaid",
                stderr="",
            )
            out = json.loads(
                cat._handle_install({"package": "cli-anything-mermaid"})
            )
            assert out["ok"] is True
            assert out["dry_run"] is True
            # Verify --dry-run was actually passed to pip.
            cmd = mock.call_args[0][0]
            assert "--dry-run" in cmd

    def test_confirm_skips_dry_run(self):
        with patch("tools.cli_anything_tool.subprocess.run") as mock:
            mock.return_value = subprocess.CompletedProcess(
                args=[], returncode=0, stdout="", stderr="",
            )
            out = json.loads(
                cat._handle_install(
                    {"package": "cli-anything-mermaid", "confirm": True}
                )
            )
            assert out["ok"] is True
            assert out["dry_run"] is False
            cmd = mock.call_args[0][0]
            assert "--dry-run" not in cmd


# ---------------------------------------------------------------------------
# Registry integration
# ---------------------------------------------------------------------------


class TestRegistryIntegration:
    def test_four_tools_registered(self):
        names = {
            n for n in registry.get_all_tool_names() if n.startswith("cli_anything_")
        }
        assert names == {
            "cli_anything_list",
            "cli_anything_describe",
            "cli_anything_invoke",
            "cli_anything_install",
        }

    def test_all_under_same_toolset(self):
        for name in [
            "cli_anything_list",
            "cli_anything_describe",
            "cli_anything_invoke",
            "cli_anything_install",
        ]:
            e = registry.get_entry(name)
            assert e is not None
            assert e.toolset == "cli_anything_core"

    def test_schemas_well_formed(self):
        for name in [
            "cli_anything_list",
            "cli_anything_describe",
            "cli_anything_invoke",
            "cli_anything_install",
        ]:
            e = registry.get_entry(name)
            schema = e.schema
            assert "description" in schema
            assert "parameters" in schema
            assert schema["parameters"].get("type") == "object"
