"""Tests for qiqiclaw_subsystems.tasks (storage layer)."""

import json
from pathlib import Path

import pytest

from qiqiclaw_subsystems.tasks import (
    Task,
    TaskStatus,
    TaskStore,
    TaskStoreError,
    VALID_UPDATE_STATUSES,
    get_default_store,
    reset_default_store,
    set_default_store,
)


@pytest.fixture
def store():
    return TaskStore()


# ----- Construction & basic CRUD -----


class TestCreate:
    def test_create_returns_sequential_ids(self, store):
        a = store.create("First")
        b = store.create("Second")
        c = store.create("Third")
        assert [a, b, c] == ["1", "2", "3"]

    def test_create_requires_subject(self, store):
        with pytest.raises(TaskStoreError):
            store.create("")
        with pytest.raises(TaskStoreError):
            store.create("   ")

    def test_create_stores_fields(self, store):
        tid = store.create(
            "Write docs",
            description="Document the API",
            active_form="Writing docs",
            metadata={"priority": "high"},
        )
        t = store.get(tid)
        assert t is not None
        assert t.subject == "Write docs"
        assert t.description == "Document the API"
        assert t.active_form == "Writing docs"
        assert t.metadata == {"priority": "high"}
        assert t.status is TaskStatus.PENDING

    def test_ccb_status_enum_values(self):
        # Matches CCB's status set
        assert TaskStatus.PENDING.value == "pending"
        assert TaskStatus.IN_PROGRESS.value == "in_progress"
        assert TaskStatus.COMPLETED.value == "completed"


class TestGetList:
    def test_get_unknown_returns_none(self, store):
        assert store.get("999") is None

    def test_list_ordered_by_id(self, store):
        store.create("zeta")
        store.create("alpha")
        tasks = store.list()
        assert [t.subject for t in tasks] == ["zeta", "alpha"]
        assert [t.id for t in tasks] == ["1", "2"]

    def test_list_returns_copies(self, store):
        store.create("foo")
        tasks = store.list()
        tasks[0].subject = "mutated"
        # Store is unaffected
        assert store.get("1").subject == "foo"


class TestUpdate:
    def test_update_only_changed_fields_reported(self, store):
        tid = store.create("foo", description="d")
        changed = store.update(tid, subject="foo")  # same value
        assert changed == []
        changed = store.update(tid, subject="bar")
        assert changed == ["subject"]

    def test_update_status(self, store):
        tid = store.create("foo")
        store.update(tid, status=TaskStatus.IN_PROGRESS)
        assert store.get(tid).status is TaskStatus.IN_PROGRESS
        store.update(tid, status=TaskStatus.COMPLETED)
        assert store.get(tid).status is TaskStatus.COMPLETED

    def test_update_unknown_raises(self, store):
        with pytest.raises(TaskStoreError):
            store.update("nope", subject="x")

    def test_metadata_merge_and_delete(self, store):
        tid = store.create("foo", metadata={"a": 1, "b": 2})
        store.update(tid, metadata_merge={"b": 20, "c": 3})
        assert store.get(tid).metadata == {"a": 1, "b": 20, "c": 3}
        store.update(tid, metadata_merge={"a": None})
        assert store.get(tid).metadata == {"b": 20, "c": 3}


class TestDelete:
    def test_delete_removes(self, store):
        tid = store.create("foo")
        assert store.delete(tid)
        assert store.get(tid) is None
        assert not store.delete(tid)  # idempotent — second call returns False

    def test_delete_cleans_dep_graph(self, store):
        a = store.create("A")
        b = store.create("B")
        store.add_block(blocker_id=a, blocked_id=b)
        store.delete(a)
        # B's blocked_by should no longer reference A
        assert store.get(b).blocked_by == []


# ----- Dependency graph -----


