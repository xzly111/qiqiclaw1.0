"""Unit tests for tools.task_monitor — diagnosis + escalation loop."""

from __future__ import annotations

import os
import sys
import time
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform == "win32",
    reason="task_monitor builds on resilient_runner which needs POSIX",
)


@pytest.fixture
def monitor_home(tmp_path, monkeypatch):
    monkeypatch.setenv("QIQICLAW_HOME", str(tmp_path))
    import importlib
    import tools.resilient_runner as rr
    import tools.task_monitor as tm
    importlib.reload(rr)
    importlib.reload(tm)
    return tm, rr


# ---------------------------------------------------------------------------
# Diagnosis
# ---------------------------------------------------------------------------


class TestDiagnose:
    def test_dead_pid(self, monitor_home):
        tm, _ = monitor_home
        diag = tm.diagnose_process(0)
        assert diag.kind == "dead"

    def test_healthy_running_shell(self, monitor_home):
        tm, rr = monitor_home
        rid = rr.start("sleep 10")
        # Let the wrapper settle
        time.sleep(0.5)
        state = rr.poll(rid)
        diag = tm.diagnose_process(state.pid, silent_for_sec=0.1)
        # Either healthy or silent_alive depending on kernel scheduler
        assert diag.kind in ("healthy", "silent_alive"), diag
        rr.kill(rid)


# ---------------------------------------------------------------------------
# Monitor loop — short task ends cleanly
# ---------------------------------------------------------------------------


class TestMonitorClean:
    def test_completes_successfully(self, monitor_home):
        tm, rr = monitor_home
        rid = rr.start("echo clean-exit; sleep 0.3")
        outcome = tm.monitor(rid)
        assert outcome.reason == "completed"
        assert outcome.exit_code == 0

    def test_reports_failure(self, monitor_home):
        tm, rr = monitor_home
        rid = rr.start("false")
        outcome = tm.monitor(rid)
        assert outcome.reason == "completed"
        assert outcome.exit_code != 0


# ---------------------------------------------------------------------------
# Monitor loop — callbacks fire
# ---------------------------------------------------------------------------


class TestCallbacks:
    def test_heartbeat_on_output(self, monitor_home, monkeypatch):
        tm, rr = monitor_home
        # Tight heartbeat so the 1.5-sec test command actually sees it
        monkeypatch.setattr(tm, "HEARTBEAT_INTERVAL_SEC", 0.1)
        captured = []

        def cb(run_id, tail, elapsed, silent):
            captured.append(tail)

        rid = rr.start(
            'for i in 1 2 3 4; do echo "line-$i"; sleep 0.3; done'
        )
        tm.monitor(rid, on_heartbeat=cb)
        joined = "\n".join(captured)
        assert "line-4" in joined or "line-3" in joined


# ---------------------------------------------------------------------------
# Monitor loop — elapsed/silent limits
# ---------------------------------------------------------------------------


class TestLimits:
    def test_silent_kill_after_short_threshold(self, monitor_home, monkeypatch):
        tm, rr = monitor_home
        # Aggressive thresholds for the test
        monkeypatch.setattr(tm, "HEARTBEAT_INTERVAL_SEC", 0.2)
        monkeypatch.setattr(tm, "SILENT_NOTIFY_SEC", 0.3)
        monkeypatch.setattr(tm, "SILENT_DIAGNOSE_SEC", 0.4)
        monkeypatch.setattr(tm, "SILENT_ASK_USER_SEC", 9999)  # skip the ask path
        monkeypatch.setattr(tm, "SILENT_FORCE_KILL_SEC", 1.0)
        monkeypatch.setattr(tm, "SILENT_WARN_URGENT_SEC", 9999)

        rid = rr.start("sleep 30")
        outcome = tm.monitor(rid)
        assert outcome.reason == "killed_silent"
        assert outcome.exit_code == -3


# ---------------------------------------------------------------------------
# Monitor loop — user asked mid-flight
# ---------------------------------------------------------------------------


class TestAskUser:
    def test_user_requests_kill(self, monitor_home, monkeypatch):
        tm, rr = monitor_home
        monkeypatch.setattr(tm, "HEARTBEAT_INTERVAL_SEC", 0.2)
        monkeypatch.setattr(tm, "SILENT_NOTIFY_SEC", 0.1)
        monkeypatch.setattr(tm, "SILENT_DIAGNOSE_SEC", 0.3)
        monkeypatch.setattr(tm, "SILENT_ASK_USER_SEC", 0.5)
        monkeypatch.setattr(tm, "SILENT_FORCE_KILL_SEC", 999)

        rid = rr.start("sleep 10")
        answered = {"count": 0}
        def ask(q, opts):
            answered["count"] += 1
            return "终止任务"
        outcome = tm.monitor(rid, on_ask_user=ask)
        assert answered["count"] == 1
        assert outcome.reason == "killed_by_user"

    def test_user_keeps_waiting(self, monitor_home, monkeypatch):
        tm, rr = monitor_home
        monkeypatch.setattr(tm, "HEARTBEAT_INTERVAL_SEC", 0.2)
        monkeypatch.setattr(tm, "SILENT_ASK_USER_SEC", 0.5)
        monkeypatch.setattr(tm, "SILENT_FORCE_KILL_SEC", 2.5)

        rid = rr.start("sleep 5")
        def ask(q, opts):
            return "继续等待"
        outcome = tm.monitor(rid, on_ask_user=ask)
        # Should hit silent-kill since the sleep never emits output
        assert outcome.reason in ("killed_silent", "completed")
