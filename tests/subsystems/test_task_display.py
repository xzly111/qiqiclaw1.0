"""Tests for qiqiclaw_subsystems.task_display (CLI rendering)."""

import pytest

from qiqiclaw_subsystems.task_display import (
    render_task_compact,
    render_task_detail,
    render_task_list,
    render_task_stream,
    task_status_icon,
)
from qiqiclaw_subsystems.tasks import Task, TaskStatus, TaskStore


@pytest.fixture
def store():
    return TaskStore()


# ----- Icons -----


class TestStatusIcons:
    def test_each_status_has_unique_icon(self):
        icons = {
            task_status_icon(TaskStatus.PENDING, use_color=False),
            task_status_icon(TaskStatus.IN_PROGRESS, use_color=False),
            task_status_icon(TaskStatus.COMPLETED, use_color=False),
        }
        assert len(icons) == 3

    def test_uses_color_adds_ansi(self):
        colored = task_status_icon(TaskStatus.COMPLETED, use_color=True)
        plain = task_status_icon(TaskStatus.COMPLETED, use_color=False)
        assert "\x1b[" in colored
        assert "\x1b[" not in plain


# ----- Compact row -----


class TestCompactRow:
    def test_shows_id_and_subject(self, store):
        store.create("Run tests", description="d")
        task = store.get("1")
        row = render_task_compact(task, use_color=False)
        assert "#1" in row
        assert "Run tests" in row

    def test_active_form_shown_when_in_progress(self, store):
        store.create("Run tests", active_form="Running tests")
        store.update("1", status=TaskStatus.IN_PROGRESS)
        row = render_task_compact(store.get("1"), use_color=False)
        assert "Running tests" in row
        assert "Run tests" not in row

    def test_subject_shown_when_pending(self, store):
        store.create("Run tests", active_form="Running tests")
        row = render_task_compact(store.get("1"), use_color=False)
        # Pending → subject, not activeForm
        assert "Run tests" in row
        assert "Running tests" not in row

    def test_owner_rendered(self, store):
        store.create("T")
        store.update("1", owner="alice")
        row = render_task_compact(store.get("1"), use_color=False)
        assert "(alice)" in row

    def test_blocked_by_rendered_with_unresolved_only(self, store):
        for s in ["A", "B", "C"]:
            store.create(s)
        store.add_block(blocker_id="1", blocked_id="3")
        store.add_block(blocker_id="2", blocked_id="3")
        store.update("1", status=TaskStatus.COMPLETED)

        # Simulate the filtering TaskListTool does — resolved_ids={1}
        row = render_task_compact(
            store.get("3"), use_color=False, resolved_ids={"1"}
        )
        assert "#2" in row
        assert "#1" not in row.split("[blocked by")[1]


# ----- Full panel -----


class TestTaskList:
    def test_empty_shows_title_and_no_rows(self, store):
        out = render_task_list(store, use_color=False)
        assert "Tasks" in out
        assert "No tasks yet" in out

    def test_header_shows_done_count(self, store):
        for s in ["A", "B", "C"]:
            store.create(s)
        store.update("1", status=TaskStatus.COMPLETED)
        out = render_task_list(store, use_color=False)
        assert "1 of 3 done" in out

    def test_each_task_appears_once(self, store):
        for s in ["Alpha", "Beta", "Gamma"]:
            store.create(s)
        out = render_task_list(store, use_color=False)
        assert out.count("#1") == 1
        assert out.count("#2") == 1
        assert out.count("#3") == 1
        assert "Alpha" in out
        assert "Beta" in out
        assert "Gamma" in out

    def test_internal_tasks_hidden(self, store):
        store.create("hidden", metadata={"_internal": True})
        store.create("visible")
        out = render_task_list(store, use_color=False)
        assert "hidden" not in out
        assert "visible" in out

    def test_in_progress_row_colored_not_bold(self, store):
        """Claude-Code-style palette: in-progress dot uses the blue
        status color (``\\x1b[38;5;75m``) and the row text stays on the
        default foreground.  We do NOT bold the row any more — bold on
        white body text was too aggressive on dark terminals.
        """
        store.create("Task")
        store.update("1", status=TaskStatus.IN_PROGRESS)
        out = render_task_list(store, use_color=True, highlight_in_progress=True)
        assert "\x1b[38;5;75m" in out  # blue status dot
        # Also ensure we didn't accidentally keep the old bold attribute.
        assert "\x1b[1m" not in out

    def test_ascii_box_frame_rendered(self, store):
        store.create("T")
        out = render_task_list(store, use_color=False)
        assert out.startswith("┌")
        assert "└" in out

    def test_custom_title(self, store):
        out = render_task_list(store, use_color=False, title="My Plan")
        assert "My Plan" in out


# ----- Detail pane -----


class TestDetail:
    def test_shows_header_and_body(self, store):
        store.create("Run tests", description="Run the full suite")
        out = render_task_detail(store.get("1"), use_color=False)
        assert "Task #1: Run tests" in out
        assert "Run the full suite" in out
        assert "Status: pending" in out

    def test_blocked_by_and_blocks(self, store):
        for s in ["A", "B"]:
            store.create(s)
        store.add_block(blocker_id="1", blocked_id="2")
        out_a = render_task_detail(store.get("1"), use_color=False)
        out_b = render_task_detail(store.get("2"), use_color=False)
        assert "Blocks: #2" in out_a
        assert "Blocked by: #1" in out_b

    def test_metadata_rendered_when_present(self, store):
        store.create("T", metadata={"priority": "high", "tag": "backend"})
        out = render_task_detail(store.get("1"), use_color=False)
        assert "Metadata" in out

    def test_metadata_omitted_when_empty(self, store):
        store.create("T")
        out = render_task_detail(store.get("1"), use_color=False)
        assert "Metadata" not in out


# ----- Stream (flat list) -----


class TestStream:
    def test_one_row_per_task(self, store):
        for s in ["A", "B", "C"]:
            store.create(s)
        out = render_task_stream(store.list(), use_color=False)
        lines = out.split("\n")
        assert len(lines) == 3
