# QiQiClaw GitHub 自动安装仓库

生成状态：当前仓库已按桌面端自动安装链路准备。

本仓库是 QiQiClaw 的可自动安装源码仓库，面向桌面端、终端和自动化场景。它提供 CLI、桌面端、Gateway、工具调用、技能系统、任务调度、多平台扩展能力，以及供桌面端“一键安装 QiQiClaw”使用的稳定 GitHub Raw 安装入口。

仓库地址：

```text
https://github.com/xzly111/qiqiclaw
```

默认分支：

```text
main
```

## 1. 结论

如果希望桌面端点击“安装 QiQiClaw”后真正安装 QiQiClaw，GitHub 仓库必须不是普通源码备份，而是一个可被桌面端自动安装的工程仓库。

本仓库已经按该目标提供核心入口：

```text
scripts/install.sh
scripts/install.ps1
pyproject.toml
qiqiclaw_cli/main.py
qiqiclaw CLI 入口
desktop-electron 桌面端源码
.env.example
config.example.yaml
```

桌面端后续应调用本仓库 Raw 安装脚本，而不是旧安装源。

Linux / macOS：

```bash
curl -fsSL https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh | bash -s -- --skip-setup
```

Windows：

```powershell
https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1
```

## 2. 当前桌面端安装链路

桌面端点击“开始使用 / 安装 QiQiClaw”后的核心流程为：

```text
Welcome.tsx
  -> onStart()
  -> App.tsx 切换到 installing
  -> Install.tsx
  -> window.qiqiclawAPI.startInstall()
  -> preload/index.ts
  -> ipcRenderer.invoke("start-install")
  -> main/index.ts
  -> runInstall()
  -> main/installer.ts
```

本仓库中的关键桌面端安装链路文件：

```text
desktop-electron/src/main/installer.ts
desktop-electron/src/renderer/src/constants.ts
```

这些文件中的安装 URL 应指向：

```text
https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh
https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1
```

## 3. 为什么需要这个 GitHub 仓库

桌面端自动安装需要一个稳定、公开、可直接下载的远程入口。该仓库承担以下职责：

1. 提供 QiQiClaw 源码下载地址。
2. 提供 Linux / macOS 一键安装脚本。
3. 提供 Windows PowerShell 一键安装脚本。
4. 创建 Python 虚拟环境并安装 CLI。
5. 初始化用户配置目录。
6. 提供桌面端可调用的命令。
7. 保证安装完成后 Gateway 可以启动。
8. 提供可验证的 Raw URL，方便桌面端和用户手动安装。

## 4. 推荐仓库信息

当前仓库：

```text
GitHub 用户/组织：xzly111
仓库名：qiqiclaw
默认分支：main
仓库地址：https://github.com/xzly111/qiqiclaw
```

Raw 安装入口：

```text
https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh
https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1
```

## 5. 仓库结构

推荐并已采用的仓库结构：

```text
qiqiclaw/
├── README.md
├── LICENSE
├── pyproject.toml
├── requirements.txt
├── .env.example
├── config.example.yaml
├── qiqiclaw_cli/
│   ├── __init__.py
│   └── main.py
├── scripts/
│   ├── install.sh
│   └── install.ps1
├── skills/
├── plugins/
├── desktop-electron/
└── tests/
```

必须存在：

```text
scripts/install.sh
scripts/install.ps1
pyproject.toml
qiqiclaw_cli/main.py
```

强烈建议存在：

```text
.env.example
config.example.yaml
README.md
skills/
plugins/
desktop-electron/
```

## 6. 安装目录策略

### 6.1 第一阶段：优先保证桌面端可自动安装

第一阶段目标是让桌面端稳定完成“安装 QiQiClaw”，因此安装脚本需要兼容桌面端当前的本地探测逻辑，同时让用户看到和使用 QiQiClaw。

安装完成后应至少保证：

```text
用户配置目录存在
源码安装目录存在
Python venv 存在
qiqiclaw 命令可运行
.env 存在
config.yaml 存在
profiles/ 存在
logs/ 存在
```

### 6.2 第二阶段：逐步迁移内部命名和路径

当自动安装链路稳定后，再逐步迁移内部常量、目录、远程探测逻辑和测试用例。这样可以降低一次性迁移导致桌面端不可用的风险。

建议迁移顺序：

```text
第一步：稳定 GitHub Raw 安装源
第二步：保证 qiqiclaw CLI 和 Gateway 可用
第三步：桌面端切换安装 URL
第四步：验证首次安装、模型配置、Gateway、聊天
第五步：逐步清理内部兼容命名和历史路径
```

