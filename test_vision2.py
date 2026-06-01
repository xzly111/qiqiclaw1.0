#!/usr/bin/env python3
"""测试 OneAPI 多模态能力"""
import subprocess, json, base64

API_KEY = "sk-KxMDCkKgT6qKYkjj7JXTpvz1tZDoGIPTGmEajShq4Yi4LeQQ"

# 用内嵌 base64 图片头测试（小尺寸 PNG 1x1 pixel）
tiny_png_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

# 测试不同模型的多模态能力
models_to_test = ["claude-sonnet-4-6", "4.6-sonnet", "4.5-haiku", "claude-4.6-opus"]

for model in models_to_test:
    payload = json.dumps({
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": "what color is this pixel?"},
                {"type": "image_url", "image_url": {
                    "url": f"data:image/png;base64,{tiny_png_b64}"
                }}
            ]
        }],
        "max_tokens": 30
    })
    
    cmd = ["curl", "-s", "--connect-timeout", "10", "-m", "20",
           "-H", "Authorization: Bearer " + API_KEY,
           "-H", "Content-Type: application/json",
           "-d", payload,
           "https://web.oneapi.hk/v1/chat/completions"]
    
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    
    try:
        d = json.loads(r.stdout)
        if "choices" in d:
            content = d["choices"][0]["message"]["content"]
            print(f"✅ {model}: 多模态支持! 回复: {content[:50]}")
        elif "error" in d:
            err_msg = d["error"].get("message", "")
            code = d["error"].get("code", "")
            if "unsupported" in err_msg.lower() or "not support" in err_msg.lower():
                print(f"❌ {model}: 不支持多模态 - {err_msg[:80]}")
            elif "quota" in err_msg:
                print(f"❌ {model}: 配额不足 - {err_msg[:80]}")
            else:
                print(f"⚠️ {model}: {err_msg[:80]}")
    except:
        print(f"❌ {model}: 响应异常")
