#!/usr/bin/env python3
"""
全面迁移 ~/.qiqiclaw 用户配置到项目 .qiqiclaw
确保删除家目录后项目依然正常工作
"""
import subprocess, shutil, os, json, filecmp

HOME = "/home/szd20020329/.qiqiclaw"
PROJ = "/home/szd20020329/qiqiclaw/.qiqiclaw"

def run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
    return r.stdout.strip()

def cp(src, dst):
    subprocess.run(["cp", "-rf", src, dst], check=True)

print("=" * 60)
print("全面迁移用户配置 → 项目配置")
print("=" * 60)

# ── 1. 记忆数据 ──────────────────────────────────────────
print("\n📦 1/6 记忆数据...")
if os.path.exists(f"{HOME}/memories/USER.md"):
    cp(f"{HOME}/memories/USER.md", f"{PROJ}/memories/USER.md")
    print("  ✅ USER.md 已迁移")

if os.path.exists(f"{HOME}/memories/USER.md.lock"):
    cp(f"{HOME}/memories/USER.md.lock", f"{PROJ}/memories/USER.md.lock")

# MEMORY.md: 合并家目录和项目的，保留家目录的（最新）
if os.path.exists(f"{HOME}/memories/MEMORY.md") and os.path.exists(f"{PROJ}/memories/MEMORY.md"):
    home_mem = open(f"{HOME}/memories/MEMORY.md").read()
    proj_mem = open(f"{PROJ}/memories/MEMORY.md").read()
    if len(home_mem) >= len(proj_mem):
        cp(f"{HOME}/memories/MEMORY.md", f"{PROJ}/memories/MEMORY.md")
        print("  ✅ MEMORY.md 已同步（家目录版本）")
    else:
        print("  ℹ️ MEMORY.md 项目版本更新，保留")
elif os.path.exists(f"{HOME}/memories/MEMORY.md"):
    cp(f"{HOME}/memories/MEMORY.md", f"{PROJ}/memories/MEMORY.md")
    print("  ✅ MEMORY.md 已迁移")

# ── 2. 会话历史 ──────────────────────────────────────────
print("\n📦 2/6 会话历史...")
# 停止当前运行的 gateway（如果有）
subprocess.run(["pkill", "-f", "qiqiclaw.*gateway"], capture_output=True)
subprocess.run(["pkill", "-f", "qiqiclaw.*gateway"], capture_output=True)

if os.path.exists(f"{HOME}/state.db"):
    size_home = os.path.getsize(f"{HOME}/state.db")
    size_proj = os.path.getsize(f"{PROJ}/state.db") if os.path.exists(f"{PROJ}/state.db") else 0
    
    # 总是用家目录的 state.db（它有真实会话数据）
    cp(f"{HOME}/state.db", f"{PROJ}/state.db")
    cp(f"{HOME}/state.db-shm", f"{PROJ}/state.db-shm")
    cp(f"{HOME}/state.db-wal", f"{PROJ}/state.db-wal")
    print(f"  ✅ state.db 已迁移 ({size_home//1024}KB → {PROJ}/)")

# 迁移 sessions 目录
if os.path.exists(f"{HOME}/sessions"):
    for f in os.listdir(f"{HOME}/sessions"):
        src = f"{HOME}/sessions/{f}"
        dst = f"{PROJ}/sessions/{f}"
        if os.path.isfile(src):
            cp(src, dst)
    count = len(os.listdir(f"{HOME}/sessions"))
    print(f"  ✅ {count} 个会话文件已迁移")

# ── 3. 微信网关数据 ─────────────────────────────────────
print("\n📦 3/6 微信网关数据...")
if os.path.exists(f"{HOME}/weixin"):
    cp(f"{HOME}/weixin", f"{PROJ}/weixin")
    print("  ✅ weixin/ 目录已迁移")

if os.path.exists(f"{HOME}/channel_directory.json"):
    cp(f"{HOME}/channel_directory.json", f"{PROJ}/channel_directory.json")
    print("  ✅ channel_directory.json 已迁移")

if os.path.exists(f"{HOME}/gateway_state.json"):
    cp(f"{HOME}/gateway_state.json", f"{PROJ}/gateway_state.json")
    print("  ✅ gateway_state.json 已迁移")

if os.path.exists(f"{HOME}/gateway.pid"):
    cp(f"{HOME}/gateway.pid", f"{PROJ}/gateway.pid")