## 7. CLI 兼容要求

桌面端当前依赖的核心命令包括：

```bash
qiqiclaw --version
qiqiclaw gateway
qiqiclaw doctor
qiqiclaw update
qiqiclaw profile list
qiqiclaw profile use <name>
qiqiclaw profile create <name>
qiqiclaw profile delete <name>
qiqiclaw skills browse --query <query> --json
qiqiclaw skills install <identifier> --yes
qiqiclaw skills uninstall <name>
qiqiclaw kanban ...
```

安装完成后常用命令：

```bash
qiqiclaw              # 进入交互式 CLI
qiqiclaw --version    # 查看版本
qiqiclaw setup        # 初始化配置
qiqiclaw model        # 选择模型和供应商
qiqiclaw doctor       # 检查运行环境
qiqiclaw gateway run  # 启动 Gateway
```

## 8. pyproject.toml 要求

`pyproject.toml` 至少应包含项目元信息、Python 版本要求、依赖和命令行入口。

关键要求：

```text
[project]
name = "qiqiclaw"
requires-python = ">=3.10" 或更高

[project.scripts]
qiqiclaw = "qiqiclaw_cli.main:main"
```

本仓库已提供 `qiqiclaw` CLI 入口，并保留必要的兼容入口以降低桌面端迁移风险。

## 9. install.sh 协议要求

Linux / macOS 安装脚本路径：

```text
scripts/install.sh
```

建议支持：

```bash
--skip-setup
--install-dir <path>
--qiqiclaw-home <path>
```

本仓库安装命令：

```bash
curl -fsSL https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh | bash
```

跳过交互式配置：

```bash
curl -fsSL https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh | bash -s -- --skip-setup
```

安装脚本推荐行为：

1. 创建用户配置目录。
2. clone 或更新 QiQiClaw 仓库。
3. 创建 Python 虚拟环境。
4. 安装当前项目。
5. 创建 `qiqiclaw` 启动入口。
6. 初始化 `.env`、`config.yaml`、`profiles/`、`logs/`。
7. 支持 `--skip-setup` 跳过交互式模型配置。

## 10. install.ps1 协议要求

Windows 安装脚本路径：

```text
scripts/install.ps1
```

