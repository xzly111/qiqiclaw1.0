#!/usr/bin/env python3
"""深入查看适合的项目"""
import subprocess, json

repos = [
    "lihaiya/freeipcc",
    "aicc2025/sip-to-ai",
    "vaheed/sip-ai-agent",
]

for repo in repos:
    r = subprocess.run(["curl", "-sL", "--connect-timeout", "10", "-m", "15",
                        "-H", "Accept: application/vnd.github.v3+json",
                        f"https://api.github.com/repos/{repo}"],
                       capture_output=True, text=True, timeout=20)
    try:
        d = json.loads(r.stdout)
        print(f"\n{'='*60}")
        print(f"📦 {d['full_name']}")
        print(f"{'='*60}")
        print(f"⭐ {d['stargazers_count']}  🍴 {d['forks_count']}  📋 {d['open_issues_count']}")
        print(f"📝 {(d.get('description') or '无描述')[:200]}")
        print(f"🔗 {d['html_url']}")
        print(f"📚 {d.get('language', 'N/A')}  📜 {d.get('license',{}).get('spdx_id','N/A') if d.get('license') else '无'}")
        
        # 获取 README
        r2 = subprocess.run(["curl", "-sL", "--connect-timeout", "10", "-m", "15",
                            "-H", "Accept: application/vnd.github.v3.raw",
                            f"https://api.github.com/repos/{repo}/readme"],
                           capture_output=True, text=True, timeout=20)
        readme = r2.stdout[:1500]
        if readme:
            print(f"\n📖 README 摘要:")
            print(readme[:1200])
    except Exception as e:
        print(f"\n❌ {repo}: {e}")
