#!/usr/bin/env python3
"""测试 OneAPI 多模态支持"""
import subprocess, json

API_KEY = "sk-KxMDCkKgT6qKYkjj7JXTpvz1tZDoGIPTGmEajShq4Yi4LeQQ"

# 测试1: 多模态输入（图片）
payload = json.dumps({
    "model": "claude-sonnet-4-6",
    "messages": [{
        "role": "user",
        "content": [
            {"type": "text", "text": "描述这张图片的内容"},
            {"type": "image_url", "image_url": {
                "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/47/PNG_transparency_demonstration_1.png/300px-PNG_transparency_demonstration_1.png"
            }}
        ]
    }],
    "max_tokens": 100
})

cmd = ["curl", "-s", "--connect-timeout", "15", "-m", "30",
       "-H", "Authorization: Bearer " + API_KEY,
       "-H", "Content-Type: application/json",
       "-d", payload,
       "https://oneapi.hk/v1/chat/completions"]

r = subprocess.run(cmd, capture_output=True, text=True, timeout=35)
print("=== 多模态测试（图片输入）===")
try:
    d = json.loads(r.stdout)
    print(json.dumps(d, indent=2, ensure_ascii=False)[:600])
    if "choices" in d:
        print("\n✅ 多模态支持！")
    elif "error" in d:
        print(f"\n❌ 错误: {d['error']['message'][:100]}")
except:
    print(r.stdout[:300])
    print("\n❌ 非 JSON 响应")

# 测试2: 列出可用模型
cmd2 = ["curl", "-s", "--connect-timeout", "10", "-m", "20",
        "-H", "Authorization: Bearer " + API_KEY,
        "https://oneapi.hk/v1/models"]

r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=25)
print("\n=== 可用模型列表 ===")
try:
    d2 = json.loads(r2.stdout)
    print(json.dumps(d2, indent=2, ensure_ascii=False)[:1000])
except:
    print(r2.stdout[:300])
