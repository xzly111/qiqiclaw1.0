#!/usr/bin/env python3
"""测试 OneAPI - 关注 Anthropic 协议"""
import subprocess, json

API_KEY = "sk-KxMDCkKgT6qKYkjj7JXTpvz1tZDoGIPTGmEajShq4Yi4LeQQ"

# 文档说用 ANTHROPIC_BASE_URL=https://oneapi.hk (不带 /v1)
# 所以完整路径是 https://oneapi.hk/v1/messages

tests = [
    ("oneapi.hk (Anthropic)", "https://oneapi.hk/v1/messages", {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 20,
        "messages": [{"role": "user", "content": "Hello"}]
    }, {
        "anthropic-version": "2023-06-01",
        "x-api-key": API_KEY,
        "Content-Type": "application/json"
    }),
    
    ("oneapi.hk (OpenAI)", "https://oneapi.hk/v1/chat/completions", {
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": "Hello"}],
        "max_tokens": 20
    }, {
        "Authorization": "Bearer " + API_KEY,
        "Content-Type": "application/json"
    }),
]

for name, url, payload, headers in tests:
    cmd = ["curl", "-s", "--connect-timeout", "15", "-m", "30",
           "--location",  # follow redirects
           "-d", json.dumps(payload)]
    
    for k, v in headers.items():
        cmd.extend(["-H", f"{k}: {v}"])
    
    cmd.append(url)
    
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=35)
    out = r.stdout
    
    try:
        data = json.loads(out)
        if "content" in str(data).lower() or "text" in str(data).lower():
            print(f"\n✅ {name}: WORKING!")
            print(json.dumps(data, indent=2, ensure_ascii=False)[:500])
        else:
            print(f"\n❌ {name}: {json.dumps(data, ensure_ascii=False)[:200]}")
    except:
        print(f"\n❌ {name} (not JSON): {out[:200]}")
