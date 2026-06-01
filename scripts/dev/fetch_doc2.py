#!/usr/bin/env python3
import subprocess, json, sys

doc_id = "DUktyRk1pRnJBVndn"
url = f"https://docs.qq.com/dop-api/opendoc?u=&id={doc_id}&normal=1&outformat=1&noEscape=1&commandsFormat=1&doc_chunk_version=3"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": f"https://docs.qq.com/doc/{doc_id}",
    "Accept": "*/*",
}

r = subprocess.run(["curl", "-sL", "--connect-timeout", "15", "-m", "30",
                     "-H", headers["User-Agent"],
                     "-H", headers["Referer"],
                     "-H", headers["Accept"],
                     url], capture_output=True, text=True, timeout=30)

raw = r.stdout
print(f"Response length: {len(raw)}")

# 转储 JSON 分析
try:
    data = json.loads(raw)
    
    # bodyData
    body = data.get("bodyData", {})
    print(f"Title: {body.get('initialTitle', '')}")
    print(f"Description: {body.get('description', '')}")
    
    # 输出所有 key
    print(f"\nBody keys: {list(body.keys())}")
    
    # 尝试 HTML
    html = body.get("padHTML", "")
    if html:
        print(f"\n=== padHTML ({len(html)} chars) ===")
        print(html[:4000])
    
    # commandResults
    cmds = data.get("commandResults", [])
    print(f"\nCommands: {len(cmds)}")
    for i, cmd in enumerate(cmds[:50]):
        cname = cmd.get("c", "") or cmd.get("command", "")
        cdata = cmd.get("d", "") or cmd.get("data", "")
        if isinstance(cdata, str) and len(cdata) > 10:
            clean = cdata.replace("\\n", "\n").replace("\\t", "  ")
            print(f"\n--- CMD {i}: [{cname}] ---")
            print(clean[:600])
        elif isinstance(cdata, list):
            print(f"\n--- CMD {i}: [{cname}] (list {len(cdata)}) ---")
            for item in cdata[:3]:
                print(f"  {json.dumps(item, ensure_ascii=False)[:200]}")
                
except json.JSONDecodeError as e:
    print(f"\nJSON error: {e}")
    print("RAW:", raw[:500])
except Exception as e:
    print(f"\nError: {e}")
    print("RAW:", raw[:500])
