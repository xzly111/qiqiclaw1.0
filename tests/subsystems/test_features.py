"""Tests for qiqiclaw_subsystems.features (CCB feature() port)."""

import pytest

from qiqiclaw_subsystems.features import (
    ENV_PREFIX,
    KNOWN_FLAGS,
    FeatureFlags,
    feature,
    get_global_flags,
    set_global_flags,
)


@pytest.fixture
def isolated_global_flags():
    """Swap the global flags for a clean instance during the test."""
    original = get_global_flags()
    clean = FeatureFlags(env={}, strict_known=False)
    set_global_flags(clean)
    try:
        yield clean
    finally:
        set_global_flags(original)


class TestEnvLookup:
    def test_env_truthy_values(self):
        for val in ["1", "true", "TRUE", "yes", "YES", "on", "ON"]:
            flags = FeatureFlags(env={f"{ENV_PREFIX}BUDDY": val})
            assert flags.is_enabled("BUDDY"), f"{val!r} should be truthy"

    def test_env_falsy_values(self):
        for val in ["0", "false", "no", "off", "", "anything-else"]:
            flags = FeatureFlags(env={f"{ENV_PREFIX}BUDDY": val})
            assert not flags.is_enabled("BUDDY"), f"{val!r} should be falsy"

    def test_missing_env_defaults_off(self):
        flags = FeatureFlags(env={})
        assert not flags.is_enabled("BUDDY")


class TestOverrides:
    def test_enable_wins_over_env(self):
        flags = FeatureFlags(env={f"{ENV_PREFIX}BUDDY": "0"})
        flags.enable("BUDDY")
        assert flags.is_enabled("BUDDY")

    def test_disable_wins_over_env(self):
        flags = FeatureFlags(env={f"{ENV_PREFIX}BUDDY": "1"})
        flags.disable("BUDDY")
        assert not flags.is_enabled("BUDDY")

    def test_set_bool(self):
        flags = FeatureFlags()
        flags.set("BUDDY", True)
        assert flags.is_enabled("BUDDY")
        flags.set("BUDDY", False)
        assert not flags.is_enabled("BUDDY")

    def test_clear_override_restores_env(self):
        flags = FeatureFlags(env={f"{ENV_PREFIX}BUDDY": "1"})
        flags.disable("BUDDY")
        assert not flags.is_enabled("BUDDY")
        flags.clear_override("BUDDY")
        assert flags.is_enabled("BUDDY")


class TestKnownFlagCatalog:
    def test_ccb_build_flags_present(self):
        # From CCB's CLAUDE.md "Build 默认 features" list
        for name in [
            "BUDDY", "TRANSCRIPT_CLASSIFIER", "BRIDGE_MODE", "VOICE_MODE",
            "SHOT_STATS", "TOKEN_BUDGET",
            "AGENT_TRIGGERS", "ULTRATHINK",
            "EXTRACT_MEMORIES", "VERIFICATION_AGENT",
            "DAEMON",
        ]:
            assert name in KNOWN_FLAGS

    def test_strict_rejects_unknown_name(self):
        flags = FeatureFlags(strict_known=True)
        with pytest.raises(KeyError):
            flags.enable("DEFINITELY_NOT_A_FLAG")

    def test_lenient_allows_unknown(self):
        flags = FeatureFlags(strict_known=False)
        flags.enable("NOT_REALLY_A_FLAG")
        assert flags.is_enabled("NOT_REALLY_A_FLAG")


class TestEnumeration:
    def test_enabled_flags_combines_env_and_overrides(self):
        flags = FeatureFlags(
            env={f"{ENV_PREFIX}BUDDY": "1", f"{ENV_PREFIX}VOICE_MODE": "0"},
            overrides={"AGENT_TRIGGERS": True},
        )
        enabled = flags.enabled_flags()
        assert "BUDDY" in enabled
        assert "VOICE_MODE" not in enabled
        assert "AGENT_TRIGGERS" in enabled

    def test_enable_all_like_dev_mode(self):
        flags = FeatureFlags()
        flags.enable_all(["BUDDY", "VOICE_MODE", "TOKEN_BUDGET"])
        assert flags.is_enabled("BUDDY")
        assert flags.is_enabled("VOICE_MODE")
        assert flags.is_enabled("TOKEN_BUDGET")


class TestGlobalSingleton:
    def test_feature_uses_global_by_default(self, isolated_global_flags):
        assert not feature("BUDDY")
        isolated_global_flags.enable("BUDDY")
        assert feature("BUDDY")

    def test_feature_accepts_explicit_flags(self):
        flags = FeatureFlags(strict_known=False)
        flags.enable("BUDDY")
        assert feature("BUDDY", flags=flags)
        # Global stays untouched
        clean = FeatureFlags(env={}, strict_known=False)
        assert not feature("BUDDY", flags=clean)

    def test_set_global_flags_swap(self, isolated_global_flags):
        new = FeatureFlags(env={}, strict_known=False)
        new.enable("DAEMON")
        set_global_flags(new)
        assert feature("DAEMON")


class TestThreadSafety:
    def test_concurrent_enable_disable_no_crash(self):
        import threading
        flags = FeatureFlags(strict_known=False)
        def worker():
            for _ in range(100):
                flags.enable("BUDDY")
                flags.disable("BUDDY")
        ts = [threading.Thread(target=worker) for _ in range(4)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        # Final state is defined (bool), no exceptions raised
        assert isinstance(flags.is_enabled("BUDDY"), bool)
