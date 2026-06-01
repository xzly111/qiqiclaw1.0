#!/usr/bin/env python3
"""深入查看房地产相关项目"""
import subprocess, json

repos = [
    "Awaisali36/Outbound-Real-State-Voice-AI-Agent-",
    "santmun/sofia-voice-agent",
    "krishmoran/AI-Cold-Calling",
]

for repo in repos:
    url = f"https://api.github.com/repos/{repo}"
    
    r = subprocess.run(["curl", "-sL", "--connect-timeout", "10", "-m", "15",
                        "-H", "Accept: application/vnd.github.v3+json", url],
                       capture_output=True, text=True, timeout=20)
    
    try:
        data = json.loads(r.stdout)
        print(f"\n{'='*60}")
        print(f"📦 {data['full_name']}")
        print(f"{'='*60}")
        print(f"⭐ {data['stargazers_count']}  🍴 {data['forks_count']}  📋 {data['open_issues_count']}")
        print(f"📝 {data['description'] or '(无描述)'}")
        print(f"🔗 {data['html_url']}")
        print(f"📚 {data.get('language', 'N/A')}  📜 {data.get('license', {}).get('spdx_id', 'N/A') if data.get('license') else 'N/A'}")
        print(f"🕐 创建: {data['created_at'][:10]}  更新: {data['updated_at'][:10]}")
        
        # 获取 README 前 1000 字
        readme_url = f"https://api.github.com/repos/{repo}/readme"
        r2 = subprocess.run(["curl", "-sL", "--connect-timeout", "10", "-m", "15",
                            "-H", "Accept: application/vnd.github.v3.raw", readme_url],
                           capture_output=True, text=True, timeout=20)
        readme = r2.stdout[:1000]
        if readme:
            print(f"\n📖 README 摘要:")
            print(readme[:800])
            
    except Exception as e:
        print(f"\n❌ {repo}: {e}")
