"""Config file recovery tests."""

import yaml


def test_load_config_seeds_empty_config_file(tmp_path, monkeypatch):
    home = tmp_path / ".qiqiclaw"
    home.mkdir()
    config_path = home / "config.yaml"
    config_path.write_text("", encoding="utf-8")
    monkeypatch.setenv("QIQICLAW_HOME", str(home))

    from qiqiclaw_cli import config as config_mod

    config = config_mod.load_config()

    assert config_path.stat().st_size > 0
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert isinstance(raw, dict)
    assert raw.get("model") == config_mod.DEFAULT_CONFIG["model"]
    assert config["model"] == config_mod.DEFAULT_CONFIG["model"]

