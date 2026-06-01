"""Tests for qiqiclaw_constants module."""

import os
from pathlib import Path
from unittest.mock import patch

import pytest

import qiqiclaw_constants
from qiqiclaw_constants import get_default_hermes_root, get_qiqiclaw_home, is_container


class TestGetQiqiclawHome:
    """Tests for active QiQi claw home resolution."""

    def test_defaults_to_qiqiclaw_home_under_user_home(self, tmp_path, monkeypatch):
        monkeypatch.delenv("QIQICLAW_HOME", raising=False)
        monkeypatch.delenv("HERMES_HOME", raising=False)
        monkeypatch.setattr(Path, "home", lambda: tmp_path)
        assert get_qiqiclaw_home() == tmp_path / ".qiqiclaw"

    def test_qiqiclaw_home_env_wins(self, tmp_path, monkeypatch):
        custom = tmp_path / "custom"
        legacy = tmp_path / "legacy"
        monkeypatch.setenv("QIQICLAW_HOME", str(custom))
        monkeypatch.setenv("HERMES_HOME", str(legacy))
        assert get_qiqiclaw_home() == custom

    def test_hermes_home_env_is_legacy_fallback(self, tmp_path, monkeypatch):
        legacy = tmp_path / "legacy"
        monkeypatch.delenv("QIQICLAW_HOME", raising=False)
        monkeypatch.setenv("HERMES_HOME", str(legacy))
        assert get_qiqiclaw_home() == legacy


class TestGetDefaultHermesRoot:
    """Tests for get_default_hermes_root() — Docker/custom deployment awareness."""

    def test_no_qiqiclaw_home_returns_native(self, tmp_path, monkeypatch):
        """When QIQICLAW_HOME is not set, returns ~/.qiqiclaw."""
        monkeypatch.delenv("QIQICLAW_HOME", raising=False)
        monkeypatch.delenv("HERMES_HOME", raising=False)
        monkeypatch.setattr(Path, "home", lambda: tmp_path)
        assert get_default_hermes_root() == tmp_path / ".qiqiclaw"

    def test_qiqiclaw_home_is_native(self, tmp_path, monkeypatch):
        """When QIQICLAW_HOME = ~/.qiqiclaw, returns ~/.qiqiclaw."""
        native = tmp_path / ".qiqiclaw"
        native.mkdir()
        monkeypatch.setattr(Path, "home", lambda: tmp_path)
        monkeypatch.setenv("QIQICLAW_HOME", str(native))
        assert get_default_hermes_root() == native

    def test_qiqiclaw_home_is_profile(self, tmp_path, monkeypatch):
        """When QIQICLAW_HOME is a profile under ~/.qiqiclaw, returns ~/.qiqiclaw."""
        native = tmp_path / ".qiqiclaw"
        profile = native / "profiles" / "coder"
        profile.mkdir(parents=True)
        monkeypatch.setattr(Path, "home", lambda: tmp_path)
        monkeypatch.setenv("QIQICLAW_HOME", str(profile))
        assert get_default_hermes_root() == native

    def test_qiqiclaw_home_is_docker(self, tmp_path, monkeypatch):
        """When QIQICLAW_HOME points outside ~/.qiqiclaw (Docker), returns QIQICLAW_HOME."""
        docker_home = tmp_path / "opt" / "data"
        docker_home.mkdir(parents=True)
        monkeypatch.setattr(Path, "home", lambda: tmp_path)
        monkeypatch.setenv("QIQICLAW_HOME", str(docker_home))
        assert get_default_hermes_root() == docker_home

    def test_qiqiclaw_home_is_custom_path(self, tmp_path, monkeypatch):
        """Any QIQICLAW_HOME outside ~/.qiqiclaw is treated as the root."""
        custom = tmp_path / "my-qiqiclaw-data"
        custom.mkdir()
        monkeypatch.setattr(Path, "home", lambda: tmp_path)
        monkeypatch.setenv("QIQICLAW_HOME", str(custom))
        assert get_default_hermes_root() == custom

    def test_docker_profile_active(self, tmp_path, monkeypatch):
        """When a Docker profile is active (QIQICLAW_HOME=<root>/profiles/<name>),
        returns the Docker root, not the profile dir."""
        docker_root = tmp_path / "opt" / "data"
        profile = docker_root / "profiles" / "coder"
        profile.mkdir(parents=True)
        monkeypatch.setattr(Path, "home", lambda: tmp_path)
        monkeypatch.setenv("QIQICLAW_HOME", str(profile))
        assert get_default_hermes_root() == docker_root


class TestIsContainer:
    """Tests for is_container() — Docker/Podman detection."""

    def _reset_cache(self, monkeypatch):
        """Reset the cached detection result before each test."""
        monkeypatch.setattr(qiqiclaw_constants, "_container_detected", None)

    def test_detects_dockerenv(self, monkeypatch, tmp_path):
        """/.dockerenv triggers container detection."""
        self._reset_cache(monkeypatch)
        monkeypatch.setattr(os.path, "exists", lambda p: p == "/.dockerenv")
        assert is_container() is True

    def test_detects_containerenv(self, monkeypatch, tmp_path):
        """/run/.containerenv triggers container detection (Podman)."""
        self._reset_cache(monkeypatch)
        monkeypatch.setattr(os.path, "exists", lambda p: p == "/run/.containerenv")
        assert is_container() is True

    def test_detects_cgroup_docker(self, monkeypatch, tmp_path):
        """/proc/1/cgroup containing 'docker' triggers detection."""
        import builtins
        self._reset_cache(monkeypatch)
        monkeypatch.setattr(os.path, "exists", lambda p: False)
        cgroup_file = tmp_path / "cgroup"
        cgroup_file.write_text("12:memory:/docker/abc123\n")
        _real_open = builtins.open
        monkeypatch.setattr("builtins.open", lambda p, *a, **kw: _real_open(str(cgroup_file), *a, **kw) if p == "/proc/1/cgroup" else _real_open(p, *a, **kw))
        assert is_container() is True

    def test_negative_case(self, monkeypatch, tmp_path):
        """Returns False on a regular Linux host."""
        import builtins
        self._reset_cache(monkeypatch)
        monkeypatch.setattr(os.path, "exists", lambda p: False)
        cgroup_file = tmp_path / "cgroup"
        cgroup_file.write_text("12:memory:/\n")
        _real_open = builtins.open
        monkeypatch.setattr("builtins.open", lambda p, *a, **kw: _real_open(str(cgroup_file), *a, **kw) if p == "/proc/1/cgroup" else _real_open(p, *a, **kw))
        assert is_container() is False

    def test_caches_result(self, monkeypatch):
        """Second call uses cached value without re-probing."""
        monkeypatch.setattr(qiqiclaw_constants, "_container_detected", True)
        assert is_container() is True
        # Even if we make os.path.exists return False, cached value wins
        monkeypatch.setattr(os.path, "exists", lambda p: False)
        assert is_container() is True
