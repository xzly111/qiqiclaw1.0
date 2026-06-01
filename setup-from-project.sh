#!/usr/bin/env bash
# ============================================================
# QiQi claw 项目级配置 - 一键重配 / 新机部署脚本
#
# 用法:
#   bash setup-from-project.sh          # 交互式选择
#   bash setup-from-project.sh full     # 完整部署（含 venv + 依赖）
#   bash setup-from-project.sh config   # 仅复制配置
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_CONFIG="$SCRIPT_DIR/.qiqiclaw"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[0;34m'; NC='\033[0m'
info()  { echo -e "${BLUE}[INFO]${NC}  $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
err()   { echo -e "${RED}[ERR]${NC}   $*"; exit 1; }

echo ""
echo "============================================================"
echo "  QiQi claw 项目级配置工具"
echo "  项目路径: $SCRIPT_DIR"
echo "  配置目录: $PROJECT_CONFIG"
echo "============================================================"
echo ""

# ── 参数解析 ──────────────────────────────────────────────────
MODE="${1:-menu}"

case "$MODE" in
    menu)
        echo "请选择操作:"
        echo "  1) 完整部署 (创建 venv + 安装依赖 + 配置)"
        echo "  2) 仅复制配置 (从 ~/.qiqiclaw 迁移到项目目录)"
        echo "  3) 检查状态"
        echo "  4) 查看缺失工具清单"
        read -rp "请输入数字 [1-4]: " choice
        case "$choice" in
            1) MODE="full" ;;
            2) MODE="migrate" ;;
            3) MODE="status" ;;
            4) MODE="missing" ;;
            *) err "无效选择" ;;
        esac
        ;;
esac

# ── 功能: 状态检查 ────────────────────────────────────────────
if [ "$MODE" = "status" ]; then
    info "检查项目结构..."

    [ -d "$PROJECT_CONFIG" ] && ok "配置目录存在: $PROJECT_CONFIG" || warn "配置目录不存在"
    [ -f "$PROJECT_CONFIG/config.yaml" ] && ok "config.yaml 存在" || warn "config.yaml 缺失"
    [ -f "$PROJECT_CONFIG/.env" ] && ok ".env 存在" || warn ".env 缺失"

    # 虚拟环境
    for v in .venv venv; do
        if [ -f "$SCRIPT_DIR/$v/bin/python3" ]; then
            ok "虚拟环境: $SCRIPT_DIR/$v"
            break
        fi
    done

    # 启动脚本
    [ -f "$SCRIPT_DIR/qiqiclaw" ] && [ -x "$SCRIPT_DIR/qiqiclaw" ] && ok "qiqiclaw 启动器可执行" || warn "qiqiclaw 启动器缺失"
    [ -f "$SCRIPT_DIR/qiqiclaw" ] && [ -x "$SCRIPT_DIR/qiqiclaw" ] && ok "qiqiclaw 启动器可执行" || warn "qiqiclaw 启动器缺失"

    echo ""
    echo "测试启动 (dry-run):"
    if [ -f "$SCRIPT_DIR/.venv/bin/activate" ]; then
        source "$SCRIPT_DIR/.venv/bin/activate"
        QIQICLAW_HOME="$PROJECT_CONFIG" python3 -c "
from qiqiclaw_constants import get_qiqiclaw_home
print(f'  QIQICLAW_HOME = {get_qiqiclaw_home()}')
" 2>&1 || warn "导入测试失败 (可能需先 setup full)"
    fi

    echo ""
    echo "使用方式:"
    echo "  cd $SCRIPT_DIR && ./qiqiclaw       # 启动聊天"
    echo "  cd $SCRIPT_DIR && ./qiqiclaw doctor # 自检"
    echo "  cd $SCRIPT_DIR && ./qiqiclaw          # qiqiclaw 命令"
    exit 0
fi