Windows 原生 PowerShell 安装：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1 | iex"
```

跳过交互式配置：

```powershell
$installer = [ScriptBlock]::Create((irm https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1 -UseBasicParsing))
& $installer -SkipSetup
```

建议支持：

```powershell
-SkipSetup
-InstallDir <path>
-QiQiClawHome <path>
```

说明：QiQiClaw 支持 Windows 原生运行。若系统缺少 Git、Python 或 Node.js，安装脚本会尽量完成用户级依赖准备；如果系统策略限制脚本执行，请使用上面的 `-ExecutionPolicy Bypass` 命令。

## 11. 桌面端需要修改的位置

当 GitHub 安装源准备好后，桌面端第一阶段只需要替换安装 URL。

### 11.1 installer.ts

文件：

```text
desktop-electron/src/main/installer.ts
```

应使用：

```text
https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.sh
https://raw.githubusercontent.com/xzly111/qiqiclaw/main/scripts/install.ps1
```

### 11.2 constants.ts

文件：

```text
desktop-electron/src/renderer/src/constants.ts
```

安装失败页、复制按钮、手动安装提示中的命令也应同步替换为本仓库 Raw URL。

### 11.3 错误文案

安装失败时给用户展示的终端建议命令应指向本仓库，避免用户复制到旧安装源。

## 12. 推荐迁移阶段

### 阶段一：只换安装源，保留兼容逻辑

目标：

```text
桌面端安装入口切换到 xzly111/qiqiclaw
安装结果是真正的 QiQiClaw 后端和 CLI
尽量不大改已有桌面端路径探测逻辑
```

优点：

1. 改动小。
2. 风险低。
3. 不影响当前桌面端功能。
4. 可以最快完成“安装 QiQiClaw”的用户体验闭环。

### 阶段二：内部 CLI 调用迁移

目标：

```text
桌面端优先调用 qiqiclaw
必要时保留兼容回退
```

需要验证：

```text
Gateway 启动
Profile 切换
Skills 浏览/安装
Kanban 命令
远程 SSH 探测
版本检测
Doctor
```

### 阶段三：目录和命名清理

目标：逐步迁移到纯 QiQiClaw 命名的目录、常量和用户可见文案。

建议在完成真实用户安装验证后再进行此阶段。

## 13. 上传 GitHub 前检查清单

上传和安装链路至少要满足：

```text
[x] 仓库公开或桌面端可访问
[x] scripts/install.sh 存在
[x] scripts/install.ps1 存在
[x] pyproject.toml 存在
[x] qiqiclaw_cli.main:main 可运行入口存在
[x] .env.example 存在
[x] config.example.yaml 存在
[x] README.md 存在
[x] desktop-electron/ 存在
[x] qiqiclaw CLI 入口存在
[ ] pip install -e . 成功
[ ] qiqiclaw --version 成功
[ ] qiqiclaw doctor 可运行
[ ] qiqiclaw update 可运行
[ ] qiqiclaw profile list 可运行
[ ] qiqiclaw skills browse --json 可运行
[ ] qiqiclaw kanban 相关命令可运行或有兼容返回
[ ] --skip-setup 不进入交互式配置
[ ] 安装完成后生成 .env / config.yaml / profiles
[ ] Linux / macOS 无交互安装成功
[ ] Windows PowerShell 无交互安装成功
```

## 14. 桌面端切换安装源后的验收清单

桌面端改完安装 URL 后，需要验证：

```text
[ ] 首次打开显示 QiQiClaw 欢迎页
[ ] 点击开始使用进入安装确认页
[ ] 安装路径显示正常
[ ] 点击安装后能下载 xzly111/qiqiclaw
[ ] 安装进度日志显示正常
[ ] 安装完成后进入模型配置页
[ ] 配置 DeepSeek / OpenRouter / 本地模型后可进入主界面
[ ] Gateway 能在本机启动
[ ] 聊天可以返回结果
[ ] Settings 中版本检测正常
[ ] Doctor 正常
[ ] Skills 页面正常
[ ] Profiles 页面正常
[ ] Kanban / 处理器 / 存储挂载等模块不受影响
```

## 15. 风险点

### 15.1 直接大规模替换目录风险高

如果在第一阶段直接替换所有历史目录、常量和探测逻辑，可能影响：

```text
安装检测
使用现有安装
Gateway 启动
Profile 切换
Skills 浏览/安装
Kanban
SSH 远程模式
测试用例
已有用户数据
```

建议先保证安装链路稳定，再做内部清理。

### 15.2 只改品牌不改安装源会导致安装链路不一致

用户看到 QiQiClaw，但安装脚本如果仍指向旧来源，就无法形成真正的 QiQiClaw 自动安装闭环。

### 15.3 不保留兼容入口会导致桌面端部分功能失效

桌面端仍可能存在历史路径探测和兼容调用。第一阶段应保留必要兼容入口，等桌面端内部调用全部迁移后再清理。

## 16. 推荐最终方案

最稳路线：

```text
第一步：使用 xzly111/qiqiclaw 作为公开安装源
第二步：仓库提供 install.sh / install.ps1
第三步：安装脚本输出桌面端可识别的安装结构
第四步：安装后提供 qiqiclaw CLI
第五步：桌面端只替换安装脚本 URL
第六步：验证自动安装、Gateway、聊天
第七步：再逐步迁移内部历史命名和目录
```

这样可以最快让桌面端真正“安装 QiQiClaw”，同时最大程度避免破坏当前已经能运行的桌面端。

## 17. 需要准备或确认的信息

```text
GitHub 用户/组织：xzly111
仓库名：qiqiclaw
默认分支：main
QiQiClaw CLI 包名：qiqiclaw
Python 最低版本：以 pyproject.toml 为准
是否继续保留兼容入口：第一阶段建议是
gateway 默认端口：以项目配置为准
dashboard 默认端口：以项目配置为准
```

## 18. Windows 原生支持说明

QiQiClaw 的目标是支持 Windows 原生运行。Windows 场景使用 PowerShell 安装脚本 `scripts/install.ps1`，并通过 Python 虚拟环境和用户级依赖完成安装。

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

## 19. 配置和安全说明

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

安全要求：

- 不要提交真实 API Key、Token、Cookie 或密码。
- `.env.example` 只保留空值或示例字段。
- 用户私有配置应保存在本机用户配置目录。
- GitHub 仓库中只保留源码、示例配置和安装脚本。

## 20. 最终判断

本仓库应作为 QiQiClaw 桌面端自动安装源使用。最关键的三件事是：

```text
1. scripts/install.sh
2. scripts/install.ps1
3. qiqiclaw CLI 入口
```

只要这三件事稳定，桌面端就可以较低风险地从旧安装链路切换到 QiQiClaw 安装链路。

## License

MIT — see [LICENSE](LICENSE).
