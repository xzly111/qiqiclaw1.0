# QIQI-Claw 2.0 完整部署指南

## 项目简介

QIQI-Claw 2.0 是基于 QIQI claw 的中文化 AI 代理框架,支持多种 LLM 提供商,具有自我学习能力、技能系统、消息网关等强大功能。

## 系统要求

### 操作系统
- Linux: Ubuntu 20.04+ / Debian 11+ / Fedora 35+
- macOS: macOS 11 (Big Sur) 或更高版本
- Windows: 需要 WSL2 (Windows Subsystem for Linux 2)
- Android: Termux (实验性支持)

### 硬件要求
- CPU: 2核心或以上
- 内存: 最低 2GB RAM,推荐 4GB+
- 磁盘空间: 至少 2GB 可用空间
- 网络: 稳定的互联网连接(用于访问 LLM API)

## WSL2 环境配置(Windows 用户必读)

### 1. 安装 WSL2
在 Windows PowerShell (管理员模式) 中运行:
wsl --install

或者手动安装 Ubuntu:
wsl --install -d Ubuntu

### 2. 更新 WSL2
wsl --update

### 3. 设置 WSL2 为默认版本
wsl --set-default-version 2

### 4. 启动 WSL2 并更新系统
wsl
sudo apt update && sudo apt upgrade -y

## 依赖软件安装

### 1. Python 环境 (必需)
QIQI-Claw 需要 Python 3.10 或更高版本。

Ubuntu/Debian (WSL2):
sudo apt update
sudo apt install -y python3.10 python3.10-venv python3-pip

macOS:
brew install python@3.10

### 2. Git (必需)
Ubuntu/Debian (WSL2):
sudo apt install -y git

macOS:
brew install git

### 3. Node.js 和 npm (可选,用于 TUI 界面)
Ubuntu/Debian (WSL2):
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

macOS:
brew install node

### 4. 其他系统依赖
Ubuntu/Debian (WSL2):
sudo apt install -y build-essential curl wget ca-certificates libssl-dev libffi-dev python3-dev

macOS:
xcode-select --install

## 安装 QIQI-Claw

### 方法一: 快速安装(推荐)
curl -fsSL https://raw.githubusercontent.com/xzly111/QIQI-claw-v3.0/main/scripts/install.sh | bash

安装完成后,重新加载 shell 配置:
source ~/.bashrc

### 方法二: 手动安装
git clone https://github.com/xzly111/QIQI-claw-v3.0.git
cd QIQI-claw-v3.0
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -e .

## 配置 QIQI-Claw

### 1. 运行设置向导
qiqiclaw setup

### 2. 手动配置
mkdir -p ~/.qiqiclaw
cp .qiqiclaw/.env ~/.qiqiclaw/.env

编辑 ~/.qiqiclaw/.env 文件,添加你的 API 密钥:
DEEPSEEK_API_KEY=your_deepseek_key_here
OPENROUTER_API_KEY=your_openrouter_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here
OPENAI_API_KEY=your_openai_key_here

### 3. 选择模型
qiqiclaw model

推荐模型:
- DeepSeek: deepseek/deepseek-v4-pro (性价比高)
- Claude: anthropic/claude-opus-4.7 (最强能力)
- OpenAI: openai/gpt-4-turbo (通用性好)

### 4. 验证安装
qiqiclaw doctor

## 启动和使用

### 1. 启动交互式 CLI
qiqiclaw

### 2. 常用命令
qiqiclaw              # 启动交互式对话
qiqiclaw model        # 选择 LLM 模型
qiqiclaw tools        # 配置工具集
qiqiclaw config set   # 设置配置项
qiqiclaw gateway      # 启动消息网关
qiqiclaw update       # 更新到最新版本
qiqiclaw doctor       # 诊断问题

### 3. 消息网关配置(可选)
qiqiclaw gateway setup
qiqiclaw gateway start

## 高级配置

### 1. 代理配置(中国大陆用户)
在 ~/.qiqiclaw/.env 中添加:
HTTP_PROXY=http://proxy.example.com:8080
HTTPS_PROXY=http://proxy.example.com:8080
NO_PROXY=localhost,127.0.0.1

### 2. 自定义配置文件
配置文件位置: ~/.qiqiclaw/config.yaml

### 3. Docker 部署(可选)
docker build -t qiqiclaw .
docker run -it --rm -v ~/.qiqiclaw:/root/.qiqiclaw -e DEEPSEEK_API_KEY=your_key_here qiqiclaw

## 常见问题

### 1. WSL2 中 Python 版本过低
sudo add-apt-repository ppa:deadsnakes/ppa
sudo apt update
sudo apt install python3.10 python3.10-venv

### 2. 权限问题
chmod +x qiqiclaw
chmod +x qiqiclaw

### 3. 网络连接问题
- 检查防火墙设置
- 配置代理(见上文)
- 使用国内 API 提供商(DeepSeek、GLM、Kimi 等)

### 4. 依赖安装失败
pip cache purge
pip install -e . -i https://pypi.tuna.tsinghua.edu.cn/simple

## 卸载
rm -rf venv
rm -rf ~/.qiqiclaw
cd .. && rm -rf QIQI-claw-v3.0

## 获取帮助
- 文档: https://qiqiclaw.nousresearch.com/docs/
- GitHub Issues: https://github.com/xzly111/QIQI-claw-v3.0/issues
- 原项目: https://github.com/NousResearch/qiqiclaw

## 许可证
MIT License - 详见 LICENSE 文件

最后更新: 2026-05-05
版本: 2.0