# ── 功能: 查看缺失工具 ────────────────────────────────────────
if [ "$MODE" = "missing" ]; then
    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║  缺失工具修复清单                                       ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    echo "当前已配置: ✓ DeepSeek API (主模型)"
    echo "             ✓ 微信网关 (WeChat)"
    echo "             ✓ TTS (Edge, 免费)"
    echo "             ✓ STT (本地 Whisper)"
    echo "             ✓ 浏览器自动化 (本地)"
    echo ""

    # 检查 .env 中的缺失项
    ENV_FILE="$PROJECT_CONFIG/.env"

    check_key() {
        local key="$1" name="$2" guide="$3"
        if grep -q "^${key}=" "$ENV_FILE" 2>/dev/null && ! grep -q "在这里填入" "$ENV_FILE" 2>/dev/null; then
            ok "$name — 已配置 ✓"
        else
            warn "$name — 未配置 ✗"
            echo "     $guide"
        fi
    }

    check_key "TAVILY_API_KEY" "网页搜索 (Tavily)"   "注册: https://tavily.com → 免费拿 key"
    check_key "GITHUB_TOKEN"   "技能市场 (GitHub)"    "创建: https://github.com/settings/tokens → 无需权限"
    check_key "FAL_KEY"        "图片生成 (FAL.ai)"    "注册: https://fal.ai → 免费额度"
    check_key "OPENROUTER_API_KEY" "视觉分析 / MoA"   "注册: https://openrouter.ai/keys → 免费额度"

    echo ""
    echo "修复方法: 编辑 $ENV_FILE"
    echo "取消注释对应行，填入你的 key，保存后重启 qiqi 即可。"
    exit 0
fi

# ── 功能: 从 ~/.qiqiclaw 迁移配置 ──────────────────────────────
if [ "$MODE" = "migrate" ]; then
    info "从 ~/.qiqiclaw 迁移已有配置..."

    if [ ! -d "$HOME/.qiqiclaw" ]; then
        warn "~/.qiqiclaw 不存在，跳过迁移"
    else
        # 复制 config.yaml（如果项目目录没有的话）
        if [ -f "$HOME/.qiqiclaw/config.yaml" ] && [ ! -f "$PROJECT_CONFIG/config.yaml" ]; then
            cp "$HOME/.qiqiclaw/config.yaml" "$PROJECT_CONFIG/config.yaml"
            ok "config.yaml 已从 ~/.qiqiclaw 复制"
        fi

        # 复制 .env（如果项目目录没有的话）
        if [ -f "$HOME/.qiqiclaw/.env" ] && [ ! -f "$PROJECT_CONFIG/.env" ]; then
            cp "$HOME/.qiqiclaw/.env" "$PROJECT_CONFIG/.env"
            ok ".env 已从 ~/.qiqiclaw 复制"
        fi

        # 复制技能
        if [ -d "$HOME/.qiqiclaw/skills" ]; then
            mkdir -p "$PROJECT_CONFIG/skills"
            cp -r "$HOME/.qiqiclaw/skills/"* "$PROJECT_CONFIG/skills/" 2>/dev/null || true
            ok "技能已从 ~/.qiqiclaw 复制"
        fi

        # 复制 sessions/state.db（保留聊天历史）
        if [ -f "$HOME/.qiqiclaw/state.db" ]; then
            cp "$HOME/.qiqiclaw/state.db" "$PROJECT_CONFIG/state.db" 2>/dev/null || true
            ok "会话历史已迁移"
        fi
        if [ -d "$HOME/.qiqiclaw/sessions" ]; then
            cp -r "$HOME/.qiqiclaw/sessions/"* "$PROJECT_CONFIG/sessions/" 2>/dev/null || true
        fi

        # 复制其他数据
        for dir in memories logs cron cache/images checkpoints; do
            if [ -d "$HOME/.qiqiclaw/$dir" ]; then
                cp -r "$HOME/.qiqiclaw/$dir/"* "$PROJECT_CONFIG/$dir/" 2>/dev/null || true
            fi
        done

        ok "迁移完成！配置已复制到 $PROJECT_CONFIG"
    fi
    exit 0
fi

