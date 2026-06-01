"""Unit tests for tools.outcome_strategies."""

from __future__ import annotations

import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform == "win32",
    reason="outcome_strategies builds on resilient_runner (POSIX)",
)


@pytest.fixture
def fresh(tmp_path, monkeypatch):
    monkeypatch.setenv("QIQICLAW_HOME", str(tmp_path))
    import importlib
    import tools.resilient_runner as rr
    import tools.task_monitor as tm
    import tools.outcome_strategies as os_mod
    importlib.reload(rr)
    importlib.reload(tm)
    importlib.reload(os_mod)
    # Tight monitor thresholds so tests don't wait half an hour
    monkeypatch.setattr(tm, "HEARTBEAT_INTERVAL_SEC", 0.1)
    # Reset capability cache since we might monkeypatch it below
    os_mod._cap_cache.clear()
    return os_mod


# ---------------------------------------------------------------------------
# Strategy picker
# ---------------------------------------------------------------------------


class TestPick:
    def test_custom_strategies_preserved(self, fresh):
        goal = {
            "kind": "custom",
            "summary": "demo",
            "strategies": [
                {"name": "a", "cmd": "true", "verify": "true"},
                {"name": "b", "cmd": "false"},
            ],
        }
        strats = fresh.pick_strategies(goal)
        assert [s.name for s in strats] == ["a", "b"]

    def test_unknown_kind_returns_empty(self, fresh):
        assert fresh.pick_strategies({"kind": "nope"}) == []


# ---------------------------------------------------------------------------
# ensure_outcome happy path
# ---------------------------------------------------------------------------


class TestEnsureOutcome:
    def test_first_strategy_succeeds(self, fresh):
        goal = {
            "kind": "custom", "summary": "simple",
            "strategies": [{"name": "echo", "cmd": "echo ok", "verify": "true"}],
        }
        r = fresh.ensure_outcome(goal)
        assert r.ok
        assert r.method == "echo"
        assert len(r.attempts) == 1

    def test_falls_back_to_second_strategy(self, fresh):
        goal = {
            "kind": "custom", "summary": "fallback",
            "strategies": [
                {"name": "first-fail", "cmd": "false"},
                {"name": "second-ok",  "cmd": "true", "verify": "true"},
            ],
        }
        r = fresh.ensure_outcome(goal)
        assert r.ok
        assert r.method == "second-ok"
        assert len(r.attempts) == 2
        assert r.attempts[0].exit_code != 0
        assert r.attempts[1].exit_code == 0

    def test_all_strategies_fail(self, fresh):
        goal = {
            "kind": "custom", "summary": "all-bad",
            "strategies": [
                {"name": "f1", "cmd": "false"},
                {"name": "f2", "cmd": "false"},
            ],
        }
        r = fresh.ensure_outcome(goal)
        assert not r.ok
        assert r.fatal_error
        assert len(r.attempts) == 2

    def test_verify_gate(self, fresh):
        """cmd exits 0 but verify fails → strategy is NOT considered success."""
        goal = {
            "kind": "custom", "summary": "verify-fail",
            "strategies": [
                {"name": "exit-ok-verify-bad", "cmd": "true", "verify": "false"},
                {"name": "actually-ok", "cmd": "true", "verify": "true"},
            ],
        }
        r = fresh.ensure_outcome(goal)
        assert r.ok
        assert r.method == "actually-ok"


# ---------------------------------------------------------------------------
# Capability gate
# ---------------------------------------------------------------------------


class TestCapabilities:
    def test_skipped_when_missing(self, fresh, monkeypatch):
        fresh._cap_cache.clear()
        monkeypatch.setitem(fresh._cap_cache, "fake_cap", False)
        goal = {
            "kind": "custom", "summary": "gated",
            "strategies": [
                {"name": "needs-fake", "cmd": "true", "requires": "fake_cap"},
                {"name": "fallback",   "cmd": "true", "verify": "true"},
            ],
        }
        r = fresh.ensure_outcome(goal)
        assert r.ok
        assert r.method == "fallback"
        assert r.attempts[0].reason.startswith("skipped:missing_capability")

    def test_probe_capabilities_runs(self, fresh):
        probe = fresh.probe_capabilities()
        assert isinstance(probe, dict)
        # Expect a few well-known booleans; exact values depend on host.
        assert set(probe).issuperset({"curl", "wget", "root"})


# ---------------------------------------------------------------------------
# Progress callback
# ---------------------------------------------------------------------------


class TestProgress:
    def test_progress_fires_per_strategy(self, fresh):
        seen = []
        goal = {
            "kind": "custom", "summary": "progress",
            "strategies": [
                {"name": "one", "cmd": "echo x", "verify": "true"},
            ],
        }
        fresh.ensure_outcome(goal, on_progress=seen.append)
        assert any("尝试方法 1/1" in s for s in seen), seen
