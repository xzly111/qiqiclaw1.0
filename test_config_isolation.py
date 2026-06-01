#!/usr/bin/env python3
"""验证项目配置隔离性：确保所有路径指向项目目录而非 ~/.qiqiclaw"""
import os
import sys

# 模拟无 ~/.qiqiclaw 环境
os.environ["QIQICLAW_HOME"] = "/home/szd20020329/qiqiclaw/.qiqiclaw"
os.environ.pop("HOME", None)  # 故意不设 HOME，确保不依赖它

sys.path.insert(0, "/home/szd20020329/qiqiclaw")
from qiqiclaw_constants import get_qiqiclaw_home, get_config_path

home = get_qiqiclaw_home()
config = get_config_path()

print(f"QIQICLAW_HOME env  = {os.environ.get('QIQICLAW_HOME', 'NOT SET')}")
print(f"get_qiqiclaw_home()  = {home}")
print(f"get_config_path()  = {config}")
print()

# 验证路径
assert str(home) == "/home/szd20020329/qiqiclaw/.qiqiclaw", f"路径错误: {home}"
assert home.exists(), f"目录不存在: {home}"
assert (home / "config.yaml").exists(), "config.yaml 缺失"
assert (home / ".env").exists(), ".env 缺失"
assert (home / "skills").exists(), "skills 目录缺失"
assert (home / "sessions").exists(), "sessions 目录缺失"
assert (home / "memories").exists(), "memories 目录缺失"

print("=== 所有检查通过 ✅ ===")
print()
print("即使删除 ~/.qiqiclaw，项目仍可独立运行：")
print("  启动方式: cd /home/szd20020329/qiqiclaw && ./qiqiclaw")
print("  自检方式: cd /home/szd20020329/qiqiclaw && ./qiqiclaw doctor")
print("  配置目录: /home/szd20020329/qiqiclaw/.qiqiclaw/")
print()
print("配置文件已同步完成:")
print(f"  config.yaml: {(home / 'config.yaml').stat().st_size} bytes")
print(f"  .env:        {(home / '.env').stat().st_size} bytes")
