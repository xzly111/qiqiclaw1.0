#!/usr/bin/env python3
"""
ToolCallRepair — 三阶段工具调用修复管线
移植自 Reasonix，适配 QiQi Claw DeepSeek 行为
Phase 1: Scavenge — 从 reasoning_content 提取遗漏的工具调用
Phase 2: Truncation Fix — 自动补全截断的 JSON
Phase 3: Storm Breaker — 检测并抑制循环调用
"""

import json
import re
import logging
import uuid
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════
# Phase 1: Scavenge — reasoning_content 抢救
# ══════════════════════════════════════════════════════════════

# DeepSeek 的特殊行为：有时工具调用仅出现在 reasoning_content 中，
# 而不在正式的 tool_calls 数组里。此阶段从中提取补回。

MAX_SCAVENGE = 4  # 最多抢救4个，防止无限提取


def _json_object_at(text: str, start: int) -> Optional[Tuple[str, int]]:
    """Return the JSON object substring starting at *start*, handling nesting."""
    if start < 0 or start >= len(text) or text[start] != "{":
        return None
    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1], i + 1
    return None


def scavenge_tool_calls(
    reasoning_content: Optional[str],
    content: Optional[str],
    declared_names: set,
    allowed_names: set,
) -> List[Dict[str, Any]]:
    """从 reasoning_content 和 content 中提取遗漏的工具调用。"""
    scavenged = []
    seen = declared_names.copy()
    text = (reasoning_content or "") + "\n" + (content or "")

    for m in re.finditer(r'\{\s*"name"\s*:\s*"([A-Za-z_]\w*)"\s*,\s*"arguments"\s*:', text):
        name = m.group(1)
        if name in seen:
            continue
        if name not in allowed_names:
            continue
        arg_start = text.find("{", m.end())
        obj = _json_object_at(text, arg_start)
        if obj is None:
            continue
        args_raw, _ = obj
        try:
            args = json.loads(args_raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(args, dict):
            continue
        scavenged.append({"name": name, "arguments": args, "scavenged": True})
        seen.add(name)
        if len(scavenged) >= MAX_SCAVENGE:
            break

    return scavenged


def _make_tool_call(name: str, args: Dict[str, Any]) -> Any:
    """Create the small ChatCompletionMessageToolCall shape QiQiClaw uses."""
    return SimpleNamespace(
        id=f"call_scavenged_{uuid.uuid4().hex[:12]}",
        type="function",
        function=SimpleNamespace(
            name=name,
            arguments=json.dumps(args, ensure_ascii=False),
        ),
        scavenged=True,
    )


# ══════════════════════════════════════════════════════════════
# Phase 2: Truncation Fix — JSON 截断修复
# ══════════════════════════════════════════════════════════════

class TruncationRepairError(Exception):
    """不可修复的截断。调用方应返回原始 JSON 让 dispatch 层报错。"""
    pass


def repair_truncated_json(raw: str) -> str:
    """补全截断的 JSON 字符串。

    只处理最常见模式：缺闭合 } ] " 。
    复杂截断（如字符串中间断开）无法安全修复，交给 dispatch 层。
    """
    s = raw.strip()
    if not s:
        raise TruncationRepairError("empty input")

    # 栈式补全
    stack: List[str] = []
    in_string = False
    escape = False
    for ch in s:
        if escape:
            escape = False
            continue
        if ch == '\\':
            escape = True
            continue
        if ch == '"' and not escape:
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch in '{[':
            stack.append('}' if ch == '{' else ']')
        elif ch in '}]':
            if stack and stack[-1] == ch:
                stack.pop()

    # 如果在字符串内就闭合字符串
    if in_string:
        s += '"'

    # 补全剩余括号
    s += ''.join(reversed(stack))
    return s


# ══════════════════════════════════════════════════════════════
# Phase 3: Storm Breaker — 循环调用抑制
# ══════════════════════════════════════════════════════════════
#
# 关键适配点：
# QiQi Claw 的 tool_call 是每轮整体处理的，而 Reasonix 是一个一个 call。
# 所以签名去重用窗口内「已执行调用」来检测，而非同一批次内。
# ══════════════════════════════════════════════════════════════

STORM_WINDOW = 6        # 滑动窗口大小
STORM_THRESHOLD = 3     # 签名出现 >= 阈值 → 抑制
MUTATING_TOOLS = frozenset({
    "write_file", "patch", "terminal", "delegate_task",
    "execute_code", "memory", "skill_manage",
})
STORM_EXEMPT_TOOLS = frozenset({
    "todo", "clarify",  # 控制流工具不应被抑制
})


class StormBreaker:
    """滑动窗口循环调用检测器。"""

    def __init__(self, window: int = STORM_WINDOW, threshold: int = STORM_THRESHOLD):
        self._calls: List[Tuple[str, str]] = []  # [(tool_name, args_str), ...]
        self._window = window
        self._threshold = threshold

    def inspect(self, name: str, args: Dict[str, Any]) -> Tuple[bool, str]:
        """返回 (should_suppress, reason)。"""
        if name in STORM_EXEMPT_TOOLS:
            self._record(name, args)
            return False, ""

        sig = f"{name}::{json.dumps(args, sort_keys=True, ensure_ascii=False)}"
        count = sum(1 for n, s in self._calls if s == sig)

        if count >= self._threshold:
            return True, (
                f"StormBreaker: '{name}' with same arguments called "
                f"{count}x in last {self._window} calls — suppressing to break loop"
            )

        self._record(name, args)
        return False, ""

    def _record(self, name: str, args: Dict[str, Any]):
        sig = f"{name}::{json.dumps(args, sort_keys=True, ensure_ascii=False)}"
        self._calls.append((name, sig))
        if len(self._calls) > self._window:
            self._calls.pop(0)

    def mutation_reset(self):
        """有 mutation 调用时清空窗口（允许 read-edit-verify 循环）。"""
        had_mutation = any(n in MUTATING_TOOLS for n, _ in self._calls)
        if had_mutation:
            self._calls.clear()

    def reset(self):
        """每 turn 开始时重置。"""
        self._calls.clear()


# ══════════════════════════════════════════════════════════════
# 主类 — 调度三阶段
# ══════════════════════════════════════════════════════════════

class ToolCallRepair:
    """三阶段修复管线入口。"""

    def __init__(
        self,
        allowed_tool_names: set,
        storm_window: int = STORM_WINDOW,
        storm_threshold: int = STORM_THRESHOLD,
    ):
        self._allowed = allowed_tool_names
        self._storm = StormBreaker(window=storm_window, threshold=storm_threshold)
        self.turn_reset()

    def turn_reset(self):
        """每 turn 重置临时状态。"""
        self._scavenged_count = 0
        self._truncations_fixed = 0
        self._storms_broken = 0

    def storm_reset(self):
        self._storm.reset()

    def process(
        self,
        declared_calls: List[Any],        # ChatCompletionMessageToolCall 对象
        reasoning_content: Optional[str],
        content: Optional[str],
    ) -> Tuple[List[Any], Dict[str, Any]]:
        """返回 (repaired_calls, report)。"""

        repaired: List[Any] = []
        report = {"scavenged": 0, "truncations_fixed": 0, "storms_broken": 0, "notes": []}

        # ── Phase 1: Scavenge ──
        declared_names = {tc.function.name for tc in declared_calls}
        scavenged_calls = scavenge_tool_calls(
            reasoning_content, content, declared_names, self._allowed
        )
        if scavenged_calls:
            report["scavenged"] = len(scavenged_calls)
            report["notes"].append(f"Scavenged {len(scavenged_calls)} calls from reasoning")

        # ── Phase 2: Truncation Fix + Phase 3: Storm Breaker ──
        all_calls = list(declared_calls) + [
            _make_tool_call(call["name"], call["arguments"])
            for call in scavenged_calls
        ]

        for tc in all_calls:
            name = tc.function.name
            raw_args = tc.function.arguments

            # Phase 3: Storm Breaker
            try:
                parsed_args = json.loads(raw_args) if raw_args else {}
            except json.JSONDecodeError:
                parsed_args = {}
            if not isinstance(parsed_args, dict):
                parsed_args = {}

            should_suppress, reason = self._storm.inspect(name, parsed_args)
            if should_suppress:
                report["storms_broken"] += 1
                report["notes"].append(reason)
                continue  # 跳过此调用

            # Phase 2: Truncation Fix
            if isinstance(raw_args, str):
                try:
                    json.loads(raw_args)
                except json.JSONDecodeError:
                    try:
                        fixed = repair_truncated_json(raw_args)
                        json.loads(fixed)  # 验证
                        tc.function.arguments = fixed
                        report["truncations_fixed"] += 1
                    except (TruncationRepairError, json.JSONDecodeError):
                        report["notes"].append(
                            f"Truncation unfixable for {name}: keeping original"
                        )

            repaired.append(tc)

        return repaired, report