# ── 功能: 完整部署 ────────────────────────────────────────────
if [ "$MODE" = "full" ]; then
    echo "步骤 1/4: 检查系统依赖..."
    PYTHON=""
    for py in python3.11 python3.12 python3; do
        if command -v "$py" &>/dev/null; then
            PY_VER=$("$py" --version 2>&1 | grep -oP '\d+\.\d+')
            MAJOR="${PY_VER%.*}"; MINOR="${PY_VER#*.}"
            if [ "$MAJOR" -ge 3 ] && [ "$MINOR" -ge 11 ]; then
                PYTHON="$py"; break
            fi
        fi
    done
    [ -z "$PYTHON" ] && err "需要 Python >= 3.11"
    ok "Python: $($PYTHON --version)"

    echo ""
    echo "步骤 2/4: 创建虚拟环境..."
    VENV_DIR="$SCRIPT_DIR/.venv"
    if [ ! -d "$VENV_DIR" ]; then
        $PYTHON -m venv "$VENV_DIR"
        ok "虚拟环境已创建"
    else
        ok "虚拟环境已存在"
    fi
    source "$VENV_DIR/bin/activate"

    echo ""
    echo "步骤 3/4: 安装依赖..."
    pip install --upgrade pip -q
    pip install -e '.[voice,cli,pty,mcp]' -q 2>&1 | tail -1
    ok "依赖安装完成"

    echo ""
    echo "步骤 4/4: 确保项目配置就绪..."
    mkdir -p "$PROJECT_CONFIG"/{memories,sessions,logs,cron,skills,cache/images,checkpoints,sandboxes,platforms}

    # 如果已有 ~/.qiqiclaw，询问是否迁移
    if [ -d "$HOME/.qiqiclaw" ]; then
        echo ""
        echo "检测到 ~/.qiqiclaw 存在，是否迁移已有配置到项目目录？"
        echo "  [Y] 是 - 复制配置到项目目录（推荐）"
        echo "  [n] 否 - 保持当前项目配置不变"
        read -rp "迁移? [Y/n]: " migrate_ans
        case "$migrate_ans" in
            n|N|no) warn "跳过迁移" ;;
            *)
                # 迁移但不覆盖已有项目配置
                [ -f "$HOME/.qiqiclaw/config.yaml" ] && [ ! -f "$PROJECT_CONFIG/config.yaml" ] && \
                    cp "$HOME/.qiqiclaw/config.yaml" "$PROJECT_CONFIG/config.yaml" && ok "config.yaml 已迁移"
                [ -f "$HOME/.qiqiclaw/.env" ] && [ ! -f "$PROJECT_CONFIG/.env" ] && \
                    cp "$HOME/.qiqiclaw/.env" "$PROJECT_CONFIG/.env" && ok ".env 已迁移"
                [ -d "$HOME/.qiqiclaw/skills" ] && cp -r "$HOME/.qiqiclaw/skills/"* "$PROJECT_CONFIG/skills/" 2>/dev/null && ok "技能已迁移"
                [ -f "$HOME/.qiqiclaw/state.db" ] && cp "$HOME/.qiqiclaw/state.db" "$PROJECT_CONFIG/state.db" 2>/dev/null && ok "会话历史已迁移"
                ;;
        esac
    fi

    # 确保启动脚本可执行
    chmod +x "$SCRIPT_DIR/qiqiclaw" "$SCRIPT_DIR/qiqiclaw" 2>/dev/null || true

    echo ""
    echo "============================================================"
    echo -e "  ${GREEN}部署完成!${NC}"
    echo "============================================================"
    echo ""
    echo "  启动:"
    echo "    cd $SCRIPT_DIR"
    echo "    ./qiqiclaw"
    echo ""
    echo "  API 密钥 (如未配置):"
    echo "    nano $PROJECT_CONFIG/.env"
    echo ""
    echo "  验证:"
    echo "    cd $SCRIPT_DIR && ./qiqiclaw doctor"
    echo ""
    echo "  ⚠ 删除 ~/.qiqiclaw 前请确认项目配置已就绪"
    echo "    → 运行 ./qiqiclaw doctor 无报错即可安全删除"
    exit 0
fi
