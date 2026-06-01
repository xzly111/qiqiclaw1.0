#!/usr/bin/env bash
# ============================================================
# QiQi Claw 项目级配置部署脚本
# 用法: bash setup.sh
# 
# 功能:
#   1. 部署/重建项目 .qiqiclaw 配置目录
#   2. 确保所有工具配置就绪
#   3. 修复启动脚本路径
# 删除 ~/.qiqiclaw 后运行此脚本可恢复全部功能
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_CONFIG="$SCRIPT_DIR/.qiqiclaw"
HOME_CONFIG="$HOME/.qiqiclaw"

# 颜色
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[0;34m'; NC='\033[0m'
info()  { echo -e "${BLUE}[INFO]${NC}  $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
err()   { echo -e "${RED}[ERR]${NC}   $*"; }

echo ""
echo "============================================================"
echo "  QiQi Claw 项目级配置部署"
echo "  项目路径: $SCRIPT_DIR"
echo "  配置目录: $PROJECT_CONFIG"
echo "============================================================"
echo ""

# --------------- 1. 创建项目配置目录 ---------------
info "1/6  检查项目配置目录..."

mkdir -p "$PROJECT_CONFIG"/{memories,sessions,logs,cron,skills,sandboxes,audio_cache,checkpoints,platforms,images}

if [ -f "$PROJECT_CONFIG/config.yaml" ]; then
    ok "config.yaml 已存在"
else
    # 从 portable_config 复制
    if [ -f "$SCRIPT_DIR/portable_config/config.yaml" ]; then
        cp "$SCRIPT_DIR/portable_config/config.yaml" "$PROJECT_CONFIG/config.yaml"
        ok "config.yaml 从 portable_config 部署"
    else
        warn "config.yaml 不存在，请手动创建"
    fi
fi

# --------------- 2. 检查 .env ---------------
info "2/6  检查环境变量文件..."

ENV_NEEDS_EDIT=false

if [ ! -f "$PROJECT_CONFIG/.env" ]; then
    if [ -f "$SCRIPT_DIR/portable_config/.env" ]; then
        cp "$SCRIPT_DIR/portable_config/.env" "$PROJECT_CONFIG/.env"
        warn ".env 已从模板创建，请填入 API 密钥"
        ENV_NEEDS_EDIT=true
    else
        warn "缺少 .env 模板"
        ENV_NEEDS_EDIT=true
    fi
else
    # 检查是否仍为占位符
    if grep -q "你的DeepSeek_API密钥\|你的Deep" "$PROJECT_CONFIG/.env" 2>/dev/null; then
        warn ".env 仍为占位符，请编辑: $PROJECT_CONFIG/.env"
        ENV_NEEDS_EDIT=true
    else
        # 检查必要 key
        KEY_OK=true
        if grep -q "^DEEPSEEK_API_KEY=" "$PROJECT_CONFIG/.env" 2>/dev/null; then
            KEY_VAL=$(grep "^DEEPSEEK_API_KEY=" "$PROJECT_CONFIG/.env" | cut -d= -f2)
            if [ -z "$KEY_VAL" ] || [ "$KEY_VAL" = "***" ]; then
                warn "DEEPSEEK_API_KEY 未配置或为占位符"
                KEY_OK=false
            fi
        else
            warn "DEEPSEEK_API_KEY 缺失"
            KEY_OK=false
        fi
        if $KEY_OK; then
            ok ".env 配置完整"
        else
            ENV_NEEDS_EDIT=true
        fi
    fi
fi

# --------------- 2.5 部署技能和记忆 ---------------
info "2.5/5  部署技能和记忆..."

# 从 portable_config 复制技能
if [ -d "$SCRIPT_DIR/portable_config/skills" ]; then
    mkdir -p "$PROJECT_CONFIG/skills"
    rsync -a "$SCRIPT_DIR/portable_config/skills/" "$PROJECT_CONFIG/skills/" 2>/dev/null || \
        cp -r "$SCRIPT_DIR/portable_config/skills/"* "$PROJECT_CONFIG/skills/" 2>/dev/null || true
    SKILL_COUNT=$(ls "$PROJECT_CONFIG/skills/" 2>/dev/null | wc -l)
    ok "技能已部署: $SKILL_COUNT 个技能"
fi

# 复制记忆
if [ -d "$SCRIPT_DIR/portable_config/memories" ]; then
    mkdir -p "$PROJECT_CONFIG/memories"
    rsync -a "$SCRIPT_DIR/portable_config/memories/" "$PROJECT_CONFIG/memories/" 2>/dev/null || \
        cp -r "$SCRIPT_DIR/portable_config/memories/"* "$PROJECT_CONFIG/memories/" 2>/dev/null || true
    ok "记忆已部署"
fi

# 复制 SOUL.md
if [ -f "$SCRIPT_DIR/portable_config/SOUL.md" ] && [ ! -f "$PROJECT_CONFIG/SOUL.md" ]; then
    cp "$SCRIPT_DIR/portable_config/SOUL.md" "$PROJECT_CONFIG/SOUL.md"
    ok "SOUL.md 已部署"
fi

# --------------- 3. 部署启动脚本 ---------------
info "3/6  检查启动脚本..."

# 项目内 qiqiclaw 脚本
if [ -f "$SCRIPT_DIR/qiqiclaw" ] && [ -f "$SCRIPT_DIR/qiqiclaw.py" ]; then
    ok "项目启动脚本就绪"
else
    warn "启动脚本缺失，正在创建..."
    cat > "$SCRIPT_DIR/qiqiclaw" << 'BCSEOF'
#!/usr/bin/env bash
# ============================================================
# QiQi Claw CLI launcher — 项目级便携启动器
# 自动设置 QIQICLAW_HOME 指向项目内的 .qiqiclaw 目录
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_CONFIG="$SCRIPT_DIR/.qiqiclaw"

export QIQICLAW_HOME="$PROJECT_CONFIG"
cd "$SCRIPT_DIR"

VENV_DIR=""
for v in .venv venv; do
    if [ -f "$SCRIPT_DIR/$v/bin/activate" ]; then
        VENV_DIR="$SCRIPT_DIR/$v"
        break
    fi
done

if [ -n "$VENV_DIR" ]; then
    source "$VENV_DIR/bin/activate"
fi

exec python3 "$SCRIPT_DIR/qiqiclaw.py" "$@"
BCSEOF
    chmod +x "$SCRIPT_DIR/qiqiclaw"
    ok "项目启动脚本已创建"
fi

# Python 入口点
if [ ! -f "$SCRIPT_DIR/qiqiclaw.py" ]; then
    cat > "$SCRIPT_DIR/qiqiclaw.py" << 'PCEOF'
#!/usr/bin/env python3
"""QiQi Claw CLI launcher (Python entry point)."""
if __name__ == "__main__":
    from qiqiclaw_cli.main import main
    main()
PCEOF
    chmod +x "$SCRIPT_DIR/qiqiclaw.py"
    ok "qiqiclaw.py 已创建"
fi

# ~/bin/qiqiclaw 系统级启动器
BIN_DIR="$HOME/bin"
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/qiqiclaw" << 'BCEOF'
#!/bin/bash
# QiQi Claw — 项目级启动器（系统级快捷方式）
PROJECT_DIR="/home/szd20020329/qiqiclaw"
PROJECT_CONFIG="$PROJECT_DIR/.qiqiclaw"
export QIQICLAW_HOME="$PROJECT_CONFIG"
cd "$PROJECT_DIR"
VENV_DIR=""
for v in .venv venv; do
    if [ -f "$PROJECT_DIR/$v/bin/activate" ]; then
        VENV_DIR="$PROJECT_DIR/$v"
        break
    fi
done
if [ -n "$VENV_DIR" ]; then
    source "$VENV_DIR/bin/activate"
fi
exec python3 "$PROJECT_DIR/qiqiclaw.py" "$@"
BCEOF
chmod +x "$BIN_DIR/qiqiclaw"
ok "系统级启动器 ($BIN_DIR/qiqiclaw) 已部署"

# --------------- 4. 检查虚拟环境 ---------------
info "4/6  检查虚拟环境..."

VENV_ACTIVE=false
for v in .venv venv; do
    if [ -f "$SCRIPT_DIR/$v/bin/activate" ]; then
        VENV_ACTIVE=true
        ok "虚拟环境: $v"
        break
    fi
done

if ! $VENV_ACTIVE; then
    warn "未找到虚拟环境，请先创建:"
    echo "    cd $SCRIPT_DIR && python3 -m venv venv"
    echo "    source venv/bin/activate && pip install -e '.[voice,cli,pty,mcp]'"
fi

# --------------- 5. 验证 ---------------
info "5/6  检查配置完整性..."
info "6/6  验证配置..."

echo ""
echo "  config.yaml: $(wc -l < "$PROJECT_CONFIG/config.yaml" 2>/dev/null || echo 0) 行"
if [ -f "$PROJECT_CONFIG/.env" ]; then
    ENV_KEYS=$(grep -c "^[A-Z].*=" "$PROJECT_CONFIG/.env" 2>/dev/null || echo 0)
    echo "  .env: $ENV_KEYS 个配置项"
fi
echo "  启动脚本: $SCRIPT_DIR/qiqiclaw"
echo "  快捷方式: $(which qiqiclaw 2>/dev/null || echo '未在 PATH 中')"
echo ""

if $ENV_NEEDS_EDIT; then
    warn "⚠ 请编辑 $PROJECT_CONFIG/.env 填入真实的 API 密钥"
    echo "  然后运行: qiqiclaw doctor"
fi

echo ""
ok "部署完成！"
echo ""
echo "  启动: qiqiclaw"
echo "  诊断: qiqiclaw doctor"
echo "  微信网关: qiqiclaw gateway run"
echo "  配置路径: QIQICLAW_HOME=$PROJECT_CONFIG"
echo ""
echo "  提示: 你现在可以安全删除 ~/.qiqiclaw,"
echo "       运行 setup.sh 即可重建项目配置。"
echo ""
