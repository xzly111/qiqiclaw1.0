#!/usr/bin/env python3
"""测试 OneAPI - 找可用模型"""
import subprocess, json

API_KEY = "sk-KxMDCkKgT6qKYkjj7JXTpvz1tZDoGIPTGmEajShq4Yi4LeQQ"

# 各种可能可用的模型
models = [
    "gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-4", "gpt-3.5-turbo",
    "claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022", "claude-3-opus-20240229",
    "claude-3-haiku-20240307", "claude-sonnet-4-6",
    "deepseek-chat", "deepseek-v4-flash", "deepseek-coder",
    "o1-mini", "o1-preview", "o3-mini",
]

base = "https://oneapi.hk/v1/chat/completions"
headers = [
    "Authorization: Bearer " + API_KEY,
    "Content-Type: application/json",
]

print("=== 测试可用模型 ===")
for model in models:
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 5
    })
    
    cmd = ["curl", "-s", "--connect-timeout", "10", "-m", "20",
           "--location"] + [h for hh in [[ "-H", h] for h in headers] for h in hh] + \
           ["-d", payload, base]
    
    # 展平 headers
    flat_cmd = ["curl", "-s", "--connect-timeout", "10", "-m", "20", "--location"]
    for h in headers:
        flat_cmd.extend(["-H", h])
    flat_cmd.extend(["-d", payload, base])
    
    r = subprocess.run(flat_cmd, capture_output=True, text=True, timeout=25)
    out = r.stdout
    
    # 判断结果
    if '"choices"' in out:
        try:
            data = json.loads(out)
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            print(f"✅ {model}: OK - {content[:30]}")
        except:
            print(f"✅ {model}: OK (parse error)")
    elif "model_not_found" in out:
        print(f"❌ {model}: 模型不可用")
    elif "insufficient_quota" in out:
        print(f"❌ {model}: 配额不足")
    elif "rate_limit" in out:
        print(f"❌ {model}: 频率限制")
    elif out.strip():
        print(f"❌ {model}: {out[:80]}")
    else:
        print(f"❌ {model}: 无响应")
