#!/usr/bin/env python3
"""搜索 GitHub 上的 AI 外呼客服系统"""
import subprocess, json

# 多种关键词搜索
queries = [
    ("AI outbound calling system", "AI+outbound+calling"),
    ("AI voice agent customer service", "AI+voice+agent+customer+service"),
    ("AI phone sales assistant", "AI+phone+sales+assistant"),
    ("open source call center AI", "open+source+call+center+AI"),
    ("AI telephony bot", "AI+telephony+bot"),
]

for label, query in queries:
    url = f"https://api.github.com/search/repositories?q={query}&sort=stars&order=desc&per_page=5"
    
    cmd = ["curl", "-sL", "--connect-timeout", "10", "-m", "20",
           "-H", "Accept: application/vnd.github.v3+json",
           url]
    
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    
    try:
        data = json.loads(r.stdout)
        items = data.get("items", [])
        print(f"\n{'='*60}")
        print(f"🔍 搜索: {label}")
        print(f"{'='*60}")
        
        for i, repo in enumerate(items[:5], 1):
            name = repo["full_name"]
            stars = repo["stargazers_count"]
            desc = (repo["description"] or "(无描述)")[:100]
            url = repo["html_url"]
            lang = repo.get("language", "N/A")
            print(f"\n{i}. ⭐ {stars} | {name}")
            print(f"   语言: {lang}")
            print(f"   描述: {desc}")
            print(f"   链接: {url}")
            
    except Exception as e:
        print(f"  错误: {e}")
