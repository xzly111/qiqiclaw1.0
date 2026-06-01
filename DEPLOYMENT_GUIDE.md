# QIQI-claw 2.0 完整部署指南

## 项目简介

QIQI-claw 2.0 是基于 QIQI claw 的中文化 AI 代理框架，支持多种 AI 模型和平台集成，提供完整的 CLI、TUI 和 Web 界面。

**GitHub 仓库**: https://github.com/xzly111/QIQI-claw2.0

---

## 系统要求

### 最低配置
- **操作系统**: Linux, macOS, WSL2 (Windows), Android (Termux)
- **Python**: 3.11 或更高版本
- **内存**: 至少 2GB RAM
- **磁盘空间**: 至少 5GB 可用空间
- **网络**: 稳定的互联网连接（用于 API 调用）

### 推荐配置
- **操作系统**: Ubuntu 20.04+ / macOS 12+ / WSL2
- **Python**: 3.11 或 3.12
- **内存**: 4GB+ RAM
- **磁盘空间**: 10GB+ 可用空间
- **CPU**: 2 核心或更多

### 支持的平台
- ✅ Linux (Ubuntu, Debian, CentOS, Arch 等)
- ✅ macOS (Intel 和 Apple Silicon)
- ✅ Windows (通过 WSL2)
- ✅ Android (通过 Termux)
- ❌ Windows 原生 (不支持)

---

## 依赖环境

### 系统依赖

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install -y build-essential curl git python3 python3-dev python3-venv \
    libffi-dev ripgrep ffmpeg gcc openssh-client nodejs npm
```

#### macOS
```bash
# 安装 Homebrew (如果未安装)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 安装依赖
brew install python@3.11 git ripgrep ffmpeg node
```

#### WSL2 (Windows)
```bash
# 在 PowerShell 中安装 WSL2
wsl --install -d Ubuntu-24.04

# 进入 WSL2 后执行 Ubuntu 的安装命令
sudo apt update
sudo apt install -y build-essential curl git python3 python3-dev python3-venv \
    libffi-dev ripgrep ffmpeg gcc openssh-client nodejs npm
```

### Python 包管理器

项目使用 `uv` 作为包管理器（比 pip 更快）：

```bash
# 自动安装（推荐）
curl -LsSf https://astral.sh/uv/install.sh | sh

# 手动安装
pip install uv
```

---

## 快速部署（推荐）

### 方法 1: 一键安装脚本

```bash
# 克隆仓库
git clone https://github.com/xzly111/QIQI-claw2.0.git
cd QIQI-claw2.0

# 运行安装脚本
./setup-qiqiclaw.sh

# 重新加载 shell 配置
source ~/.bashrc  # 或 source ~/.zshrc

# 启动配置向导
qiqiclaw setup
```

安装脚本会自动完成：
- ✅ 检测并安装 uv
- ✅ 创建 Python 虚拟环境
- ✅ 安装所有依赖
- ✅ 创建 .env 配置文件
- ✅ 设置命令行工具
- ✅ 同步内置技能

---

## 手动部署（详细步骤）

### 1. 克隆项目

```bash
git clone https://github.com/xzly111/QIQI-claw2.0.git
cd QIQI-claw2.0
```

### 2. 创建虚拟环境

```bash
# 使用 uv 创建虚拟环境
uv venv venv --python 3.11

# 激活虚拟环境
source venv/bin/activate  # Linux/macOS
# 或
.\venv\Scripts\activate  # Windows (如果支持)
```

### 3. 安装依赖

```bash
# 完整安装（推荐）
uv pip install -e ".[all]"

# 或最小安装（仅核心功能）
uv pip install -e "."

# 或特定功能安装
uv pip install -e ".[messaging,voice,web]"
```

**可选依赖说明**:
- `all` - 所有功能（推荐）
- `messaging` - Telegram, Discord, Slack 等消息平台
- `voice` - 语音识别和 TTS
- `web` - Web 仪表板
- `mcp` - MCP 协议支持
- `dev` - 开发工具

### 4. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑配置文件
nano .env  # 或使用其他编辑器
```

