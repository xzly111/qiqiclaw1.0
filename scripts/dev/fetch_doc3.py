#!/usr/bin/env python3
"""获取腾讯文档内容 - 通过 pub 模式"""
import subprocess, base64, json, re, sys

doc_id = "DQm9VSmVBR1dwbFB6"
url = f"https://docs.qq.com/doc/{doc_id}?pub=1&dver=2.1.0"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

r = subprocess.run(["curl", "-sL", "--connect-timeout", "15", "-m", "25",
                     "-H", headers["User-Agent"],
                     "-H", headers["Accept"],
                     "-H", headers["Accept-Language"],
                     url], capture_output=True, text=True, timeout=30)

html = r.stdout

# 尝试多种方式提取内容

# 1. 找 base64 编码的 clientVars
m = re.search(r"atob\('([^']+)'\)", html)
if m:
    b64 = m.group(1)
    try:
        decoded = base64.b64decode(b64)
        data = json.loads(decoded)
        print("=== clientVars ===")
        print(json.dumps(data, indent=2, ensure_ascii=False)[:3000])
    except Exception as e:
        print(f"Base64 error: {e}")

# 2. 找所有可见文本
print("\n=== PAGE TEXT ===")
clean = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
clean = re.sub(r'<style[^>]*>.*?</style>', '', clean, flags=re.DOTALL)
clean = re.sub(r'<[^>]+>', '\n', clean)
clean = re.sub(r'\n\s*\n', '\n', clean).strip()
lines = [l.strip() for l in clean.split('\n') if l.strip() and len(l.strip()) > 5]
for line in lines[:100]:
    print(line)
