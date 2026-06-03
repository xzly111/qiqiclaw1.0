"""Tests for `qiqiclaw memory setup [provider]` and JSON provider status."""

from types import SimpleNamespace
from unittest.mock import patch

import qiqiclaw_cli.memory_setup as memory_setup


def test_setup_with_provider_arg_skips_picker():
    args = SimpleNamespace(memory_command="setup", provider="honcho")
    with patch.object(memory_setup, "cmd_setup_provider") as direct, patch.object(
        memory_setup, "cmd_setup"
    ) as picker:
        memory_setup.memory_command(args)
    direct.assert_called_once_with("honcho")
    picker.assert_not_called()


def test_setup_without_provider_arg_uses_picker():
    args = SimpleNamespace(memory_command="setup", provider=None)
    with patch.object(memory_setup, "cmd_setup_provider") as direct, patch.object(
        memory_setup, "cmd_setup"
    ) as picker:
        memory_setup.memory_command(args)
    direct.assert_not_called()
    picker.assert_called_once_with(args)


def test_memory_status_data_exposes_limits_and_providers(monkeypatch, tmp_path):
    monkeypatch.setattr(memory_setup, "get_qiqiclaw_home", lambda: tmp_path)

    class Provider:
        def is_available(self):
            return True

        def get_config_schema(self):
            return [
                {
                    "key": "api_key",
                    "description": "API key",
                    "secret": True,
                    "env_var": "TEST_KEY",
                }
            ]

    monkeypatch.setattr(
        memory_setup,
        "_get_available_providers",
        lambda: [("test", "requires API key", Provider())],
    )
    monkeypatch.setattr(
        "qiqiclaw_cli.config.load_config",
        lambda: {
            "memory": {
                "provider": "test",
                "memory_char_limit": 99,
                "user_char_limit": 55,
            }
        },
    )

    data = memory_setup.memory_status_data()

    assert data["active_provider"] == "test"
    assert data["memory"]["memory_char_limit"] == 99
    assert data["memory"]["user_char_limit"] == 55
    assert data["providers"][0]["fields"][0]["env_var"] == "TEST_KEY"


def test_set_memory_provider_creates_memory_block(monkeypatch):
    saved = {}
    monkeypatch.setattr(memory_setup, "_get_available_providers", lambda: [])
    monkeypatch.setattr("qiqiclaw_cli.config.load_config", lambda: {})
    monkeypatch.setattr("qiqiclaw_cli.config.save_config", lambda cfg: saved.update(cfg))

    result = memory_setup.set_memory_provider("builtin")

    assert result == {"success": True, "active_provider": ""}
    assert saved["memory"]["provider"] == ""
