# QIQI claw 品牌替换最终报告

**完成时间：** 2026-05-07  
**项目路径：** `/home/szd111/QIQI-claw-v3.0`  
**备份文件：** `QIQI-claw-v3.0-backup-20260507-005417.tar.gz`（92MB）

---

## 替换汇总

| 轮次 | 说明 | 修改文件数 | 替换次数 |
|------|------|-----------|---------|
| 第一轮（昨日） | 基础品牌替换 + 文件/目录重命名 | 1,431 | 16,550 |
| 第二轮 | 环境变量、类名、函数名、patch路径 | 428 | 3,188 |
| 第三轮 | 注释/文档、工具集名、banner | 1,123 | 7,018 |
| 补充修复 | hermes_cli/main.py路径、类名一致性 | ~30 | ~50 |
| **合计** | | **~3,000+** | **~26,800+** |

---

## 替换规则详情

### 模块与运行时
| 原 | 新 |
|----|----|
| `hermes_cli` | `qiqiclaw_cli` |
| `hermes_state` | `qiqiclaw_state` |
| `hermes_constants` | `qiqiclaw_constants` |
| `hermes_logging` | `qiqiclaw_logging` |
| `hermes_time` | `qiqiclaw_time` |
| `-m hermes_cli.main` | `-m qiqiclaw_cli.main` |
| `hermes_cli/main.py` | `qiqiclaw_cli/main.py` |

### 环境变量
| 原 | 新 |
|----|----|
| `HERMES_TIMEZONE` | `QIQICLAW_TIMEZONE` |
| `HERMES_YOLO_MODE` | `QIQICLAW_YOLO_MODE` |
| `HERMES_INTERACTIVE` | `QIQICLAW_INTERACTIVE` |
| `HERMES_EXEC_ASK` | `QIQICLAW_EXEC_ASK` |
| `HERMES_CRON_SESSION` | `QIQICLAW_CRON_SESSION` |
| `HERMES_GATEWAY_SESSION` | `QIQICLAW_GATEWAY_SESSION` |
| `HERMES_ALLOW_PRIVATE_URLS` | `QIQICLAW_ALLOW_PRIVATE_URLS` |
| `HERMES_MAX_ITERATIONS` | `QIQICLAW_MAX_ITERATIONS` |
| `HERMES_REVISION` | `QIQICLAW_REVISION` |
| `HERMES_LANGFUSE_*` | `QIQICLAW_LANGFUSE_*` |
| `HERMES_HOME` | `QIQICLAW_HOME` |

### 类名与常量
| 原 | 新 |
|----|----|
| `HermesAgentLoop` | `QiQiClawAgentLoop` |
| `HermesTokenStorage` | `QiQiTokenStorage` |
| `HermesOverlay` | `QiQiClawOverlay` |
| `HERMES_OVERLAYS` | `QIQICLAW_OVERLAYS` |
| `_HERMES_CORE_TOOLS` | `_QIQICLAW_CORE_TOOLS` |
| `_HERMES_MD_NAMES` | `_QIQICLAW_MD_NAMES` |

### 函数名
| 原 | 新 |
|----|----|
| `load_hermes_dotenv` | `load_qiqiclaw_dotenv` |
| `get_hermes_dir` | `get_qiqiclaw_dir` |
| `_reset_hermes_time_cache` | `_reset_qiqiclaw_time_cache` |
| `_find_hermes_md` | `_find_qiqiclaw_md` |

### 路径与文件名
| 原 | 新 |
|----|----|
| `~/.hermes` | `~/.qiqiclaw` |
| `hermes-gateway.service` | `qiqiclaw-gateway.service` |
| `ai.hermes.gateway` | `ai.qiqiclaw.gateway` |
| `hermes-cli` | `qiqiclaw-cli` |
| `hermes-{platform}` | `qiqiclaw-{platform}` |

---

## 验证结果

所有核心模块 import 通过 ✓

```
✓ import qiqiclaw_cli
✓ import qiqiclaw_constants
✓ import qiqiclaw_state
✓ import qiqiclaw_time
✓ from qiqiclaw_cli.providers import QIQICLAW_OVERLAYS
✓ from qiqiclaw_cli.env_loader import load_qiqiclaw_dotenv
✓ from qiqiclaw_constants import get_qiqiclaw_dir
✓ from environments.agent_loop import QiQiClawAgentLoop
✓ from qiqiclaw_cli import gateway, main, setup, config
✓ import agent.prompt_builder
✓ python3 cli.py --help → "QiQi claw CLI - Interactive AI Assistant"
```

---

## 保留的向后兼容项

- `HERMES.md` 文件名：保留在 `_QIQICLAW_MD_NAMES` 元组中，支持用户旧配置文件
- `.hermes` 目录：代码中已全部替换为 `.qiqiclaw`，但旧目录若存在仍可被迁移脚本识别

---

## 注意事项

1. 两处 `SyntaxWarning` 是原始代码问题，非替换引入：
   - `cli.py:8341` — `return` in `finally` block
   - `banner.py:94` — `"\ "` 无效转义序列
2. 测试文件中的 `HERMES.md` 字符串（测试向后兼容逻辑）保留不变
