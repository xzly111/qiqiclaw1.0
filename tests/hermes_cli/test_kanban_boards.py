"""Tests for QiQiClaw multi-board kanban support."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from qiqiclaw_cli import kanban_db as kb


@pytest.fixture
def kanban_home(tmp_path, monkeypatch):
    home = tmp_path / ".qiqiclaw"
    home.mkdir()
    monkeypatch.setenv("QIQICLAW_HOME", str(home))
    monkeypatch.delenv("QIQICLAW_KANBAN_BOARD", raising=False)
    monkeypatch.delenv("QIQICLAW_KANBAN_DB", raising=False)
    monkeypatch.delenv("QIQICLAW_KANBAN_WORKSPACES_ROOT", raising=False)
    kb._INITIALIZED_PATHS.clear()
    kb.init_db()
    return home


def test_default_board_keeps_legacy_paths(kanban_home):
    assert kb.get_current_board() == "default"
    assert kb.kanban_db_path() == kanban_home / "kanban.db"
    assert kb.workspaces_root() == kanban_home / "kanban" / "workspaces"
    assert kb.worker_logs_dir() == kanban_home / "kanban" / "logs"


def test_named_board_uses_isolated_paths(kanban_home):
    meta = kb.create_board("proj-a", name="Project A")

    assert meta["slug"] == "proj-a"
    assert kb.kanban_db_path(board="proj-a") == (
        kanban_home / "kanban" / "boards" / "proj-a" / "kanban.db"
    )
    assert kb.workspaces_root(board="proj-a") == (
        kanban_home / "kanban" / "boards" / "proj-a" / "workspaces"
    )
    assert kb.worker_logs_dir(board="proj-a") == (
        kanban_home / "kanban" / "boards" / "proj-a" / "logs"
    )


def test_current_board_env_overrides_persisted_board(kanban_home, monkeypatch):
    kb.create_board("filepick")
    kb.create_board("envpick")
    kb.set_current_board("filepick")

    assert kb.get_current_board() == "filepick"
    monkeypatch.setenv("QIQICLAW_KANBAN_BOARD", "envpick")
    assert kb.get_current_board() == "envpick"


def test_tasks_do_not_leak_across_boards(kanban_home):
    kb.create_board("proj-a")
    kb.create_board("proj-b")

    with kb.connect(board="proj-a") as conn:
        kb.create_task(conn, title="Task A", board="proj-a")
    with kb.connect(board="proj-b") as conn:
        kb.create_task(conn, title="Task B", board="proj-b")
    with kb.connect(board="default") as conn:
        titles_default = [task.title for task in kb.list_tasks(conn)]
    with kb.connect(board="proj-a") as conn:
        titles_a = [task.title for task in kb.list_tasks(conn)]
    with kb.connect(board="proj-b") as conn:
        titles_b = [task.title for task in kb.list_tasks(conn)]

    assert titles_default == []
    assert titles_a == ["Task A"]
    assert titles_b == ["Task B"]


def test_default_workdir_applies_to_persistent_workspace_kinds(kanban_home):
    default_dir = kanban_home / "checkout"
    kb.create_board("proj-a", default_workdir=str(default_dir))

    with kb.connect(board="proj-a") as conn:
        tid = kb.create_task(
            conn,
            title="Persistent workspace",
            workspace_kind="dir",
            board="proj-a",
        )
        task = kb.get_task(conn, tid)

    assert task is not None
    assert task.workspace_path == str(default_dir)


def test_default_workdir_can_be_cleared(kanban_home):
    kb.create_board("proj-a", default_workdir=str(kanban_home / "checkout"))

    meta = kb.write_board_metadata("proj-a", default_workdir=None)

    assert meta["default_workdir"] is None


def test_default_spawn_pins_board_environment(kanban_home, monkeypatch):
    captured: dict[str, object] = {}

    class FakeProc:
        pid = 123

    def fake_popen(cmd, *args, **kwargs):
        captured["cmd"] = cmd
        captured["env"] = kwargs.get("env", {})
        return FakeProc()

    kb.create_board("proj-a")
    monkeypatch.setenv("QIQICLAW_KANBAN_BOARD", "proj-a")
    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    task = kb.Task(
        id="t_abc",
        title="worker test",
        body=None,
        assignee="dev",
        status="ready",
        priority=0,
        created_by="user",
        created_at=0,
        started_at=None,
        completed_at=None,
        workspace_kind="scratch",
        workspace_path=None,
        claim_lock=None,
        claim_expires=None,
        tenant=None,
    )

    pid = kb._default_spawn(task, str(kanban_home / "workspace"))
    env = captured["env"]

    assert pid == 123
    assert env["QIQICLAW_KANBAN_BOARD"] == "proj-a"
    assert env["QIQICLAW_KANBAN_TASK"] == "t_abc"
    assert env["QIQICLAW_KANBAN_DB"] == str(kb.kanban_db_path(board="proj-a"))
    assert env["QIQICLAW_KANBAN_WORKSPACES_ROOT"] == str(
        kb.workspaces_root(board="proj-a")
    )


def test_archived_boards_are_hidden_unless_requested(kanban_home):
    kb.create_board("old-proj", name="Old Project")
    with kb.connect(board="old-proj") as conn:
        kb.create_task(conn, title="Archived task", board="old-proj")
    kb.remove_board("old-proj")

    visible = [board["slug"] for board in kb.list_boards()]
    all_boards = kb.list_boards(include_archived=True)

    assert "old-proj" not in visible
    archived = [board for board in all_boards if board["slug"] == "old-proj"]
    assert len(archived) == 1
    assert archived[0]["archived"] is True
    assert archived[0]["name"] == "Old Project"
    assert Path(archived[0]["db_path"]).exists()
