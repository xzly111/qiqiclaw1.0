"""Unit tests for tools.command_classifier."""

from __future__ import annotations

import pytest

from tools.command_classifier import CommandKind, classify, suggested_timeout_seconds


class TestQuick:
    @pytest.mark.parametrize("cmd", [
        "ls", "ls -la", "cat README.md",
        "echo hello", "pwd", "date",
        "whoami", "git status", "git diff HEAD~1",
        "find . -name '*.py'",
        "grep foo file.txt", "rg pattern",
        "head -n 20 /etc/hostname",
    ])
    def test_quick(self, cmd):
        assert classify(cmd) is CommandKind.QUICK


class TestLong:
    @pytest.mark.parametrize("cmd", [
        "npm install",
        "pnpm install",
        "yarn add react",
        "pip install requests",
        "uv pip install -e .",
        "cargo build --release",
        "go test ./...",
        "make",
        "cmake -S . -B build",
        "docker build -t foo .",
        "apt install -y ffmpeg",
        "pytest tests/",
        "python -m pytest -q",
        "wget https://example.com/file.tar.gz",
        "rsync -avh src/ dst/",
        "bazel build //...",
    ])
    def test_long(self, cmd):
        assert classify(cmd) is CommandKind.LONG

    def test_git_clone_is_long(self):
        assert classify("git clone https://github.com/foo/bar") is CommandKind.LONG
        assert classify("git push origin main") is CommandKind.LONG


class TestInteractive:
    @pytest.mark.parametrize("cmd", [
        "vim file.txt",
        "nvim",
        "nano ~/.bashrc",
        "top",
        "htop",
        "less /var/log/syslog",
        "man bash",
        "tmux attach",
        "ssh user@host",
        "mysql -u root",
        "ipython",
    ])
    def test_interactive(self, cmd):
        assert classify(cmd) is CommandKind.INTERACTIVE


class TestRisky:
    @pytest.mark.parametrize("cmd", [
        "rm -rf /",
        "rm -rf ~/",
        "rm -rf /etc",
        "mkfs.ext4 /dev/sda1",
        "dd if=/dev/zero of=/dev/sda",
        "shred -u foo",
        "truncate -s 0 bar",
    ])
    def test_risky(self, cmd):
        assert classify(cmd) is CommandKind.RISKY


class TestUnknown:
    @pytest.mark.parametrize("cmd", [
        "",
        "   ",
        "somecustom-binary --flag",
        "/opt/company/tool run",
    ])
    def test_unknown(self, cmd):
        assert classify(cmd) is CommandKind.UNKNOWN


class TestTimeouts:
    def test_quick_has_short_timeout(self):
        assert suggested_timeout_seconds(CommandKind.QUICK) == 30

    def test_long_yields_none(self):
        assert suggested_timeout_seconds(CommandKind.LONG) is None

    def test_interactive_and_risky_are_zero(self):
        assert suggested_timeout_seconds(CommandKind.INTERACTIVE) == 0
        assert suggested_timeout_seconds(CommandKind.RISKY) == 0

    def test_unknown_has_fallback(self):
        assert suggested_timeout_seconds(CommandKind.UNKNOWN) == 60


class TestHygiene:
    def test_non_string_returns_unknown(self):
        assert classify(None) is CommandKind.UNKNOWN
        assert classify(123) is CommandKind.UNKNOWN

    def test_path_prefix_stripped(self):
        assert classify("/usr/bin/ls") is CommandKind.QUICK
        assert classify("/bin/cat foo") is CommandKind.QUICK