**必需的 API 密钥**（至少配置一个）:

```bash
# DeepSeek (推荐，性价比高)
DEEPSEEK_API_KEY=sk-your-deepseek-key

# 或 OpenRouter (支持 200+ 模型)
OPENROUTER_API_KEY=sk-or-your-key

# 或 OpenAI
OPENAI_API_KEY=sk-your-openai-key

# 或 Anthropic Claude
ANTHROPIC_API_KEY=sk-ant-your-key
```

**可选配置**:

```bash
# 微信集成
WEIXIN_ACCOUNT_ID=your-account-id
WEIXIN_TOKEN=your-token
WEIXIN_BASE_URL=https://ilinkai.weixin.qq.com

# Telegram Bot
TELEGRAM_BOT_TOKEN=your-bot-token

# Discord Bot
DISCORD_BOT_TOKEN=your-discord-token
```

### 5. 创建配置文件

```bash
# 运行配置向导
qiqiclaw setup

# 或手动创建配置目录
mkdir -p ~/.qiqiclaw
```

配置向导会引导你完成：
- ✅ 选择 AI 模型提供商
- ✅ 配置 API 密钥
- ✅ 设置工具集
- ✅ 配置消息平台（可选）

### 6. 验证安装

```bash
# 检查版本
qiqiclaw --version

# 运行诊断
qiqiclaw doctor

# 查看配置
qiqiclaw status
```

---

## Docker 部署

### 使用 Docker Compose（推荐）

```bash
# 克隆项目
git clone https://github.com/xzly111/QIQI-claw2.0.git
cd QIQI-claw2.0

# 配置环境变量
cp .env.example .env
nano .env  # 填入你的 API 密钥

# 构建并启动
HERMES_UID=$(id -u) HERMES_GID=$(id -g) docker compose up -d

# 查看日志
docker compose logs -f gateway

# 停止服务
docker compose down
```

### 使用 Dockerfile

```bash
# 构建镜像
docker build -t qiqiclaw:latest .

# 运行容器
docker run -d \
  --name qiqiclaw \
  -v ~/.qiqiclaw:/opt/data \
  -e DEEPSEEK_API_KEY=your-key \
  qiqiclaw:latest gateway run

# 查看日志
docker logs -f qiqiclaw
```

---

## 配置文件说明

### 主配置文件: `~/.qiqiclaw/config.yaml`

```yaml
model:
  default: deepseek-v4-flash  # 默认模型
  provider: deepseek           # 提供商
  base_url: https://api.deepseek.com/v1

agent:
  max_turns: 90                # 最大对话轮数
  gateway_timeout: 1800        # 网关超时（秒）

terminal:
  backend: local               # 终端后端: local, docker, ssh
  timeout: 180                 # 命令超时（秒）

display:
  personality: kawaii          # 个性化设置
  show_reasoning: true         # 显示推理过程
  streaming: true              # 流式输出
```

### 认证配置: `~/.qiqiclaw/auth.json`

```json
{
  "version": 1,
  "providers": {},
  "credential_pool": {
    "deepseek": [
      {
        "label": "DEEPSEEK_API_KEY",
        "auth_type": "api_key",
        "source": "env:DEEPSEEK_API_KEY"
      }
    ]
  }
}
```

---

## 使用指南

### 基本命令

```bash
# 启动交互式 CLI
qiqiclaw

# 选择模型
qiqiclaw model

# 配置工具
qiqiclaw tools

# 启动消息网关（Telegram, Discord 等）
qiqiclaw gateway start

# 查看帮助
qiqiclaw --help
```

### 常用操作

```bash
# 开始新对话
/new

# 切换模型
/model deepseek:deepseek-v4-flash

# 压缩上下文
/compress

# 查看使用情况
/usage

# 重试上一次响应
/retry

# 撤销上一轮对话
/undo
```

