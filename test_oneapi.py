#!/usr/bin/env python3
"""测试 OneAPI 连通性"""
import subprocess, json

API_KEY = "sk-KxMDCkKgT6qKYkjj7JXTpvz1tZDoGIPTGmEajShq4Yi4LeQQ"
BASE_URL = "https://web.oneapi.hk/v1"

# 测试 chat completion
headers = [
    "Authorization: Bearer " + API_KEY,
    "Content-Type: application/json",
]

payload = json.dumps({
    "model": "gpt-4o-mini",
    "messages": [{"role": "user", "content": "say hello"}],
    "max_tokens": 20
})

cmd = ["curl", "-s", "--connect-timeout", "15", "-m", "30",
       "-H", headers[0],
       "-H", headers[1],
       "-d", payload,
       BASE_URL + "/chat/completions"]

r = subprocess.run(cmd, capture_output=True, text=True, timeout=35)
print("=== CHAT COMPLETION ===")
print(r.stdout[:1500])

# 也试试常见的模型名
for model in ["gpt-4o", "gpt-4o-mini", "claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022", "deepseek-chat"]:
    payload2 = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 5
    })
    cmd2 = ["curl", "-s", "--connect-timeout", "10", "-m", "20",
           "-H", headers[0],
           "-H", headers[1],
           "-d", payload2,
           BASE_URL + "/chat/completions"]
    r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=25)
    out = r2.stdout[:200]
    if "error" in out.lower() or "invalid" in out.lower():
        try:
            err = json.loads(out)
            print(f"\n{model}: ERROR - {err.get('error',{}).get('message','unknown')[:80]}")
        except:
            print(f"\n{model}: {out[:100]}")
    elif '"choices"' in out or '"id"' in out:
        print(f"\n{model}: ✅ WORKING!")
        print(out[:200])
    else:
        print(f"\n{model}: {out[:100]}")
