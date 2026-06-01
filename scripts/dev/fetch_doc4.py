#!/usr/bin/env python3
"""尝试多种方式获取文档实际内容"""
import subprocess, json, re, sys

doc_id = "DQm9VSmVBR1dwbFB6"

# 方法1: dop-api 直接请求
urls = [
    f"https://docs.qq.com/dop-api/opendoc?id={doc_id}&outformat=html",
    f"https://docs.qq.com/dop-api/opendoc?id={doc_id}&normal=1&outformat=1",
    f"https://docs.qq.com/dop-api/opendoc?u=&id={doc_id}&normal=1&outformat=1&noEscape=1&commandsFormat=1",
]

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": f"https://docs.qq.com/doc/{doc_id}",
    "Accept": "application/json, text/plain, */*",
}

for url in urls:
    try:
        r = subprocess.run(["curl", "-sL", "--connect-timeout", "10", "-m", "20",
            "-H", headers["User-Agent"],
            "-H", headers["Referer"],
            "-H", headers["Accept"],
            url], capture_output=True, text=True, timeout=20)
        
        if r.stdout and len(r.stdout) > 10:
            # 尝试解析 JSON
            try:
                data = json.loads(r.stdout)
                cmds = data.get("commandResults", [])
                print(f"\n=== {url[:60]} ===")
                print(f"Commands: {len(cmds)}")
                for cmd in cmds[:30]:
                    cname = cmd.get("c", "") or cmd.get("command", "")
                    cdata = cmd.get("d", "") or cmd.get("data", "")
                    if isinstance(cdata, str) and len(cdata.strip()) > 5:
                        clean = cdata.replace("\\n", "\n").replace("\\t", "  ")
                        print(f"\n[{cname}]: {clean[:500]}")
                if not cmds:
                    print(json.dumps(data, indent=2, ensure_ascii=False)[:2000])
            except:
                print(f"\n=== {url[:60]} (not JSON, {len(r.stdout)}b) ===")
                print(r.stdout[:500])
    except Exception as e:
        print(f"Error: {e}")
