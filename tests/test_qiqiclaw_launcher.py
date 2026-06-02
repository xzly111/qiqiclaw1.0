from pathlib import Path


def test_project_launcher_uses_desktop_compatible_home_default():
    launcher = Path(__file__).resolve().parents[1] / "qiqiclaw"
    src = launcher.read_text()

    assert 'Path.home() / ".qiqiclaw"' in src
    assert 'script_dir / ".qiqiclaw"' not in src
    assert "HERMES_HOME" not in src


def test_project_launcher_reexecs_venv_python_for_direct_runs():
    launcher = Path(__file__).resolve().parents[1] / "qiqiclaw"
    src = launcher.read_text()

    assert "venv_python.exists()" in src
    assert "os.execv" in src
    assert "qiqiclaw_cli.main" in src


def test_unix_installer_links_project_launcher_not_console_entrypoint():
    installer = Path(__file__).resolve().parents[1] / "scripts" / "install.sh"
    src = installer.read_text()

    assert 'QIQICLAW_BIN="$INSTALL_DIR/qiqiclaw"' in src
    assert 'HERMES_BIN=' not in src
    assert 'ln -sf "$QIQICLAW_BIN" "$command_link_dir/qiqiclaw"' in src
    assert "All CLI commands are global via: qiqiclaw <command>" in src
    assert "fresh terminal can run `qiqiclaw`" in src


def test_windows_installer_creates_project_launcher_cmd():
    installer = Path(__file__).resolve().parents[1] / "scripts" / "install.ps1"
    src = installer.read_text()

    assert '$launcherCmd = "$InstallDir\\qiqiclaw.cmd"' in src
    assert '"%QIQICLAW_PY%" "%~dp0qiqiclaw" %*' in src
    assert "HERMES_HOME" not in src
    assert "HermesHome" not in src
    assert '$qiqiclawBin = "$InstallDir"' in src
    assert '$qiqiclawBin = "$InstallDir\\venv\\Scripts"' not in src
    assert "All CLI commands are global via: qiqiclaw <command>" in src


def test_node_bootstrap_uses_qiqiclaw_data_home_default():
    helper = Path(__file__).resolve().parents[1] / "scripts" / "lib" / "node-bootstrap.sh"
    src = helper.read_text()

    assert 'QIQICLAW_HOME="${QIQICLAW_HOME:-$HOME/.qiqiclaw}"' in src
    assert "HERMES_HOME" not in src


def test_env_example_points_to_qiqiclaw_home_only():
    example = Path(__file__).resolve().parents[1] / ".env.example"
    src = example.read_text()

    assert "~/.qiqiclaw/.env" in src
    assert "~/.hermes/.env" not in src


def test_python_defaults_use_desktop_compatible_home(monkeypatch):
    monkeypatch.delenv("QIQICLAW_HOME", raising=False)

    from qiqiclaw_constants import get_default_qiqiclaw_root, get_qiqiclaw_home

    assert get_qiqiclaw_home() == Path.home() / ".qiqiclaw"
    assert get_default_qiqiclaw_root() == Path.home() / ".qiqiclaw"
