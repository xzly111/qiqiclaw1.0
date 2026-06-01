"""Tests for qiqiclaw_subsystems.task_tools (LLM-callable handlers)."""

import pytest

from qiqiclaw_subsystems.task_tools import (
    TASK_CREATE_SCHEMA,
    TASK_GET_SCHEMA,
    TASK_LIST_SCHEMA,
    TASK_TOOLS,
    TASK_UPDATE_SCHEMA,
    task_create_tool,
    task_get_tool,
    task_list_tool,
    task_update_tool,
)
from qiqiclaw_subsystems.tasks import TaskStore


@pytest.fixture
def store():
    return TaskStore()


# ----- Schemas -----


class TestSchemas:
    def test_task_create_schema_shape(self):
        assert TASK_CREATE_SCHEMA["name"] == "TaskCreate"
        props = TASK_CREATE_SCHEMA["parameters"]["properties"]
        assert "subject" in props
        assert "description" in props
        assert "activeForm" in props
        assert "metadata" in props
        assert TASK_CREATE_SCHEMA["parameters"]["required"] == [
            "subject",
            "description",
        ]

    def test_task_update_schema_includes_deleted_status(self):
        enum = TASK_UPDATE_SCHEMA["parameters"]["properties"]["status"]["enum"]
        assert "deleted" in enum
        assert "pending" in enum
        assert "in_progress" in enum
        assert "completed" in enum

    def test_task_list_schema_has_no_required(self):
        assert TASK_LIST_SCHEMA["name"] == "TaskList"
        assert TASK_LIST_SCHEMA["parameters"]["properties"] == {}

    def test_task_get_requires_task_id(self):
        assert TASK_GET_SCHEMA["parameters"]["required"] == ["taskId"]

    def test_task_tools_bundle_has_four_entries(self):
        assert set(TASK_TOOLS.keys()) == {
            "TaskCreate", "TaskUpdate", "TaskList", "TaskGet"
        }


# ----- TaskCreate -----


class TestTaskCreate:
    def test_creates_and_returns_id(self, store):
        result = task_create_tool(
            {"subject": "Run tests", "description": "Run the unit tests"},
            store=store,
        )
        assert result["task"]["id"] == "1"
        assert result["task"]["subject"] == "Run tests"
        assert "Task #1 created successfully" in result["message"]

    def test_ccb_success_message_format(self, store):
        # Format must match CCB exactly for transcript/telemetry parity.
        # The message may now be followed by an inline task-panel, so we
        # assert the core line appears as the first line instead of the
        # whole-message equality check the original assertion required.
        result = task_create_tool(
            {"subject": "X", "description": "d"}, store=store
        )
        first_line = result["message"].splitlines()[0]
        assert first_line == "Task #1 created successfully: X"

    def test_missing_subject_errors(self, store):
        result = task_create_tool({"description": "no subject"}, store=store)
        assert "error" in result
        assert "subject" in result["error"].lower()

    def test_active_form_stored(self, store):
        task_create_tool(
            {
                "subject": "Test thing",
                "description": "d",
                "activeForm": "Testing thing",
            },
            store=store,
        )
        assert store.get("1").active_form == "Testing thing"


# ----- TaskUpdate -----


