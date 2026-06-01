#!/usr/bin/env python3
"""配置 OneAPI 到 QiQi claw 项目"""
import subprocess, json, os

PROJECT_DIR = "/home/szd20020329/qiqiclaw"
QI_DIR = PROJECT_DIR + "/.qiqiclaw"

# 1. 先备份原 config.yaml
subprocess.run(["cp", QI_DIR + "/config.yaml", QI_DIR + "/config.yaml.bak"], check=True)
print("✅ config.yaml 已备份")

# 2. 修改 config.yaml - 添加 oneapi 提供商并设为主模型
config_path = QI_DIR + "/config.yaml"
with open(config_path, "r") as f:
    config = f.read()

# 替换 model 部分 - 设置 oneapi 为主提供商
new_model = """model:
  default: claude-sonnet-4-6
  provider: oneapi
  base_url: https://oneapi.hk/v1"""
old_model = config.split("model:")[0] + "model:"
# 找到 model: 开头的几行并替换
lines = config.split("\n")
new_lines = []
i = 0
while i < len(lines):
    if lines[i].startswith("model:"):
        new_lines.append("model:")
        new_lines.append("  default: claude-sonnet-4-6")
        new_lines.append("  provider: oneapi")
        new_lines.append("  base_url: https://oneapi.hk/v1")
        i += 4  # 跳过原来的 4 行
        # 跳过空行
        while i < len(lines) and lines[i].strip() == "":
            i += 1
        continue
    new_lines.append(lines[i])
    i += 1

config = "\n".join(new_lines)

# 添加 oneapi 到 providers
# 在 providers: {} 前后处理
providers_line = None
for j, line in enumerate(new_lines):
    if "providers:" in line and "fallback" not in line and "credential" not in line:
        providers_line = j
        break

if providers_line is not None:
    # 替换空 providers 为带 key 的
    new_lines[providers_line] = "providers:"
    # 如果下一行是 {} 则替换
    if providers_line + 1 < len(new_lines) and "{}" in new_lines[providers_line + 1]:
        new_lines[providers_line + 1] = "  oneapi:"
        new_lines.insert(providers_line + 2, "    api_key_env: ONEAPI_API_KEY")

config = "\n".join(new_lines)

with open(config_path, "w") as f:
    f.write(config)
print("✅ config.yaml 已更新 - 设置 oneapi 为主提供商, 模型 claude-sonnet-4-6")

# 3. 在 .env 中添加 ONEAPI_API_KEY
env_path = QI_DIR + "/.env"
with open(env_path, "r") as f:
    env = f.read()

# 检查是否已存在
if "ONEAPI_API_KEY" not in env:
    env += "\n# OneAPI API Key (中转站)\nONEAPI_API_KEY=sk-KxMDCkKgT6qKYkjj7JXTpvz1tZDoGIPTGmEajShq4Yi4LeQQ\n"
    with open(env_path, "w") as f:
        f.write(env)
    print("✅ .env 已更新 - 添加 ONEAPI_API_KEY")
else:
    print("ℹ️ ONEAPI_API_KEY 已存在，跳过")

print("\n=== 配置完成 ===")
print("主模型: claude-sonnet-4-6")
print("提供商: oneapi")
print("API 地址: https://oneapi.hk/v1")
