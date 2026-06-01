"""Unit tests for tools.resilient_runner.

All tests run against real subprocesses inside ``tmp_path`` — the runner
doesn't ship with a mock layer and the value of these tests is end-to-end
behaviour on a Linux host.  Skipped automatically on non-POSIX platforms.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

# The runner assumes POSIX (setsid, killpg, bash wrapper)
pytestmark = pytest.mark.skipif(
    sys.platform == "win32",
    reason="resilient_runner requires POSIX (setsid/killpg)",
)


@pytest.fixture
def runner_home(tmp_path, monkeypatch):
    """Redirect QIQICLAW_HOME so the runner doesn't pollute ~/.qiqiclaw during tests."""
    monkeypatch.setenv("QIQICLAW_HOME", str(tmp_path))
    # Re-import to make the runner pick up the env we just set
    import importlib, tools.resilient_runner as rr
    importlib.reload(rr)
    return rr


def _wait_for(cond, timeout=5.0, step=0.05):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if cond():
            return True
        time.sleep(step)
    return False


# ---------------------------------------------------------------------------
# start + poll basics
# ---------------------------------------------------------------------------


class TestStart:
    def test_quick_command_runs_and_exits(self, runner_home):
        run_id = runner_home.start("echo hello world")
        assert run_id
        assert _wait_for(lambda: not runner_home.poll(run_id).alive, timeout=10)
        state = runner_home.poll(run_id)
        assert state.exit_code == 0
        assert "hello world" in state.recent_tail

    def test_failing_command_captures_exit_code(self, runner_home):
        run_id = runner_home.start("false")
        assert _wait_for(lambda: not runner_home.poll(run_id).alive, timeout=10)
        assert runner_home.poll(run_id).exit_code != 0

    def test_empty_command_raises(self, runner_home):
        with pytest.raises(ValueError):
            runner_home.start("")
        with pytest.raises(ValueError):
            runner_home.start("   ")

    def test_non_string_rejected(self, runner_home):
        with pytest.raises(ValueError):
            runner_home.start(None)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Long-lived command — tail + poll under load
# ---------------------------------------------------------------------------


class TestLongLived:
    def test_process_stays_alive_until_killed(self, runner_home):
        run_id = runner_home.start(
            "for i in 1 2 3 4 5 6 7 8 9 10; do echo line $i; sleep 0.2; done"
        )
        state = runner_home.poll(run_id)
        assert state.alive, state
        # Wait for it to finish naturally
        assert _wait_for(
            lambda: not runner_home.poll(run_id).alive, timeout=15
        )
        state = runner_home.poll(run_id)
        assert state.exit_code == 0
        assert "line 10" in state.recent_tail

    def test_tail_returns_last_lines(self, runner_home):
        run_id = runner_home.start(
            'for i in $(seq 1 20); do echo "row-$i"; done'
        )
        assert _wait_for(lambda: not runner_home.poll(run_id).alive, timeout=10)
        last5 = runner_home.tail(run_id, lines=5)
        assert "row-20" in last5
        assert "row-16" in last5

    def test_read_incremental_streams(self, runner_home):
        run_id = runner_home.start(
            'for i in 1 2 3; do echo "chunk $i"; sleep 0.1; done'
        )
        cursor = 0
        collected = []
        deadline = time.time() + 5
        while time.time() < deadline:
            chunk, cursor = runner_home.read_incremental(run_id, cursor)
            if chunk:
                collected.append(chunk)
            if not runner_home.poll(run_id).alive:
                break
            time.sleep(0.05)
        # Drain any final bytes
        tail_chunk, _ = runner_home.read_incremental(run_id, cursor)
        if tail_chunk:
            collected.append(tail_chunk)
        joined = "".join(collected)
        assert "chunk 1" in joined and "chunk 3" in joined


# ---------------------------------------------------------------------------
# Kill escalation — SIGINT → SIGTERM → SIGKILL
# ---------------------------------------------------------------------------


class TestKill:
    def test_kill_stops_long_sleep(self, runner_home):
        run_id = runner_home.start("sleep 60")
        assert _wait_for(lambda: runner_home.poll(run_id).alive, timeout=3)
        assert runner_home.kill(run_id, grace_sec=1.0)
        # Process should now be dead
        assert _wait_for(
            lambda: not runner_home.poll(run_id).alive, timeout=5
        )

    def test_kill_returns_false_on_finished(self, runner_home):
        run_id = runner_home.start("true")
        assert _wait_for(
            lambda: not runner_home.poll(run_id).alive, timeout=5
        )
        assert not runner_home.kill(run_id)


# ---------------------------------------------------------------------------
# Persistence — artefacts on disk survive polls, list_runs enumerates
# ---------------------------------------------------------------------------


