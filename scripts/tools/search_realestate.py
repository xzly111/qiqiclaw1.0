#!/usr/bin/env python3
"""搜索房地产 AI 外呼项目"""
import subprocess, json, time

queries = [
    ("real estate AI calling", "real+estate+AI+calling+outbound"),
    ("real estate voice agent", "real+estate+voice+agent"),
    ("real estate cold calling AI", "real+estate+cold+calling+AI"),
    ("property AI phone agent", "property+AI+phone+agent"),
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
        print(f"\n{'='*50}")
        print(f"🔍 {label}")
        print(f"{'='*50}")
        for repo in items:
            name = repo["full_name"]
            if name not in seen:
                seen.add(name)
                desc = (repo["description"] or "")[:120]
                stars = repo["stargazers_count"]
                lang = repo.get("language", "N/A")
                url_r = repo["html_url"]
                print(f"\n⭐ {stars} | {name}  [{lang}]")
                if desc:
                    print(f"   📝 {desc}")
                print(f"   🔗 {url_r}")
    except:
        pass
    
    time.sleep(0.5)

print(f"\n\n共找到 {len(seen)} 个项目")
