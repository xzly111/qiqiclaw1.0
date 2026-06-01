#!/usr/bin/env python3
"""更精准搜索 AI 外呼系统"""
import subprocess, json

queries = [
    ("VAPI / Twilio AI outbound", "VAPI+Twilio+outbound+ calling+AI"),
    ("LiveKit voice agent", "LiveKit+voice+agent+outbound"),
    ("Bland AI / Retell AI alternative", "Bland+AI+alternative+open+source"),
    ("Chinese AI outbound calling", "AI+外呼+开源"),
    ("GSM SIP AI calling", "GSM+SIP+AI+calling+open+source"),
]

for label, query in queries:
    url = f"https://api.github.com/search/repositories?q={query}&sort=stars&order=desc&per_page=5"
    
    r = subprocess.run(["curl", "-sL", "--connect-timeout", "10", "-m", "20",
                        "-H", "Accept: application/vnd.github.v3+json", url],
                       capture_output=True, text=True, timeout=25)
    
    try:
        data = json.loads(r.stdout)
        items = data.get("items", [])
        if items:
            print(f"\n{'='*60}")
            print(f"🔍 {label}")
            print(f"{'='*60}")
            for repo in items[:5]:
                print(f"\n⭐ {repo['stargazers_count']:>4} | {repo['full_name']}")
                desc = (repo['description'] or '')[:100]
                if desc:
                    print(f"   📝 {desc}")
                print(f"   🔗 {repo['html_url']}")
                lang = repo.get('language')
                if lang:
                    print(f"   📚 {lang}")
    except:
        pass
