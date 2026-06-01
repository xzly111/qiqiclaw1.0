#!/usr/bin/env python3
"""测试 OneAPI 多模态 - 不同地址"""
import subprocess, json

API_KEY = "sk-KxMDCkKgT6qKYkjj7JXTpvz1tZDoGIPTGmEajShq4Yi4LeQQ"

tiny_png_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

# 测试不同地址
urls = [
    ("oneapi.hk (no web)", "https://oneapi.hk/v1/chat/completions"),
    ("web.oneapi.hk", "https://web.oneapi.hk/v1/chat/completions"),
]

for name, url in urls:
    # 1. 先测试纯文本（确认连通）
    payload_text = json.dumps({
        "model": "claude-sonnet-4-6",
        "messages": [{"role": "user", "content": "say hello"}],
        "max_tokens": 10
    })
    
    cmd = ["curl", "-s", "--connect-timeout", "10", "-m", "20", "--location",
           "-H", "Authorization: Bearer " + API_KEY,
           "-H", "Content-Type: application/json",
           "-d", payload_text, url]
    
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    try:
        d = json.loads(r.stdout)
        if "choices" in d:
            print(f"✅ {name}: 纯文本 OK")
        elif "error" in d:
            code = d["error"].get("code", "")
            msg = d["error"].get("message", "")
            if "model_not_found" in str(code) or "model_not_found" in str(msg).lower():
                print(f"❌ {name}: 模型 claude-sonnet-4-6 不可用")
            else:
                print(f"⚠️ {name}: {msg[:60]}")
        else:
            print(f"⚠️ {name}: {json.dumps(d,ensure_ascii=False)[:100]}")
    except:
        print(f"❌ {name}: 无响应 (plain text)")

    # 2. 测试图片输入
    payload_img = json.dumps({
        "model": "claude-sonnet-4-6",
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": "what color?"},
                {"type": "image_url", "image_url": {
                    "url": f"data:image/png;base64,{tiny_png_b64}"
                }}
            ]
        }],
        "max_tokens": 20
    })
    
    cmd2 = ["curl", "-s", "--connect-timeout", "10", "-m", "20", "--location",
            "-H", "Authorization: Bearer " + API_KEY,
            "-H", "Content-Type: application/json",
            "-d", payload_img, url]
    
    r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=25)
    try:
        d2 = json.loads(r2.stdout)
        if "choices" in d2:
            content = d2["choices"][0]["message"]["content"]
            print(f"  ✅ 图片输入: 支持! 回复: {content[:40]}")
        elif "error" in d2:
            msg = d2["error"].get("message", "")
            code = d2["error"].get("code", "")
            print(f"  ⚠️ 图片输入: [{code}] {msg[:80]}")
    except:
        print(f"  ❌ 图片输入: 无响应")