class TestPersistence:
    def test_run_dir_contains_expected_files(self, runner_home, tmp_path):
        run_id = runner_home.start("echo persistent")
        assert _wait_for(
            lambda: not runner_home.poll(run_id).alive, timeout=5
        )
        run_dir = tmp_path / "long_runs" / run_id
        assert run_dir.is_dir()
        for name in ("output.log", "pid", "meta.json", "exit_code", ".done"):
            assert (run_dir / name).exists(), name

    def test_list_runs_includes_recent(self, runner_home):
        run_id = runner_home.start("echo a")
        assert _wait_for(
            lambda: not runner_home.poll(run_id).alive, timeout=5
        )
        runs = runner_home.list_runs()
        assert any(r["run_id"] == run_id for r in runs)

    def test_cleanup_removes_finished(self, runner_home, tmp_path):
        run_id = runner_home.start("true")
        assert _wait_for(
            lambda: not runner_home.poll(run_id).alive, timeout=5
        )
        assert runner_home.cleanup(run_id) is True
        assert not (tmp_path / "long_runs" / run_id).exists()

    def test_cleanup_refuses_live(self, runner_home):
        run_id = runner_home.start("sleep 30")
        assert _wait_for(lambda: runner_home.poll(run_id).alive, timeout=3)
        assert runner_home.cleanup(run_id) is False
        # Tidy up
        runner_home.kill(run_id)


# ---------------------------------------------------------------------------
# Poll on unknown id
# ---------------------------------------------------------------------------


class TestEdge:
    def test_unknown_run_id_raises(self, runner_home):
        with pytest.raises(KeyError):
            runner_home.poll("definitely-nonexistent")

    def test_tail_on_unknown_returns_empty(self, runner_home):
        assert runner_home.tail("nope") == ""

    def test_poll_silent_time_advances(self, runner_home):
        run_id = runner_home.start("sleep 0.2; echo done")
        # Just after launch, silent_for is tiny
        s1 = runner_home.poll(run_id)
        # After output arrives + process exits
        assert _wait_for(
            lambda: not runner_home.poll(run_id).alive, timeout=5
        )
        s2 = runner_home.poll(run_id)
        assert s2.elapsed_sec >= s1.elapsed_sec


# ---------------------------------------------------------------------------
# Recovery — enumerate state after a simulated restart
# ---------------------------------------------------------------------------


class TestRecovery:
    def test_completed_runs_classified(self, runner_home):
        for cmd in ("true", "echo alpha", "false"):
            rid = runner_home.start(cmd)
            assert _wait_for(
                lambda: not runner_home.poll(rid).alive, timeout=5
            )
        report = runner_home.recover_on_startup()
        assert len(report.completed) == 3
        assert report.alive == []
        assert report.orphaned == []

    def test_alive_runs_classified(self, runner_home):
        rid = runner_home.start("sleep 30")
        # Give the wrapper time to write the pid file
        _wait_for(lambda: runner_home.poll(rid).alive, timeout=3)
        report = runner_home.recover_on_startup()
        assert any(r["run_id"] == rid for r in report.alive)
        runner_home.kill(rid)

    def test_orphan_synthesizes_exit_code(self, runner_home, tmp_path):
        """Simulate: pid file exists, process is gone, no .done marker."""
        # Create a fake run directory by hand
        import json, time
        rid = "9999999999_deadbeef"
        run_dir = tmp_path / "long_runs" / rid
        run_dir.mkdir(parents=True)
        (run_dir / "output.log").write_text("crashed\n")
        (run_dir / "pid").write_text("999999999")  # pid that certainly doesn't exist
        (run_dir / "meta.json").write_text(json.dumps({
            "run_id": rid,
            "command": "something that crashed",
            "started_at": time.time() - 60,
        }))
        # Deliberately no exit_code and no .done marker

        report = runner_home.recover_on_startup()
        assert any(r["run_id"] == rid for r in report.orphaned), report
        orphan = next(r for r in report.orphaned if r["run_id"] == rid)
        assert "reason" in orphan

        # Now the on-disk state has been patched so subsequent polls
        # return a synthetic completion.
        state = runner_home.poll(rid)
        assert not state.alive
        assert state.exit_code == -2

    def test_mixed_buckets(self, runner_home):
        # 1 alive + 2 completed + 1 orphan
        alive_rid = runner_home.start("sleep 30")
        _wait_for(lambda: runner_home.poll(alive_rid).alive, timeout=3)

        done_rids = []
        for _ in range(2):
            rid = runner_home.start("true")
            assert _wait_for(
                lambda: not runner_home.poll(rid).alive, timeout=5
            )
            done_rids.append(rid)

        # fabricate an orphan
        import json, time
        rid = "9999999999_beefcafe"
        home = Path(os.environ["QIQICLAW_HOME"])
        run_dir = home / "long_runs" / rid
        run_dir.mkdir(parents=True)
        (run_dir / "output.log").write_text("oops\n")
        (run_dir / "pid").write_text("999999998")
        (run_dir / "meta.json").write_text(json.dumps({
            "run_id": rid, "command": "fake", "started_at": time.time() - 10,
        }))

        report = runner_home.recover_on_startup()
        assert any(r["run_id"] == alive_rid for r in report.alive)
        assert len(report.completed) >= 2
        assert any(r["run_id"] == rid for r in report.orphaned)

        runner_home.kill(alive_rid)
