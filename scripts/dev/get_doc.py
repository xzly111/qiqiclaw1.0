#!/home/szd20020329/qiqiclaw/venv/bin/python3
"""获取腾讯文档内容"""
import subprocess, json, sys

cmd = [
    "curl", "-sL", "--connect-timeout", "15", "-m", "30",
    "-H", "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "-H", "Referer: https://docs.qq.com/",
    "https://docs.qq.com/dop-api/opendoc?id=DUkpKSWNyR1Zsa0tU&outformat=1&commandsFormat=1&normal=1&noEscape=1"
]

result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
data = json.loads(result.stdout)

print("标题:", data.get("bodyData", {}).get("initialTitle", ""))
print("描述:", data.get("bodyData", {}).get("description", ""))
print()

# 提取 padHTML
html = data.get("bodyData", {}).get("padHTML", "")
if html:
    print("=== 文档内容 ===")
    print(html[:5000])
else:
    print("padHTML 为空，尝试 commandResults...")
    cmds = data.get("commandResults", [])
    for c in cmds[:10]:
        print(json.dumps(c, ensure_ascii=False)[:500])
