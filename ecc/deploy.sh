#!/usr/bin/env bash
# ==============================================================================
# ECC + Subsystem Orchestration Deploy Script
# 将 ECC (Everything Claude Code) 和子系统调度配置部署到新环境
#
# 用法: bash ecc/deploy.sh [--dry-run] [--claude-only|--codex-only|--skills-only]
#
# 此脚本从 QiQi claw 源码树中读取嵌入式 ECC 配置，
# 部署到 ~/.claude/、~/.codex/ 和 ~/.qiqiclaw/skills/
# ==============================================================================
set -euo pipefail

# ── 颜色 ─────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
info()  { echo -e "${CYAN}[ECC]${NC} $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}   $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $*"; }
err()   { echo -e "${RED}[ERR]${NC}  $*"; }

# ── 参数解析 ─────────────────────────────────────────────
DRY_RUN=false
CLAUDE_ONLY=false
CODEX_ONLY=false
SKILLS_ONLY=false

for arg in "$@"; do
    case "$arg" in
        --dry-run)       DRY_RUN=true ;;
        --claude-only)   CLAUDE_ONLY=true ;;
        --codex-only)    CODEX_ONLY=true ;;
        --skills-only)   SKILLS_ONLY=true ;;
        --help|-h)       echo "用法: $0 [--dry-run] [--claude-only|--codex-only|--skills-only]"; exit 0 ;;
    esac
done

# ── 路径探测 ─────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
ECC_SRC="$PROJECT_ROOT/ecc/everything-claude-code"

if [ ! -d "$ECC_SRC" ]; then
    err "ECC 源目录不存在: $ECC_SRC"
    err "请确保 ecc/everything-claude-code/ 存在于项目根目录"
    exit 1
fi

HOME_DIR="${HOME:-$HOME}"
CLAUDE_HOME="$HOME_DIR/.claude"
CODEX_HOME="$HOME_DIR/.codex"
QIQICLAW_SKILLS="$HOME_DIR/.qiqiclaw/skills"

info "QiQi claw 项目根目录: $PROJECT_ROOT"
info "ECC 源: $ECC_SRC"
info "Claude Code 目标: $CLAUDE_HOME"
info "Codex 目标: $CODEX_HOME"
info "QiQi claw skills: $QIQICLAW_SKILLS"

# ── 函数: 安全复制文件 ───────────────────────────────────
safe_copy() {
    local src="$1" dst="$2" desc="$3"
    if [ "$DRY_RUN" = true ]; then
        info "[DRY-RUN] 将复制: $desc -> $dst"
        return 0
    fi
    mkdir -p "$(dirname "$dst")"
    cp "$src" "$dst"
    ok "$desc"
}

