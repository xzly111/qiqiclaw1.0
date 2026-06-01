"""Tests for qiqiclaw_subsystems.chain_tracking (CCB QueryChainTracking port)."""

import pytest

from qiqiclaw_subsystems.chain_tracking import (
    QueryChainTracking,
    fork_chain,
    root_chain,
)


class TestRootChain:
    def test_default_generates_uuid(self):
        c = root_chain()
        assert c.depth == 0
        assert len(c.chain_id) == 36  # UUID4 string length

    def test_default_generates_unique_ids(self):
        a = root_chain()
        b = root_chain()
        assert a.chain_id != b.chain_id

    def test_explicit_chain_id(self):
        c = root_chain(chain_id="turn-42")
        assert c.chain_id == "turn-42"
        assert c.depth == 0


class TestForkChain:
    def test_fork_keeps_chain_id(self):
        parent = root_chain(chain_id="turn-7")
        child = fork_chain(parent)
        assert child.chain_id == "turn-7"

    def test_fork_increments_depth(self):
        parent = root_chain()
        child = fork_chain(parent)
        grandchild = fork_chain(child)
        assert parent.depth == 0
        assert child.depth == 1
        assert grandchild.depth == 2

    def test_fork_returns_new_instance(self):
        parent = root_chain()
        child = fork_chain(parent)
        assert parent is not child

    def test_method_and_function_are_equivalent(self):
        parent = root_chain()
        via_method = parent.fork()
        via_fn = fork_chain(parent)
        assert via_method == via_fn


class TestValidation:
    def test_negative_depth_rejected(self):
        with pytest.raises(ValueError):
            QueryChainTracking(chain_id="x", depth=-1)

    def test_empty_chain_id_rejected(self):
        with pytest.raises(ValueError):
            QueryChainTracking(chain_id="", depth=0)


class TestImmutability:
    def test_frozen(self):
        c = root_chain()
        with pytest.raises(Exception):  # FrozenInstanceError
            c.depth = 5  # type: ignore[misc]

    def test_hashable(self):
        # Frozen dataclass → usable as dict key / set element
        c = root_chain(chain_id="x", )
        s = {c, c.fork()}
        assert len(s) == 2
