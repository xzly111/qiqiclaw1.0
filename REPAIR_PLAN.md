# QiQi Claw 关键修复任务清单

## 报告分析总结

### 第一份报告（1221.txt）- 初始配置
- 显示了设置向导运行正常
- 配置了 DeepSeek API
- 显示 4/11 工具可用，7 个工具显示"缺失"

### 第二份报告（全功能自检）- 系统状态
- **18 项测试：16 通过，1 跳过，1 受限**
- **系统健康状态：正常 ✅**
- 所有核心功能正常工作

## 真正需要修复的关键问题

### ❌ 问题 1：pyproject.toml 中的命令入口点不匹配
**现状**：
- `pyproject.toml` 定义：`qiqiclaw = "qiqiclaw_cli.main:main"`
- 实际使用：`qiqiclaw` 命令
- **影响**：安装后命令名称不一致

**修复**：更新 `pyproject.toml` 中的入口点

### ❌ 问题 2：包名称不匹配
**现状**：
- `pyproject.toml` 中：`name = "qiqiclaw"`
- 应该是：`name = "qiqiclaw"`

**修复**：更新包名称

### ❌ 问题 3：配置路径常量需要支持 qiqiclaw
**现状**：
- `hermes_constants.py` 中硬编码 `~/.qiqiclaw`
- 实际使用 `~/.qiqiclaw`

**修复**：添加对 `QIQICLAW_HOME` 环境变量的支持，同时保持向后兼容

### ✅ 不需要修复的"问题"

以下不是损坏，只是**未配置的可选功能**：
1. Vision - 需要视觉模型 API（模型限制）
2. MoA - 需要 OPENROUTER_API_KEY
3. Web Search - 需要 EXA_API_KEY 等
4. Browser - 需要 npm 包
5. Image Gen - 需要 FAL_KEY
6. RL Training - 需要 TINKER_API_KEY
7. Skills Hub - 需要 GITHUB_TOKEN

**建议**：创建配置指南文档，不需要修改代码

## 修复计划

### 阶段 1：修复关键配置（必须）
1. ✅ 更新 `pyproject.toml` - 命令入口点和包名
2. ✅ 更新 `hermes_constants.py` - 支持 QIQICLAW_HOME
3. ✅ 创建 `qiqiclaw` 启动脚本
4. ✅ 运行测试验证

### 阶段 2：优化用户体验（推荐）
1. ✅ 创建详细的 API 密钥配置指南
2. ✅ 优化 `.env.example` 添加中文注释
3. ✅ 更新 README_CN.md
4. ✅ 创建迁移指南（从 qiqiclaw 到 qiqiclaw）

### 阶段 3：文档更新（可选）
1. 更新帮助文本中的品牌引用
2. 更新错误消息
3. 汉化配置向导

## 修复后的验证步骤

每个阶段完成后：
1. 运行 `python -m pytest tests/ -q` 验证测试通过
2. 测试命令行：`qiqiclaw --help`
3. 测试配置：`qiqiclaw config`
4. 提交 Git 检查点

## 预期结果

修复后：
- ✅ `qiqiclaw` 命令正常工作
- ✅ 配置路径使用 `~/.qiqiclaw/`
- ✅ 所有核心功能继续正常
- ✅ 用户有清晰的配置指南
- ⚠️ 内部代码仍可能包含 qiqiclaw 引用（不影响功能）