if os.path.exists(f"{HOME}/gateway.lock"):
    cp(f"{HOME}/gateway.lock", f"{PROJ}/gateway.lock")

# ── 4. 合并 .env ────────────────────────────────────────
print("\n📦 4/6 环境变量...")
home_env = {}
proj_env = {}

# 解析家目录 .env
if os.path.exists(f"{HOME}/.env"):
    for line in open(f"{HOME}/.env"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            home_env[k.strip()] = v.strip()

# 解析项目 .env
for line in open(f"{PROJ}/.env"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        proj_env[k.strip()] = v.strip()

# 合并：家目录有但项目没有的键，补充到项目
added = []
for k, v in home_env.items():
    if k not in proj_env:
        proj_env[k] = v
        added.append(k)

if added:
    # 追加到项目 .env
    with open(f"{PROJ}/.env", "a") as f:
        f.write("\n# ── 从 ~/.qiqiclaw 合并的变量 ──\n")
        for k in added:
            f.write(f"{k}={proj_env[k]}\n")
    print(f"  ✅ 补充了 {len(added)} 个环境变量: {', '.join(added)}")
else:
    print("  ℹ️ .env 已完整，无需补充")

# 确保 ONEAPI_API_KEY 存在
if "ONEAPI_API_KEY" not in proj_env and "ONEAPI_API_KEY" not in home_env:
    with open(f"{PROJ}/.env", "a") as f:
        f.write("\nONEAPI_API_KEY=sk-KxMDCkKgT6qKYkjj7JXTpvz1tZDoGIPTGmEajShq4Yi4LeQQ\n")
    print("  ✅ 补充了 ONEAPI_API_KEY")

# ── 5. 缓存、检查点、其他数据 ──────────────────────────
print("\n📦 5/6 缓存和其他数据...")

# models_dev_cache.json
if os.path.exists(f"{HOME}/models_dev_cache.json"):
    size_h = os.path.getsize(f"{HOME}/models_dev_cache.json")
    size_p = os.path.getsize(f"{PROJ}/models_dev_cache.json") if os.path.exists(f"{PROJ}/models_dev_cache.json") else 0
    if size_h > size_p:
        cp(f"{HOME}/models_dev_cache.json", f"{PROJ}/models_dev_cache.json")
        print(f"  ✅ models_dev_cache.json 已迁移 ({size_h//1024}KB)")
    else:
        print("  ℹ️ 项目缓存已是最新")

# checkpoints
if os.path.exists(f"{HOME}/checkpoints"):
    for f in os.listdir(f"{HOME}/checkpoints"):
        src = f"{HOME}/checkpoints/{f}"
        dst = f"{PROJ}/checkpoints/{f}"
        if os.path.isfile(src) and not os.path.exists(dst):
            cp(src, dst)
    print(f"  ✅ checkpoints 已迁移")

# kanban.db
if os.path.exists(f"{HOME}/kanban.db") and not os.path.exists(f"{PROJ}/kanban.db"):
    cp(f"{HOME}/kanban.db", f"{PROJ}/kanban.db")
    print("  ✅ kanban.db 已迁移")

# .hermes_history
if os.path.exists(f"{HOME}/.hermes_history") and not os.path.exists(f"{PROJ}/.hermes_history"):
    cp(f"{HOME}/.hermes_history", f"{PROJ}/.hermes_history")
    print("  ✅ .hermes_history 已迁移")

# cache 目录
if os.path.exists(f"{HOME}/cache"):
    subprocess.run(["cp", "-rn", f"{HOME}/cache/.", f"{PROJ}/cache/"], capture_output=True)
    print("  ✅ cache/ 已合并")

# logs (仅复制最新的)
if os.path.exists(f"{HOME}/logs"):
    for f in os.listdir(f"{HOME}/logs"):
        src = f"{HOME}/logs/{f}"
        dst = f"{PROJ}/logs/{f}"
        if os.path.isfile(src) and not os.path.exists(dst):
            cp(src, dst)
    print("  ✅ logs 已合并")

# ── 6. 保留 OneAPI 配置 ─────────────────────────────────
print("\n📦 6/6 验证 OneAPI 配置...")
config_text = open(f"{PROJ}/config.yaml").read()
if "oneapi" in config_text and "claude-sonnet-4-6" in config_text:
    print("  ✅ OneAPI 配置已保留（主模型: claude-sonnet-4-6）")
else:
    print("  ❌ OneAPI 配置丢失！")

print("\n" + "=" * 60)
print("迁移完成！")
print("=" * 60)