### 消息平台集成

```bash
# 配置网关
qiqiclaw gateway setup

# 启动网关（前台运行）
qiqiclaw gateway run

# 安装为系统服务（后台运行）
qiqiclaw gateway install

# 查看网关状态
qiqiclaw gateway status
```

---

## 常见问题

### 1. 安装失败

**问题**: `uv` 安装失败
```bash
# 解决方案：使用 pip 安装
python3 -m pip install -e ".[all]"
```

**问题**: Python 版本不兼容
```bash
# 解决方案：安装 Python 3.11
# Ubuntu/Debian
sudo apt install python3.11 python3.11-venv

# macOS
brew install python@3.11
```

### 2. API 密钥问题

**问题**: API 调用失败
```bash
# 检查密钥是否正确配置
qiqiclaw status

# 重新配置
qiqiclaw setup
```

### 3. 权限问题

**问题**: 命令未找到
```bash
# 添加到 PATH
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

### 4. Docker 问题

**问题**: 权限错误
```bash
# 使用正确的 UID/GID
HERMES_UID=$(id -u) HERMES_GID=$(id -g) docker compose up -d
```

---

## 性能优化

### 1. 使用更快的模型

```bash
# 切换到 flash 版本（更快，成本更低）
qiqiclaw model
# 选择: deepseek-v4-flash
```

### 2. 启用提示缓存

在 `~/.qiqiclaw/config.yaml` 中：

```yaml
prompt_caching:
  cache_ttl: 5m  # 缓存 5 分钟
```

### 3. 优化上下文管理

```yaml
compression:
  enabled: true
  threshold: 0.5      # 50% 时触发压缩
  target_ratio: 0.2   # 压缩到 20%
```

---

## 安全建议

### 1. 保护 API 密钥

```bash
# 不要将 .env 文件提交到 Git
echo ".env" >> .gitignore
echo ".qiqiclaw/" >> .gitignore

# 设置文件权限
chmod 600 ~/.qiqiclaw/auth.json
chmod 600 .env
```

### 2. 使用环境变量

```bash
# 推荐：从环境变量读取密钥
export DEEPSEEK_API_KEY="your-key"
qiqiclaw
```

### 3. 定期更新

```bash
# 更新到最新版本
cd QIQI-claw2.0
git pull origin main
uv pip install -e ".[all]" --upgrade
```

---

## 更新和维护

### 更新项目

```bash
# 进入项目目录
cd QIQI-claw2.0

# 拉取最新代码
git pull origin main

# 更新依赖
source venv/bin/activate
uv pip install -e ".[all]" --upgrade

# 重启服务（如果使用网关）
qiqiclaw gateway restart
```

### 备份配置

```bash
# 备份配置目录
tar -czf qiqiclaw-backup-$(date +%Y%m%d).tar.gz ~/.qiqiclaw/

# 恢复配置
tar -xzf qiqiclaw-backup-20260504.tar.gz -C ~/
```

---

## 卸载

```bash
# 停止服务
qiqiclaw gateway stop

# 删除虚拟环境
rm -rf venv/

# 删除配置（可选）
rm -rf ~/.qiqiclaw/

# 删除项目
cd ..
rm -rf QIQI-claw2.0/

# 删除命令链接
rm ~/.local/bin/qiqiclaw
rm ~/.local/bin/qiqiclaw
```

---

## 技术支持

- **GitHub Issues**: https://github.com/xzly111/QIQI-claw2.0/issues
- **原项目文档**: https://qiqiclaw.nousresearch.com/docs/
- **Discord 社区**: https://discord.gg/NousResearch

---

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

---

## 贡献者

- 原项目: [Nous Research](https://nousresearch.com)
- 中文化: QiQi Claw Team
- 维护者: xzly111

---

**最后更新**: 2026-05-04