class TestBlocking:
    def test_symmetric_relationship(self, store):
        a = store.create("A")
        b = store.create("B")
        store.add_block(blocker_id=a, blocked_id=b)
        assert b in store.get(a).blocks
        assert a in store.get(b).blocked_by

    def test_self_block_rejected(self, store):
        a = store.create("A")
        with pytest.raises(TaskStoreError):
            store.add_block(blocker_id=a, blocked_id=a)

    def test_unknown_ids_rejected(self, store):
        a = store.create("A")
        with pytest.raises(TaskStoreError):
            store.add_block(blocker_id=a, blocked_id="999")
        with pytest.raises(TaskStoreError):
            store.add_block(blocker_id="999", blocked_id=a)

    def test_direct_cycle_rejected(self, store):
        a = store.create("A")
        b = store.create("B")
        store.add_block(blocker_id=a, blocked_id=b)
        with pytest.raises(TaskStoreError, match="Cycle"):
            store.add_block(blocker_id=b, blocked_id=a)

    def test_transitive_cycle_rejected(self, store):
        a, b, c = store.create("A"), store.create("B"), store.create("C")
        store.add_block(blocker_id=a, blocked_id=b)
        store.add_block(blocker_id=b, blocked_id=c)
        # Adding c → a would form a-b-c-a cycle
        with pytest.raises(TaskStoreError, match="Cycle"):
            store.add_block(blocker_id=c, blocked_id=a)

    def test_duplicate_block_is_idempotent(self, store):
        a = store.create("A")
        b = store.create("B")
        store.add_block(blocker_id=a, blocked_id=b)
        store.add_block(blocker_id=a, blocked_id=b)  # no-op, no exception
        assert store.get(a).blocks == [b]


# ----- Claimable workflow -----


class TestClaimable:
    def test_all_pending_unblocked_are_claimable(self, store):
        a, b = store.create("A"), store.create("B")
        claimable = [t.id for t in store.claimable()]
        assert set(claimable) == {a, b}

    def test_owned_task_not_claimable(self, store):
        a = store.create("A")
        store.update(a, owner="alice")
        assert store.claimable() == []

    def test_blocked_task_not_claimable_until_unblocked(self, store):
        a, b = store.create("A"), store.create("B")
        store.add_block(blocker_id=a, blocked_id=b)
        # B is blocked by A; only A is claimable.
        claimable_ids = {t.id for t in store.claimable()}
        assert claimable_ids == {a}
        # Complete A; now B is claimable.
        store.update(a, status=TaskStatus.COMPLETED)
        claimable_ids = {t.id for t in store.claimable()}
        assert claimable_ids == {b}

    def test_claimable_ordered_by_id(self, store):
        store.create("first")
        store.create("second")
        store.create("third")
        claimable = [t.id for t in store.claimable()]
        assert claimable == ["1", "2", "3"]


# ----- Persistence -----


class TestPersistence:
    def test_save_and_reload(self, tmp_path: Path):
        path = tmp_path / "tasks.json"
        s1 = TaskStore(storage_path=path)
        a = s1.create("A", description="first")
        b = s1.create("B")
        s1.update(a, status=TaskStatus.COMPLETED)
        s1.add_block(blocker_id=a, blocked_id=b)

        # File exists and parses
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert "tasks" in payload
        assert payload["next_id"] == 3

        # New instance loads same state
        s2 = TaskStore(storage_path=path)
        assert s2.get("1").status is TaskStatus.COMPLETED
        assert b in s2.get("1").blocks
        # IDs keep advancing
        c = s2.create("C")
        assert c == "3"

    def test_missing_file_is_empty(self, tmp_path):
        s = TaskStore(storage_path=tmp_path / "missing.json")
        assert s.list() == []


# ----- Default store singleton -----


class TestDefaultStore:
    def test_reset_returns_fresh(self):
        reset_default_store()
        a = get_default_store()
        a.create("x")
        reset_default_store()
        b = get_default_store()
        assert b.list() == []
        assert a is not b

    def test_set_default_store_swap(self):
        custom = TaskStore()
        custom.create("custom")
        set_default_store(custom)
        assert get_default_store() is custom
        reset_default_store()
