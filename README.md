# QiQiClaw

QiQiClaw 是一个面向桌面端、终端和自动化场景的智能 AI Agent 项目。它提供 CLI、桌面端、网关服务、工具调用、技能系统、任务调度和多平台扩展能力，可作为个人 AI 助手、开发助手和自动化执行环境使用。

本仓库是 QiQiClaw 的可自动安装源码仓库，已经为桌面端“一键安装 QiQiClaw”准备了稳定的 GitHub 安装入口。

仓库地址：

```text
https://github.com/xzly111/qiqiclaw
```

默认分支：

```text
main
```

## 特性

- Windows 原生支持：支持在 Windows 系统中直接通过 PowerShell 安装和运行，不依赖 WSL2。
- Linux / macOS 支持：提供 Bash 一键安装脚本。
- 桌面端支持：仓库包含 desktop-electron 桌面客户端源码。
- CLI 支持：安装后提供 `qiqiclaw` 命令行入口。
- Gateway 支持：可启动本地网关服务，供桌面端和多平台消息入口调用。
- 技能系统：支持内置 skills 与扩展 skills。
- 插件系统：支持 plugins 扩展。
- 配置文件：提供 `.env.example` 和 `config.example.yaml`。
- 自动安装链路：提供 `scripts/install.sh` 和 `scripts/install.ps1`。

## 快速安装

### Windows 原生安装

在 PowerShell 中运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1 | iex"
```

如果需要跳过交互式配置，可使用：

```powershell
$installer = [ScriptBlock]::Create((irm https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1 -UseBasicParsing))
& $installer -SkipSetup
```

Windows 安装目标：

```text
%USERPROFILE%\.hermes\hermes-agent
```

安装完成后，重新打开 PowerShell，然后运行：

```powershell
qiqiclaw --version
qiqiclaw doctor
qiqiclaw
```

说明：QiQiClaw 支持 Windows 原生运行，不要求安装 WSL2。若你的系统缺少 Git、Python 或 Node.js，安装脚本会尽量完成用户级依赖准备；如果系统策略限制 PowerShell 脚本执行，请使用上面的 `-ExecutionPolicy Bypass` 命令。

### Linux / macOS 安装

```bash
curl -fsSL https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh | bash
```

跳过交互式配置：

```bash
curl -fsSL https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh | bash -s -- --skip-setup
```

安装完成后：

```bash
qiqiclaw --version
qiqiclaw doctor
qiqiclaw
```

## 桌面端自动安装入口

桌面端点击“开始使用 / 安装 QiQiClaw”时，应调用本仓库的安装脚本。

Linux / macOS：

```bash
curl -fsSL https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh | bash -s -- --skip-setup
```

Windows：

```powershell
https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1
```

桌面端源码位置：

```text
desktop-electron/
```

关键桌面端安装链路文件：

```text
desktop-electron/src/main/installer.ts
desktop-electron/src/renderer/src/constants.ts
```

这些文件中的安装 URL 已指向本仓库。

## 仓库结构

```text
qiqiclaw/
├── README.md
├── LICENSE
├── pyproject.toml
├── .env.example
├── config.example.yaml
├── qiqiclaw_cli/
├── scripts/
│   ├── install.sh
│   └── install.ps1
├── skills/
├── plugins/
├── desktop-electron/
└── tests/
```

关键文件：

```text
scripts/install.sh
scripts/install.ps1
pyproject.toml
qiqiclaw_cli/main.py
.env.example
config.example.yaml
desktop-electron/
```

## 安装脚本协议

### scripts/install.sh

Linux / macOS 安装脚本支持：

```bash
--skip-setup
--install-dir <path>
--qiqiclaw-home <path>
```

示例：

```bash
curl -fsSL https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh | bash -s -- --skip-setup
```

### scripts/install.ps1

Windows PowerShell 安装脚本支持：

```powershell
-SkipSetup
-InstallDir <path>
-QiQiClawHome <path>
```

示例：

```powershell
$installer = [ScriptBlock]::Create((irm https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1 -UseBasicParsing))
& $installer -SkipSetup
```

## CLI 使用

安装完成后可使用：

```bash
qiqiclaw
qiqiclaw --version
qiqiclaw doctor
qiqiclaw setup
qiqiclaw model
qiqiclaw config
qiqiclaw gateway
qiqiclaw update
qiqiclaw profile list
qiqiclaw skills browse
qiqiclaw kanban
```

常用命令：

```bash
qiqiclaw              # 进入交互式 CLI
qiqiclaw setup        # 初始化配置
qiqiclaw model        # 选择模型和供应商
qiqiclaw doctor       # 检查运行环境
qiqiclaw gateway run  # 启动网关服务
```

## 配置文件

用户配置目录默认包含：

```text
.env
config.yaml
auth.json
profiles/
logs/
```

示例文件：

```text
.env.example
config.example.yaml
```

`.env` 用于保存 API Key 等敏感信息。不要把真实密钥提交到 GitHub。

## Gateway

QiQiClaw 可启动本地 Gateway，为桌面端和其他平台提供后端服务。

常用命令：

```bash
qiqiclaw gateway run
qiqiclaw gateway setup
qiqiclaw gateway status
```

默认本地服务端口以项目配置为准。桌面端会通过本地服务与 QiQiClaw 后端通信。

## 桌面端开发

桌面端源码位于：

```text
desktop-electron/
```

开发前请进入目录：

```bash
cd desktop-electron
npm install
npm run dev
```

构建命令以 `desktop-electron/package.json` 为准。

## 验收清单

上传和安装链路应满足：

```text
[x] GitHub 仓库可访问
[x] scripts/install.sh 可访问
[x] scripts/install.ps1 可访问
[x] pyproject.toml 可访问
[x] qiqiclaw_cli/main.py 存在
[x] .env.example 存在
[x] config.example.yaml 存在
[x] desktop-electron 桌面端源码存在
[x] Linux/macOS raw install.sh 返回 HTTP 200
[x] Windows raw install.ps1 返回 HTTP 200
[x] qiqiclaw CLI 入口存在
```

仍建议在真实 Windows 环境中继续验证：

```text
[ ] PowerShell 一键安装成功
[ ] qiqiclaw --version 成功
[ ] qiqiclaw doctor 成功
[ ] qiqiclaw gateway 可启动
[ ] 桌面端首次安装流程成功
[ ] 桌面端安装完成后可进入模型配置页
[ ] 配置模型后可进入主界面并聊天
```

## Windows 原生支持说明

QiQiClaw 的目标是支持 Windows 原生运行，不依赖 WSL2。Windows 场景使用 PowerShell 安装脚本 `scripts/install.ps1`，并通过 Python 虚拟环境和用户级依赖完成安装。

如果 Windows 环境中缺少必要组件，请优先检查：

```text
PowerShell 版本
Python 版本
Git 是否可用
Node.js 是否可用
用户目录写入权限
PowerShell 执行策略
网络是否能访问 raw.githubusercontent.com
```

## 安全说明

- 不要提交真实 API Key、Token、Cookie 或密码。
- `.env.example` 只保留空值或示例字段。
- 用户私有配置应保存在本机用户配置目录。
- GitHub 仓库中只保留源码、示例配置和安装脚本。

## License

MIT — see [LICENSE](LICENSE).
