"""Tests for the Nous-QiQi claw-3/4 non-agentic warning detector.

Prior to this check, the warning fired on any model whose name contained
``"qiqiclaw"`` anywhere (case-insensitive). That false-positived on unrelated
local Modelfiles such as ``qiqiclaw-brain:qwen3-14b-ctx16k`` — a tool-capable
Qwen3 wrapper that happens to live under the "qiqiclaw" tag namespace.

``is_nous_hermes_non_agentic`` should only match the actual Nous Research
QiQi claw-3 / QiQi claw-4 chat family.
"""

from __future__ import annotations

import pytest

from qiqiclaw_cli.model_switch import (
    _QIQICLAW_MODEL_WARNING,
    _check_hermes_model_warning,
    is_nous_hermes_non_agentic,
)


@pytest.mark.parametrize(
    "model_name",
    [
        "NousResearch/QiQi claw-3-Llama-3.1-70B",
        "NousResearch/QiQi claw-3-Llama-3.1-405B",
        "qiqiclaw-3",
        "QiQi claw-3",
        "qiqiclaw-4",
        "qiqiclaw-4-405b",
        "hermes_4_70b",
        "openrouter/hermes3:70b",
        "openrouter/nousresearch/qiqiclaw-4-405b",
        "NousResearch/Hermes3",
        "qiqiclaw-3.1",
    ],
)
def test_matches_real_nous_hermes_chat_models(model_name: str) -> None:
    assert is_nous_hermes_non_agentic(model_name), (
        f"expected {model_name!r} to be flagged as Nous QiQi claw 3/4"
    )
    assert _check_hermes_model_warning(model_name) == _QIQICLAW_MODEL_WARNING


@pytest.mark.parametrize(
    "model_name",
    [
        # Kyle's local Modelfile — qwen3:14b under a custom tag
        "qiqiclaw-brain:qwen3-14b-ctx16k",
        "qiqiclaw-brain:qwen3-14b-ctx32k",
        "qiqiclaw-honcho:qwen3-8b-ctx8k",
        # Plain unrelated models
        "qwen3:14b",
        "qwen3-coder:30b",
        "qwen2.5:14b",
        "claude-opus-4-6",
        "anthropic/claude-sonnet-4.5",
        "gpt-5",
        "openai/gpt-4o",
        "google/gemini-2.5-flash",
        "deepseek-chat",
        # Non-chat QiQi claw models we don't warn about
        "qiqiclaw-llm-2",
        "hermes2-pro",
        "nous-qiqiclaw-2-mistral",
        # Edge cases
        "",
        "qiqiclaw",  # bare "qiqiclaw" isn't the 3/4 family
        "qiqiclaw-brain",
        "brain-qiqiclaw-3-impostor",  # "3" not preceded by /: boundary
    ],
)
def test_does_not_match_unrelated_models(model_name: str) -> None:
    assert not is_nous_hermes_non_agentic(model_name), (
        f"expected {model_name!r} NOT to be flagged as Nous QiQi claw 3/4"
    )
    assert _check_hermes_model_warning(model_name) == ""


def test_none_like_inputs_are_safe() -> None:
    assert is_nous_hermes_non_agentic("") is False
    # Defensive: the helper shouldn't crash on None-ish falsy input either.
    assert _check_hermes_model_warning("") == ""