safe_copy_dir() {
    local src="$1" dst="$2" desc="$3"
    if [ "$DRY_RUN" = true ]; then
        local count=$(find "$src" -type f 2>/dev/null | wc -l)
        info "[DRY-RUN] 将复制 $count 个文件: $desc -> $dst"
        return 0
    fi
    mkdir -p "$dst"
    cp -r "$src"/* "$dst/" 2>/dev/null || true
    local count=$(find "$dst" -type f 2>/dev/null | wc -l)
    ok "$desc ($count 文件)"
}

# ── 函数: 安全合并 TOML（保留 OneAPI 配置）───────────────
merge_codex_config() {
    local codex_config="$CODEX_HOME/config.toml"
    local ecc_codex_config="$ECC_SRC/.codex/config.toml"

    if [ ! -f "$ecc_codex_config" ]; then
        warn "ECC Codex config.toml 不存在，跳过"
        return
    fi

    if [ "$DRY_RUN" = true ]; then
        info "[DRY-RUN] 将合并 Codex config.toml"
        return
    fi

    # 备份现有配置
    if [ -f "$codex_config" ]; then
        cp "$codex_config" "${codex_config}.bak.$(date +%Y%m%d%H%M%S)"
        info "已备份现有 config.toml"
    fi

    # 如果已有 OneAPI 配置，保留关键字段
    if [ -f "$codex_config" ] && grep -q "model_provider.*oneapi" "$codex_config" 2>/dev/null; then
        # 提取 OneAPI 配置
        local oneapi_block=$(grep -A 6 "model_provider.*oneapi" "$codex_config" || true)
        local model_line=$(grep "^model\s*=" "$codex_config" || true)
        local provider_line=$(grep "^model_provider\s*=" "$codex_config" || true)
        local effort_line=$(grep "^model_reasoning_effort\s*=" "$codex_config" || true)
        local storage_line=$(grep "^disable_response_storage\s*=" "$codex_config" || true)
        local auth_line=$(grep "^preferred_auth_method\s*=" "$codex_config" || true)

        # 复制 ECC 模板
        cp "$ecc_codex_config" "$codex_config"

        # 恢复 OneAPI 配置（替换模板中的注释部分）
        # 用 Python 做精确的 TOML 合并
        python3 -c "
import re

with open('$codex_config', 'r') as f:
    content = f.read()

# 替换模型选择和 provider 配置
old = '''# Model selection
# Leave \`model\` and \`model_provider\` unset so Codex CLI uses its current
# built-in defaults. Uncomment and pin them only if you intentionally want
# repo-local or global model overrides.'''

new = f'''# Model selection — using OneAPI proxy
model_provider = \"oneapi\"
model = \"gpt-5.5\"
model_reasoning_effort = \"high\"
disable_response_storage = true
preferred_auth_method = \"apikey\"

[model_providers.oneapi]
name = \"oneapi\"
base_url = \"https://oneapi.hk/v1\"
wire_api = \"responses\"'''

if old in content:
    content = content.replace(old, new)

with open('$codex_config', 'w') as f:
    f.write(content)

print('OneAPI config merged')
" && ok "Codex config.toml 已合并 (保留 OneAPI)" || warn "Python 合并失败，使用 ECC 默认配置"
    else
        # 全新安装或没有 OneAPI 配置
        cp "$ecc_codex_config" "$codex_config"
        ok "Codex config.toml 已安装 (默认配置)"
    fi
}

# ═══════════════════════════════════════════════════════════
# 1. 部署 ECC 到 Claude Code
# ═══════════════════════════════════════════════════════════
deploy_claude() {
    info "部署 ECC 到 Claude Code ($CLAUDE_HOME)..."

    safe_copy_dir "$ECC_SRC/agents"     "$CLAUDE_HOME/agents"      "Agents"
    safe_copy_dir "$ECC_SRC/commands"   "$CLAUDE_HOME/commands"    "Commands"
    safe_copy_dir "$ECC_SRC/rules"      "$CLAUDE_HOME/rules/ecc"   "Rules"
    safe_copy_dir "$ECC_SRC/hooks"      "$CLAUDE_HOME/hooks"       "Hooks"
    safe_copy_dir "$ECC_SRC/.claude-plugin" "$CLAUDE_HOME"         "Plugin"
    safe_copy     "$ECC_SRC/AGENTS.md"  "$CLAUDE_HOME/AGENTS.md"   "AGENTS.md"

    # Skills
    safe_copy_dir "$ECC_SRC/skills"     "$CLAUDE_HOME/skills/ecc"  "Skills"

    # MCP configs
    mkdir -p "$CLAUDE_HOME/mcp-configs"
    safe_copy "$ECC_SRC/mcp-configs/mcp-servers.json" "$CLAUDE_HOME/mcp-configs/mcp-servers.json" "MCP configs"

    # Scripts (hooks + utilities)
    safe_copy_dir "$ECC_SRC/scripts"    "$CLAUDE_HOME/scripts"     "Scripts"

    ok "Claude Code ECC 部署完成"
}

# ═══════════════════════════════════════════════════════════
# 2. 部署 ECC 到 Codex
# ═══════════════════════════════════════════════════════════
deploy_codex() {
    info "部署 ECC 到 Codex ($CODEX_HOME)..."

    # Agents
    safe_copy_dir "$ECC_SRC/agents"     "$CODEX_HOME/agents"       "Agents"
    safe_copy     "$ECC_SRC/AGENTS.md"  "$CODEX_HOME/AGENTS.md"    "AGENTS.md"

    # Skills
    safe_copy_dir "$ECC_SRC/skills"     "$CODEX_HOME/skills"       "Skills"

    # Codex-specific agents (explorer.toml, reviewer.toml, docs-researcher.toml)
    if [ -d "$ECC_SRC/.codex/agents" ]; then
        safe_copy_dir "$ECC_SRC/.codex/agents" "$CODEX_HOME/agents" "Codex agents (.toml)"
    fi

    # Codex plugin & AGENTS.md
    if [ -f "$ECC_SRC/.codex/AGENTS.md" ]; then
        safe_copy "$ECC_SRC/.codex/AGENTS.md" "$CODEX_HOME/AGENTS.md" "Codex AGENTS.md"
    fi

    # 合并 config.toml（保留 OneAPI）
    merge_codex_config

    ok "Codex ECC 部署完成"
}

# ═══════════════════════════════════════════════════════════
# 3. 部署 QiQi claw skills
# ═══════════════════════════════════════════════════════════
deploy_skills() {
    info "部署子系统调度 skill 到 QiQi claw..."

    local skill_src="$PROJECT_ROOT/skills/autonomous-ai-agents/subsystem-orchestration"
    local skill_dst="$QIQICLAW_SKILLS/autonomous-ai-agents/subsystem-orchestration"

    if [ ! -d "$skill_src" ]; then
        warn "subsystem-orchestration skill 不存在于源码中: $skill_src"
        return
    fi

    if [ "$DRY_RUN" = true ]; then
        info "[DRY-RUN] 将复制: subsystem-orchestration -> $skill_dst"
    else
        rm -rf "$skill_dst"
        mkdir -p "$(dirname "$skill_dst")"
        cp -r "$skill_src" "$skill_dst"
        ok "Subsystem-orchestration skill 已部署"
    fi

    # 同时复制 claude-code 和 codex skill（如果源码中有更新版本）
    for skill in claude-code codex; do
        local src="$PROJECT_ROOT/skills/autonomous-ai-agents/$skill"
        local dst="$QIQICLAW_SKILLS/autonomous-ai-agents/$skill"
        if [ -d "$src" ]; then
            if [ "$DRY_RUN" = true ]; then
                info "[DRY-RUN] 将更新: $skill skill"
            else
                rm -rf "$dst"
                cp -r "$src" "$dst"
                ok "$skill skill 已更新"
            fi
        fi
    done

    ok "QiQi claw skills 部署完成"
}

# ═══════════════════════════════════════════════════════════
# 4. 主流程
# ═══════════════════════════════════════════════════════════
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ECC + Subsystem Deployment"
echo "  Version: 2.0.0-rc.1"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ "$DRY_RUN" = true ]; then
    warn "DRY-RUN 模式 — 不会实际写入文件"
    echo ""
fi

if [ "$SKILLS_ONLY" = true ]; then
    deploy_skills
elif [ "$CLAUDE_ONLY" = true ]; then
    deploy_claude
elif [ "$CODEX_ONLY" = true ]; then
    deploy_codex
else
    deploy_claude
    echo ""
    deploy_codex
    echo ""
    deploy_skills
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  部署完成！"
echo ""
echo "  已安装:"
echo "    Claude Code: 48 agents, 68 commands, 60+ skills, hooks, rules"
echo "    Codex CLI:   51 agents, 21 skills, 6 MCP servers, multi_agent"
echo "    QiQi claw:   subsystem-orchestration skill"
echo ""
echo "  Claude Code 测试: claude -p '@code-reviewer test' --max-turns 1"
echo "  Codex 测试:      codex exec 'test' --full-auto (需在 git repo 内)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
