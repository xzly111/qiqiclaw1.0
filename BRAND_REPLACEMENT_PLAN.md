# QiQi Claw 品牌替换修复计划

## 当前状态分析

根据自检报告：
- ✅ 系统功能正常（16/18 测试通过）
- ⚠️ 品牌替换不完整
- ⚠️ 部分可选功能未配置（非损坏）

## 品牌替换范围

### 1. 核心常量和路径（优先级：最高）
- [ ] `hermes_constants.py` - 所有函数和变量名
  - `get_qiqiclaw_home()` → `get_qiqiclaw_home()`
  - `QIQICLAW_HOME` → `QIQICLAW_HOME`
  - `~/.qiqiclaw` → `~/.qiqiclaw`
  - 1309 处引用需要更新

### 2. 命令行入口（优先级：最高）
- [ ] `qiqiclaw` 脚本 → `qiqiclaw` 脚本
- [ ] `hermes_cli/` 目录 → `qiqiclaw_cli/`
- [ ] 所有 CLI 命令引用

### 3. 配置文件（优先级：高）
- [ ] 配置路径从 `~/.qiqiclaw/` 改为 `~/.qiqiclaw/`
- [ ] 环境变量前缀更新
- [ ] 示例配置文件

### 4. 文档和注释（优先级：中）
- [ ] README.md
- [ ] 所有 .md 文档
- [ ] 代码注释中的品牌引用

### 5. 包名和模块（优先级：高）
- [ ] Python 包名
- [ ] 导入语句
- [ ] setup.py / pyproject.toml

## 修复策略

### 阶段 1：核心常量替换
1. 创建新的常量文件 `qiqiclaw_constants.py`
2. 逐步迁移所有引用
3. 保持向后兼容（临时）

### 阶段 2：CLI 和入口点
1. 重命名 CLI 目录
2. 更新所有命令引用
3. 测试命令行功能

### 阶段 3：配置和路径
1. 更新所有配置路径
2. 添加迁移脚本（从 ~/.qiqiclaw 到 ~/.qiqiclaw）
3. 测试配置加载

### 阶段 4：文档和清理
1. 更新所有文档
2. 清理临时兼容代码
3. 最终测试

## 风险控制

每个阶段完成后：
1. 运行完整测试套件
2. 验证核心功能
3. 提交 Git 检查点
4. 记录任何问题

## 不需要修复的"问题"

根据报告，以下不是损坏，只是未配置：
- Vision (需要视觉模型 API)
- MoA (需要 OPENROUTER_API_KEY)
- Web Search (需要 EXA/TAVILY API)
- Browser (需要 npm 包)
- Image Gen (需要 FAL_KEY)
- RL Training (需要 TINKER_API_KEY)
- Skills Hub (需要 GITHUB_TOKEN)

这些是**可选功能**，用户可以根据需要配置。
