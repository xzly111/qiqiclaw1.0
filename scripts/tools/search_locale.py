#!/usr/bin/env python3
"""搜索可本地部署的 AI 外呼项目"""
import subprocess, json, time

queries = [
    ("FreeSWITCH AI agent", "FreeSWITCH+AI+voice+agent"),
    ("Asterisk AI calling", "Asterisk+AI+voice+call"),
    ("GSM AI calling open source", "GSM+AI+calling+open+source"),
    ("self hosted AI phone agent", "self-hosted+AI+phone+agent"),
    ("local AI telephony", "local+AI+telephony+open+source"),
    ("SIP AI chatbot", "SIP+AI+chatbot"),
    ("chan_dongle AI", "chan_dongle+AI"),
    ("faster-whisper call center", "faster-whisper+call+center"),
]

seen = set()

for label, query in queries:
    url = f"https://api.github.com/search/repositories?q={query}&sort=stars&order=desc&per_page=5"
    
    r = subprocess.run(["curl", "-sL", "--connect-timeout", "10", "-m", "15",
                        "-H", "Accept: application/vnd.github.v3+json", url],
                       capture_output=True, text=True, timeout=20)
    
    try:
        data = json.loads(r.stdout)
        items = data.get("items", [])
        for repo in items:
            name = repo["full_name"]
            if name not in seen and repo["stargazers_count"] > 0:
                seen.add(name)
                stars = repo["stargazers_count"]
                desc = (repo["description"] or "")[:100]
                lang = repo.get("language", "")
                print(f"⭐ {stars:>3} | {name:<40} [{lang}]")
                if desc:
                    print(f"   {desc}")
    except:
        pass
    time.sleep(0.3)

print(f"\n共找到 {len(seen)} 个项目")

# 额外搜中文的
print("\n\n=== 中文相关 ===")
for q in ["FreeSWITCH+LLM", "freeswitch+AI智能外呼"]:
    url = f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=5"
    r = subprocess.run(["curl", "-sL", "--connect-timeout", "10", "-m", "15",
                        "-H", "Accept: application/vnd.github.v3+json", url],
                       capture_output=True, text=True, timeout=20)
    try:
        data = json.loads(r.stdout)
        for repo in data.get("items", []):
            name = repo["full_name"]
            if name not in seen:
                seen.add(name)
                stars = repo["stargazers_count"]
                desc = (repo["description"] or "")[:100]
                if stars > 0:
                    print(f"⭐ {stars:>3} | {name}")
                    if desc: print(f"   {desc}")
    except:
        pass
