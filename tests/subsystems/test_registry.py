"""Tests for qiqiclaw_subsystems.registry (subsystem registry + health probes)."""

import time
import pytest

from qiqiclaw_subsystems.registry import (
    HealthState,
    Subsystem,
    SubsystemRegistry,
    SubsystemStatus,
    get_default_registry,
    reset_default_registry,
)


@pytest.fixture
def reg():
    return SubsystemRegistry()


class TestRegistration:
    def test_register_and_get(self, reg):
        s = Subsystem(name="foo", category="tooling")
        reg.register(s)
        assert reg.get("foo") == s

    def test_register_duplicate_same_metadata_ok(self, reg):
        s = Subsystem(name="foo", category="tooling")
        reg.register(s)
        reg.register(s)  # idempotent

    def test_register_conflict_raises(self, reg):
        reg.register(Subsystem(name="foo", category="tooling"))
        with pytest.raises(ValueError):
            reg.register(Subsystem(name="foo", category="agent"))

    def test_deregister(self, reg):
        reg.register(Subsystem(name="foo", category="tooling"))
        reg.deregister("foo")
        assert reg.get("foo") is None

    def test_all_names_sorted(self, reg):
        reg.register(Subsystem(name="zeta", category="x"))
        reg.register(Subsystem(name="alpha", category="x"))
        assert reg.all_names() == ["alpha", "zeta"]

    def test_categories_grouping(self, reg):
        reg.register(Subsystem(name="a", category="agent"))
        reg.register(Subsystem(name="b", category="agent"))
        reg.register(Subsystem(name="c", category="tooling"))
        cats = reg.categories()
        assert cats["agent"] == ["a", "b"]
        assert cats["tooling"] == ["c"]


class TestProbe:
    def test_no_check_fn_is_ok(self, reg):
        reg.register(Subsystem(name="foo", category="x"))
        status = reg.probe("foo")
        assert status.state is HealthState.OK
        assert status.ok

    def test_check_fn_true_is_ok(self, reg):
        reg.register(Subsystem(
            name="foo", category="x", check_fn=lambda: True
        ))
        assert reg.probe("foo").ok

    def test_check_fn_false_is_unavailable(self, reg):
        reg.register(Subsystem(
            name="foo", category="x", check_fn=lambda: False
        ))
        status = reg.probe("foo")
        assert status.state is HealthState.UNAVAILABLE
        assert "falsy" in status.message.lower()

    def test_check_fn_exception_is_unavailable(self, reg):
        def boom():
            raise RuntimeError("broken")
        reg.register(Subsystem(name="foo", category="x", check_fn=boom))
        status = reg.probe("foo")
        assert status.state is HealthState.UNAVAILABLE
        assert "RuntimeError" in status.message
        assert "broken" in status.message

    def test_unknown_raises(self, reg):
        with pytest.raises(KeyError):
            reg.probe("nonexistent")


class TestCaching:
    def test_probe_caches_result(self, reg):
        calls = [0]
        def check():
            calls[0] += 1
            return True
        reg.register(Subsystem(name="foo", category="x", check_fn=check))
        reg.probe("foo")
        reg.probe("foo")
        reg.probe("foo")
        assert calls[0] == 1

    def test_use_cache_false_reprobes(self, reg):
        calls = [0]
        def check():
            calls[0] += 1
            return True
        reg.register(Subsystem(name="foo", category="x", check_fn=check))
        reg.probe("foo")
        reg.probe("foo", use_cache=False)
        assert calls[0] == 2

    def test_invalidate_cache_forces_reprobe(self, reg):
        calls = [0]
        def check():
            calls[0] += 1
            return True
        reg.register(Subsystem(name="foo", category="x", check_fn=check))
        reg.probe("foo")
        reg.invalidate_cache("foo")
        reg.probe("foo")
        assert calls[0] == 2

    def test_register_invalidates_cache(self, reg):
        reg.register(Subsystem(name="foo", category="x", check_fn=lambda: True))
        reg.probe("foo")
        # Overwrite with new check
        reg.deregister("foo")
        reg.register(Subsystem(name="foo", category="x", check_fn=lambda: False))
        assert reg.probe("foo").state is HealthState.UNAVAILABLE


class TestProbeAll:
    def test_probe_all_returns_each(self, reg):
        reg.register(Subsystem(name="a", category="x", check_fn=lambda: True))
        reg.register(Subsystem(name="b", category="x", check_fn=lambda: False))
        all_ = reg.probe_all()
        assert set(all_.keys()) == {"a", "b"}
        assert all_["a"].ok
        assert not all_["b"].ok


class TestDefaultRegistry:
    def test_preloaded_subsystems_present(self):
        reset_default_registry()
        reg = get_default_registry()
        names = reg.all_names()
        # 9 systems documented in the port
        for expected in [
            "cli", "agent", "tools", "tool_environments",
            "gateway", "cron", "plugins", "tui_gateway", "acp_adapter",
        ]:
            assert expected in names

    def test_default_returns_same_instance(self):
        reset_default_registry()
        a = get_default_registry()
        b = get_default_registry()
        assert a is b

    def test_reset_rebuilds(self):
        a = get_default_registry()
        reset_default_registry()
        b = get_default_registry()
        assert a is not b
