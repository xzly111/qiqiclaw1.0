"""Tests for the CCB directory backend + claim_task — added alongside
the existing in-memory test suite (test_tasks.py)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import pytest

from qiqiclaw_subsystems.tasks import (
    ClaimResult,
    Task,
    TaskStatus,
    TaskStore,
    TaskStoreError,
)


@pytest.fixture
def dir_store(tmp_path):
    return TaskStore.open_dir(tmp_path)


# ---------------------------------------------------------------------------
# Directory layout basics
# ---------------------------------------------------------------------------


class TestDirectoryLayout:
    def test_one_file_per_task(self, dir_store, tmp_path):
        a = dir_store.create("A")
        b = dir_store.create("B")
        files = sorted(p.name for p in tmp_path.glob("*.json"))
        assert files == ["1.json", "2.json"]
        assert a == "1" and b == "2"

    def test_valid_json_on_disk(self, dir_store, tmp_path):
        dir_store.create("A", description="d", metadata={"tag": "x"})
        data = json.loads((tmp_path / "1.json").read_text(encoding="utf-8"))
        assert data["id"] == "1"
        assert data["status"] == "pending"
        assert data["metadata"] == {"tag": "x"}

    def test_second_instance_sees_state(self, dir_store, tmp_path):
        dir_store.create("A")
        other = TaskStore.open_dir(tmp_path)
        assert len(other.list()) == 1
        assert other.get("1").subject == "A"


# ---------------------------------------------------------------------------
# High-water mark
# ---------------------------------------------------------------------------


class TestHighWaterMark:
    def test_deleted_id_not_reused(self, dir_store):
        dir_store.create("A")
        dir_store.create("B")
        dir_store.create("C")
        dir_store.delete("3")
        new = dir_store.create("D")
        assert new == "4"

    def test_highwatermark_persists(self, tmp_path):
        s = TaskStore.open_dir(tmp_path)
        for _ in range(5):
            s.create("t")
        s.delete("5")
        s.delete("4")
        # New instance
        s2 = TaskStore.open_dir(tmp_path)
        assert s2.create("next") == "6"

    def test_clear_bumps_highwatermark(self, tmp_path):
        s = TaskStore.open_dir(tmp_path)
        for _ in range(3):
            s.create("t")
        s.clear()
        s2 = TaskStore.open_dir(tmp_path)
        # After clear, watermark should prevent starting over at 1.
        new = s2.create("post-clear")
        assert int(new) > 3


# ---------------------------------------------------------------------------
# claim_task
# ---------------------------------------------------------------------------


class TestClaimTask:
    def test_basic_success(self, dir_store):
        a = dir_store.create("A")
        r = dir_store.claim_task(a, "alice")
        assert isinstance(r, ClaimResult)
        assert r.success is True
        assert r.task.owner == "alice"

    def test_task_not_found(self, dir_store):
        r = dir_store.claim_task("999", "alice")
        assert not r.success and r.reason == "task_not_found"

    def test_already_claimed(self, dir_store):
        a = dir_store.create("A")
        dir_store.claim_task(a, "alice")
        r = dir_store.claim_task(a, "bob")
        assert not r.success and r.reason == "already_claimed"

    def test_already_resolved(self, dir_store):
        a = dir_store.create("A")
        dir_store.update(a, status=TaskStatus.COMPLETED)
        r = dir_store.claim_task(a, "alice")
        assert not r.success and r.reason == "already_resolved"

    def test_blocked(self, dir_store):
        a = dir_store.create("A")
        b = dir_store.create("B")
        dir_store.add_block(blocker_id=a, blocked_id=b)
        r = dir_store.claim_task(b, "alice")
        assert not r.success and r.reason == "blocked"
        assert a in r.blocked_by_tasks

    def test_blocked_clears_after_complete(self, dir_store):
        a = dir_store.create("A")
        b = dir_store.create("B")
        dir_store.add_block(blocker_id=a, blocked_id=b)
        dir_store.update(a, status=TaskStatus.COMPLETED)
        r = dir_store.claim_task(b, "bob")
        assert r.success

    def test_agent_busy_check(self, dir_store):
        a = dir_store.create("A")
        b = dir_store.create("B")
        dir_store.claim_task(a, "alice")  # alice busy with A
        r = dir_store.claim_task(b, "alice", check_agent_busy=True)
        assert not r.success and r.reason == "agent_busy"
        assert a in r.busy_with_tasks

    def test_idempotent_same_owner(self, dir_store):
        a = dir_store.create("A")
        r1 = dir_store.claim_task(a, "alice")
        r2 = dir_store.claim_task(a, "alice")
        # Second claim by the same agent is allowed (same owner).
        assert r1.success and r2.success


# ---------------------------------------------------------------------------
# Concurrent processes
# ---------------------------------------------------------------------------


class TestCrossProcessSafety:
    def test_parallel_create_no_collisions(self, tmp_path):
        """Launch 3 sibling workers creating 5 tasks each — all 15 ids unique."""
        worker_src = textwrap.dedent(f"""
            import sys, os
            sys.path.insert(0, {repr(os.path.abspath('.'))})
            from qiqiclaw_subsystems.tasks import TaskStore
            s = TaskStore.open_dir({str(tmp_path)!r})
            ids = [s.create(f"T-{{i}}-{{os.getpid()}}") for i in range(5)]
            print(",".join(ids))
        """)
        procs = [
            subprocess.Popen(
                [sys.executable, "-c", worker_src],
                stdout=subprocess.PIPE, text=True,
                cwd=os.getcwd(),
            )
            for _ in range(3)
        ]
        outs = [p.communicate(timeout=15)[0].strip() for p in procs]
        ids = [i for o in outs for i in o.split(",") if i]
        assert len(ids) == 15
        assert sorted(int(i) for i in ids) == list(range(1, 16))

    def test_parallel_claim_only_one_winner(self, tmp_path):
        """Two workers both try to claim task #1 — exactly one succeeds."""
        # Set up the task first
        s = TaskStore.open_dir(tmp_path)
        s.create("shared")

        worker_src = textwrap.dedent(f"""
            import sys, os, json
            sys.path.insert(0, {repr(os.path.abspath('.'))})
            from qiqiclaw_subsystems.tasks import TaskStore
            s = TaskStore.open_dir({str(tmp_path)!r})
            r = s.claim_task("1", os.environ.get("AGENT_ID", "anon"))
            print(json.dumps({{"success": r.success, "reason": r.reason}}))
        """)
        p1 = subprocess.Popen(
            [sys.executable, "-c", worker_src], stdout=subprocess.PIPE,
            text=True, env={**os.environ, "AGENT_ID": "alice"},
            cwd=os.getcwd(),
        )
        p2 = subprocess.Popen(
            [sys.executable, "-c", worker_src], stdout=subprocess.PIPE,
            text=True, env={**os.environ, "AGENT_ID": "bob"},
            cwd=os.getcwd(),
        )
        r1 = json.loads(p1.communicate(timeout=15)[0].strip())
        r2 = json.loads(p2.communicate(timeout=15)[0].strip())
        successes = [r for r in (r1, r2) if r["success"]]
        assert len(successes) == 1, (r1, r2)


# ---------------------------------------------------------------------------
# Backwards compatibility with the old single-file store
# ---------------------------------------------------------------------------


class TestSingleFileBackwardsCompat:
    def test_still_loads_and_saves(self, tmp_path):
        path = tmp_path / "legacy.json"
        s = TaskStore(storage_path=path)
        s.create("legacy-task")
        assert path.exists()
        s2 = TaskStore(storage_path=path)
        assert s2.get("1").subject == "legacy-task"

    def test_cannot_mix_backends(self, tmp_path):
        with pytest.raises(TaskStoreError):
            TaskStore(storage_path=tmp_path / "x.json", storage_dir=tmp_path)
