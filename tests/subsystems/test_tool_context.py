"""Tests for qiqiclaw_subsystems.tool_context (CCB ToolUseContext port)."""

import pytest

from qiqiclaw_subsystems.chain_tracking import root_chain
from qiqiclaw_subsystems.tool_context import (
    AbortController,
    FileReadingLimits,
    GlobLimits,
    ToolUseContext,
)


class TestAbortController:
    def test_initial_not_aborted(self):
        ac = AbortController()
        assert not ac.aborted

    def test_abort_flips_flag(self):
        ac = AbortController()
        ac.abort()
        assert ac.aborted

    def test_wait_returns_true_after_abort(self):
        import threading
        ac = AbortController()
        t = threading.Timer(0.05, ac.abort)
        t.start()
        assert ac.wait(timeout=1.0)
        t.join()

    def test_wait_returns_false_on_timeout(self):
        ac = AbortController()
        assert not ac.wait(timeout=0.05)


class TestLimits:
    def test_file_reading_limits_immutable(self):
        lim = FileReadingLimits(max_tokens=1000, max_size_bytes=10000)
        with pytest.raises(Exception):
            lim.max_tokens = 2000  # type: ignore[misc]

    def test_glob_limits_defaults(self):
        lim = GlobLimits()
        assert lim.max_results is None


class TestToolUseContextDefaults:
    def test_defaults_are_sensible(self):
        ctx = ToolUseContext()
        assert ctx.tool_use_id is None
        assert ctx.query_tracking is None
        assert ctx.messages == []
        assert isinstance(ctx.abort_controller, AbortController)
        assert not ctx.abort_controller.aborted
        assert ctx.file_reading_limits is None
        assert ctx.max_budget_usd is None
        assert ctx.nested_memory_attachment_triggers == set()
        assert ctx.discovered_skill_names == set()

    def test_sets_are_independent_between_instances(self):
        a = ToolUseContext()
        b = ToolUseContext()
        a.nested_memory_attachment_triggers.add("path/a")
        assert "path/a" not in b.nested_memory_attachment_triggers


class TestFork:
    def test_fork_increments_chain_depth(self):
        parent = ToolUseContext(query_tracking=root_chain(chain_id="turn-1"))
        child = parent.fork_for_subagent()
        assert child.query_tracking.chain_id == "turn-1"
        assert child.query_tracking.depth == 1
        assert parent.query_tracking.depth == 0  # unchanged

    def test_fork_without_chain_tracking(self):
        parent = ToolUseContext()
        child = parent.fork_for_subagent()
        assert child.query_tracking is None

    def test_fork_shares_abort_controller(self):
        parent = ToolUseContext()
        child = parent.fork_for_subagent()
        assert child.abort_controller is parent.abort_controller
        # Aborting parent cancels child too
        parent.abort_controller.abort()
        assert child.abort_controller.aborted

    def test_fork_copies_messages(self):
        parent = ToolUseContext(messages=[{"role": "user", "content": "hi"}])
        child = parent.fork_for_subagent()
        parent.messages.append({"role": "assistant", "content": "hello"})
        # Child got a snapshot, not a reference
        assert len(child.messages) == 1

    def test_fork_copies_dedup_sets(self):
        parent = ToolUseContext()
        parent.discovered_skill_names.add("foo")
        child = parent.fork_for_subagent()
        assert child.discovered_skill_names == {"foo"}
        # Mutating child shouldn't touch parent
        child.discovered_skill_names.add("bar")
        assert "bar" not in parent.discovered_skill_names

    def test_fork_sets_agent_id_and_type(self):
        parent = ToolUseContext()
        child = parent.fork_for_subagent(agent_id="agent-42", agent_type="explore")
        assert child.agent_id == "agent-42"
        assert child.agent_type == "explore"

    def test_fork_resets_turn_specific_fields(self):
        parent = ToolUseContext(
            tool_use_id="parent-call",
            langfuse_trace="some-span",
            langfuse_batch_span="parent-batch",
        )
        child = parent.fork_for_subagent()
        assert child.tool_use_id is None
        assert child.langfuse_trace is None
        assert child.langfuse_batch_span is None


class TestCallbackSlots:
    def test_callbacks_default_to_none(self):
        ctx = ToolUseContext()
        assert ctx.set_tool_jsx is None
        assert ctx.append_system_message is None
        assert ctx.send_os_notification is None
        assert ctx.request_prompt is None
        assert ctx.handle_elicitation is None

    def test_callbacks_assignable(self):
        ctx = ToolUseContext()
        called = []
        ctx.send_os_notification = lambda opts: called.append(opts)
        ctx.send_os_notification({"message": "hi"})
        assert called == [{"message": "hi"}]
