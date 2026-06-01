#!/usr/bin/env python3
"""获取腾讯文档内容"""
import subprocess, json, sys

url = "https://docs.qq.com/dop-api/opendoc?u=&id=DUkpKSWNyR1Zsa0tU&normal=1&outformat=1&noEscape=1&commandsFormat=1&doc_chunk_version=3"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Referer": "https://docs.qq.com/doc/DUkpKSWNyR1Zsa0tU",
    "Accept": "*/*",
}

r = subprocess.run(["curl", "-sL", "--connect-timeout", "15", "-m", "30",
                     "-H", headers["User-Agent"],
                     "-H", headers["Referer"],
                     "-H", headers["Accept"],
                     url], capture_output=True, text=True, timeout=30)

raw = r.stdout
print(f"Response length: {len(raw)}")
print(f"First 200 chars: {raw[:200]}")

try:
    data = json.loads(raw)
    body = data.get("bodyData", {})
    print(f"\nTitle: {body.get('initialTitle', '')}")
    print(f"Description: {body.get('description', '')}")
    
    # 提取 HTML
    html = body.get("padHTML", "")
    if html:
        print(f"\n=== HTML CONTENT ({len(html)} chars) ===")
        print(html[:3000])
    else:
        print("No padHTML")
    
    # commands
    cmds = data.get("commandResults", [])
    print(f"\nCommands: {len(cmds)}")
    for cmd in cmds[:20]:
        if isinstance(cmd, dict):
            cname = cmd.get("c", "") or cmd.get("command", "")
            cdata = cmd.get("d", "") or cmd.get("data", "")
            if isinstance(cdata, str) and len(cdata) > 20:
                clean = cdata.replace("\\n", "\n").replace("\\t", "  ")
                print(f"\n[{cname}]: {clean[:500]}")
                
except json.JSONDecodeError as e:
    print(f"\nJSON error: {e}")
except Exception as e:
    print(f"\nError: {e}")
