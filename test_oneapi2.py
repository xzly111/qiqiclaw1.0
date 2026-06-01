#!/usr/bin/env python3
"""测试 OneAPI 的不同端点"""
import subprocess, json

API_KEY = "sk-KxMDCkKgT6qKYkjj7JXTpvz1tZDoGIPTGmEajShq4Yi4LeQQ"
BASE = "https://web.oneapi.hk"

tests = [
    # Anthropic 格式
    ("/v1/messages", json.dumps({
        "model": "claude-sonnet-4-20250514",
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 10
    }), "Anthropic"),
    
    # 不带 /v1 的 OpenAI
    ("/chat/completions", json.dumps({
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 10
    }), "OpenAI no v1"),
    
    # API 路径
    ("/api/chat/completions", json.dumps({
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 10
    }), "API path"),
    
    # 不同模型的 Anthropic
    ("/v1/messages", json.dumps({
        "model": "claude-3-haiku-20240307",
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 10
    }), "Anthropic Haiku"),
]

for path, payload, name in tests:
    cmd = ["curl", "-s", "--connect-timeout", "10", "-m", "20",
           "-H", "Authorization: Bearer " + API_KEY,
           "-H", "Content-Type: application/json",
           "-H", "anthropic-version: 2023-06-01" if "Anthropic" in name else "Content-Type: application/json",
           "-d", payload,
           BASE + path]
    
    # 对 Anthropic 请求加额外头
    if "Anthropic" in name:
        cmd.insert(5, "-H")
        cmd.insert(6, "anthropic-version: 2023-06-01")
        cmd.insert(7, "-H")
        cmd.insert(8, "x-api-key: " + API_KEY)  # Anthropic 有时用 x-api-key
    
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    out = r.stdout[:300]
    print(f"\n=== {name} ({path}) ===")
    print(out)
