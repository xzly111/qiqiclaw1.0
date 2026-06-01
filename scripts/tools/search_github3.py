#!/usr/bin/env python3
"""聚焦搜索最佳项目"""
import subprocess, json, time

# 最佳关键词
queries = [
    ("retell-ai", "retell-ai"),
    ("twilio AI voice assistant", "twilio+AI+voice+assistant"),
    ("AI calling agent VAPI", "VAPI+calling+agent"),
    ("Python AI phone call", "python+AI+phone+call+outbound"),
    ("Daily.co AI voice", "Daily.co+AI+voice"),
]

seen = set()

for label, query in queries:
    url = f"https://api.github.com/search/repositories?q={query}&sort=stars&order=desc&per_page=10"
    
    r = subprocess.run(["curl", "-sL", "--connect-timeout", "10", "-m", "20",
                        "-H", "Accept: application/vnd.github.v3+json", url],
                       capture_output=True, text=True, timeout=25)
    
    try:
        data = json.loads(r.stdout)
        items = data.get("items", [])
        for repo in items:
            name = repo["full_name"]
            if name not in seen and repo["stargazers_count"] > 0:
                seen.add(name)
                desc = (repo["description"] or "")[:120]
                print(f"⭐ {repo['stargazers_count']:>4} | {name}")
                if desc:
                    print(f"   {desc}")
                print(f"   {repo['html_url']}")
                print()
    except:
        pass
    
    time.sleep(0.5)

print(f"\n共找到 {len(seen)} 个项目")