class TestTaskUpdate:
    def test_unknown_task_returns_not_found(self, store):
        result = task_update_tool({"taskId": "999"}, store=store)
        assert result["success"] is False
        assert "not found" in result["message"].lower()

    def test_status_change_captured(self, store):
        task_create_tool({"subject": "T", "description": "d"}, store=store)
        result = task_update_tool(
            {"taskId": "1", "status": "in_progress"}, store=store
        )
        assert result["success"] is True
        assert result["statusChange"] == {"from": "pending", "to": "in_progress"}
        assert "status" in result["updatedFields"]

    def test_delete_via_status(self, store):
        task_create_tool({"subject": "T", "description": "d"}, store=store)
        result = task_update_tool(
            {"taskId": "1", "status": "deleted"}, store=store
        )
        assert result["success"] is True
        assert result["statusChange"]["to"] == "deleted"
        assert store.get("1") is None

    def test_invalid_status_errors(self, store):
        task_create_tool({"subject": "T", "description": "d"}, store=store)
        result = task_update_tool(
            {"taskId": "1", "status": "nonsense"}, store=store
        )
        assert result["success"] is False
        assert "invalid status" in result["message"].lower()

    def test_add_blocks(self, store):
        task_create_tool({"subject": "A", "description": ""}, store=store)
        task_create_tool({"subject": "B", "description": ""}, store=store)
        result = task_update_tool(
            {"taskId": "1", "addBlocks": ["2"]}, store=store
        )
        assert result["success"] is True
        assert "blocks" in result["updatedFields"]
        assert store.get("1").blocks == ["2"]
        assert store.get("2").blocked_by == ["1"]

    def test_add_blocked_by(self, store):
        task_create_tool({"subject": "A", "description": ""}, store=store)
        task_create_tool({"subject": "B", "description": ""}, store=store)
        result = task_update_tool(
            {"taskId": "2", "addBlockedBy": ["1"]}, store=store
        )
        assert result["success"] is True
        assert "blockedBy" in result["updatedFields"]
        assert store.get("2").blocked_by == ["1"]

    def test_cycle_in_add_blocks_surfaces_as_error(self, store):
        for subj in ["A", "B"]:
            task_create_tool({"subject": subj, "description": ""}, store=store)
        task_update_tool({"taskId": "1", "addBlocks": ["2"]}, store=store)
        result = task_update_tool(
            {"taskId": "2", "addBlocks": ["1"]}, store=store
        )
        assert result["success"] is False
        assert "cycle" in result["message"].lower()

    def test_metadata_merge(self, store):
        task_create_tool(
            {"subject": "T", "description": "d",
             "metadata": {"k1": "v1", "k2": "v2"}},
            store=store,
        )
        task_update_tool(
            {"taskId": "1", "metadata": {"k1": None, "k3": "v3"}},
            store=store,
        )
        assert store.get("1").metadata == {"k2": "v2", "k3": "v3"}


# ----- TaskList -----


class TestTaskList:
    def test_empty_message(self, store):
        result = task_list_tool({}, store=store)
        assert result["tasks"] == []
        assert result["message"] == "No tasks found"

    def test_list_message_ccb_format(self, store):
        task_create_tool({"subject": "A", "description": ""}, store=store)
        task_create_tool({"subject": "B", "description": ""}, store=store)
        result = task_list_tool({}, store=store)
        # Format: `#ID [status] subject`
        assert "#1 [pending] A" in result["message"]
        assert "#2 [pending] B" in result["message"]

    def test_blocked_by_excludes_resolved(self, store):
        for s in ["A", "B"]:
            task_create_tool({"subject": s, "description": ""}, store=store)
        task_update_tool({"taskId": "2", "addBlockedBy": ["1"]}, store=store)
        # Complete A; B's blockedBy in list output should be empty
        task_update_tool({"taskId": "1", "status": "completed"}, store=store)
        result = task_list_tool({}, store=store)
        row_b = next(t for t in result["tasks"] if t["id"] == "2")
        assert row_b["blockedBy"] == []

    def test_internal_tasks_hidden(self, store):
        store.create("internal", metadata={"_internal": True})
        store.create("visible")
        result = task_list_tool({}, store=store)
        subjects = [t["subject"] for t in result["tasks"]]
        assert subjects == ["visible"]

    def test_owner_surfaces_in_rendering(self, store):
        task_create_tool({"subject": "T", "description": ""}, store=store)
        task_update_tool({"taskId": "1", "owner": "alice"}, store=store)
        result = task_list_tool({}, store=store)
        assert "(alice)" in result["message"]


# ----- TaskGet -----


class TestTaskGet:
    def test_unknown_returns_null_task(self, store):
        result = task_get_tool({"taskId": "999"}, store=store)
        assert result["task"] is None
        assert result["message"] == "Task not found"

    def test_full_detail_on_hit(self, store):
        task_create_tool(
            {
                "subject": "Test",
                "description": "Run the tests",
                "activeForm": "Testing",
            },
            store=store,
        )
        task_update_tool({"taskId": "1", "owner": "alice"}, store=store)
        result = task_get_tool({"taskId": "1"}, store=store)
        assert result["task"]["subject"] == "Test"
        assert result["task"]["description"] == "Run the tests"
        assert result["task"]["owner"] == "alice"
        assert result["task"]["activeForm"] == "Testing"

    def test_message_contains_blockers(self, store):
        for s in ["A", "B"]:
            task_create_tool({"subject": s, "description": ""}, store=store)
        task_update_tool({"taskId": "2", "addBlockedBy": ["1"]}, store=store)
        result = task_get_tool({"taskId": "2"}, store=store)
        assert "Blocked by: #1" in result["message"]

    def test_missing_task_id_errors(self, store):
        result = task_get_tool({}, store=store)
        assert "taskId" in result["error"]
