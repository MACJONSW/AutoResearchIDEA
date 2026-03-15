#!/usr/bin/env bash
# ResearchIDEA 一键启动脚本
# 用法: ./start.sh [--stop] [--status] [--docker]

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
DATA_DIR="$ROOT_DIR/data"
PG_DATA="$DATA_DIR/pg_data"
REDIS_DIR="$DATA_DIR/redis_data"
LOG_DIR="$DATA_DIR/logs"

PG_PORT=5432
REDIS_PORT=6379
BACKEND_PORT=8000
FRONTEND_PORT=3000

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

log()   { echo -e "${GREEN}[✓]${NC} $1"; }
warn()  { echo -e "${YELLOW}[!]${NC} $1"; }
err()   { echo -e "${RED}[✗]${NC} $1"; }
info()  { echo -e "${CYAN}[·]${NC} $1"; }

# ---------------------------------------------------------------------------
# 检查端口是否已占用
# ---------------------------------------------------------------------------
port_in_use() {
    lsof -i:"$1" -sTCP:LISTEN >/dev/null 2>&1
}

# ---------------------------------------------------------------------------
# 停止所有服务
# ---------------------------------------------------------------------------
stop_all() {
    info "正在停止所有服务..."

    # 后端
    if port_in_use $BACKEND_PORT; then
        lsof -ti:$BACKEND_PORT | xargs kill 2>/dev/null && log "后端已停止" || true
    else
        info "后端未运行"
    fi

    # 前端
    if port_in_use $FRONTEND_PORT; then
        lsof -ti:$FRONTEND_PORT | xargs kill 2>/dev/null && log "前端已停止" || true
    else
        info "前端未运行"
    fi

    # PostgreSQL
    if pg_ctl -D "$PG_DATA" status >/dev/null 2>&1; then
        pg_ctl -D "$PG_DATA" stop -m fast >/dev/null 2>&1 && log "PostgreSQL 已停止" || true
    else
        info "PostgreSQL 未运行"
    fi

    # Redis
    if port_in_use $REDIS_PORT; then
        redis-cli -p $REDIS_PORT shutdown 2>/dev/null && log "Redis 已停止" || true
    else
        info "Redis 未运行"
    fi

    log "所有服务已停止"
    exit 0
}

# ---------------------------------------------------------------------------
# 查看状态
# ---------------------------------------------------------------------------
show_status() {
    echo ""
    echo "  ResearchIDEA 服务状态"
    echo "  ────────────────────────────────"

    if pg_ctl -D "$PG_DATA" status >/dev/null 2>&1; then
        log "PostgreSQL        :$PG_PORT"
    else
        err "PostgreSQL        未运行"
    fi

    if port_in_use $REDIS_PORT; then
        log "Redis             :$REDIS_PORT"
    else
        err "Redis             未运行"
    fi

    if port_in_use $BACKEND_PORT; then
        log "Backend (FastAPI)  :$BACKEND_PORT"
    else
        err "Backend (FastAPI)  未运行"
    fi

    if port_in_use $FRONTEND_PORT; then
        log "Frontend (Next.js) :$FRONTEND_PORT"
    else
        err "Frontend (Next.js) 未运行"
    fi

    echo ""
    exit 0
}

# ---------------------------------------------------------------------------
# 参数解析
# ---------------------------------------------------------------------------
USE_DOCKER=false
for arg in "$@"; do
    case "$arg" in
        --stop)   stop_all ;;
        --status) show_status ;;
        --docker) USE_DOCKER=true ;;
        --help|-h)
            echo "用法: $0 [选项]"
            echo ""
            echo "选项:"
            echo "  --stop     停止所有服务"
            echo "  --status   查看服务状态"
            echo "  --docker   使用 Docker Compose 启动 PostgreSQL 和 Redis"
            echo "  --help     显示帮助"
            exit 0
            ;;
    esac
done

# ---------------------------------------------------------------------------
# 启动
# ---------------------------------------------------------------------------
echo ""
echo "  ╔═══════════════════════════════════════╗"
echo "  ║       ResearchIDEA 启动脚本           ║"
echo "  ╚═══════════════════════════════════════╝"
echo ""

mkdir -p "$LOG_DIR"

# ---- 1. PostgreSQL ----
if port_in_use $PG_PORT; then
    log "PostgreSQL 已在运行 (:$PG_PORT)"
else
    if [ "$USE_DOCKER" = true ]; then
        info "通过 Docker Compose 启动 PostgreSQL..."
        cd "$ROOT_DIR" && docker compose up -d postgres
        sleep 2
    else
        info "启动 PostgreSQL..."
        if [ ! -d "$PG_DATA" ]; then
            warn "数据目录不存在，正在初始化: $PG_DATA"
            mkdir -p "$PG_DATA"
            initdb -D "$PG_DATA" >/dev/null 2>&1
        fi
        pg_ctl -D "$PG_DATA" -l "$PG_DATA/logfile" -o "-p $PG_PORT" start >/dev/null 2>&1
        sleep 1
    fi

    if port_in_use $PG_PORT; then
        log "PostgreSQL 启动成功 (:$PG_PORT)"
    else
        err "PostgreSQL 启动失败，请检查 $PG_DATA/logfile"
        exit 1
    fi
fi

# 确保数据库存在
if ! psql -p $PG_PORT -lqt 2>/dev/null | grep -qw research_idea; then
    info "创建数据库 research_idea..."
    createdb -p $PG_PORT research_idea 2>/dev/null || true
    log "数据库 research_idea 已创建"
fi

# 确保 pgvector 扩展
psql -p $PG_PORT -d research_idea -c "CREATE EXTENSION IF NOT EXISTS vector;" >/dev/null 2>&1 && \
    log "pgvector 扩展已就绪" || warn "pgvector 扩展创建失败（可能未安装）"

# ---- 2. Redis ----
if port_in_use $REDIS_PORT; then
    log "Redis 已在运行 (:$REDIS_PORT)"
else
    if [ "$USE_DOCKER" = true ]; then
        info "通过 Docker Compose 启动 Redis..."
        cd "$ROOT_DIR" && docker compose up -d redis
        sleep 1
    else
        info "启动 Redis..."
        mkdir -p "$REDIS_DIR"
        redis-server --daemonize yes --port $REDIS_PORT --dir "$REDIS_DIR" \
            --logfile "$LOG_DIR/redis.log" >/dev/null 2>&1
    fi

    if port_in_use $REDIS_PORT; then
        log "Redis 启动成功 (:$REDIS_PORT)"
    else
        err "Redis 启动失败，请检查 $LOG_DIR/redis.log"
        exit 1
    fi
fi

# ---- 3. 数据库迁移 ----
info "检查数据库迁移..."
cd "$BACKEND_DIR"
source .venv/bin/activate 2>/dev/null || {
    err "后端虚拟环境不存在，请先运行: cd backend && uv sync"
    exit 1
}
alembic upgrade head >/dev/null 2>&1 && log "数据库迁移完成" || warn "迁移可能有问题，请手动检查"

# ---- 4. 后端 ----
if port_in_use $BACKEND_PORT; then
    log "后端已在运行 (:$BACKEND_PORT)"
else
    info "启动后端 (FastAPI)..."
    cd "$BACKEND_DIR"
    nohup uvicorn app.main:app --port $BACKEND_PORT \
        > "$LOG_DIR/backend.log" 2>&1 &
    BACKEND_PID=$!

    # 等待后端就绪
    for i in $(seq 1 15); do
        if port_in_use $BACKEND_PORT; then
            break
        fi
        sleep 1
    done

    if port_in_use $BACKEND_PORT; then
        log "后端启动成功 (:$BACKEND_PORT) PID=$BACKEND_PID"
    else
        err "后端启动失败，请检查 $LOG_DIR/backend.log"
        cat "$LOG_DIR/backend.log" | tail -10
        exit 1
    fi
fi

# ---- 5. 前端 ----
if port_in_use $FRONTEND_PORT; then
    log "前端已在运行 (:$FRONTEND_PORT)"
else
    info "启动前端 (Next.js)..."
    cd "$FRONTEND_DIR"
    nohup npm run dev > "$LOG_DIR/frontend.log" 2>&1 &
    FRONTEND_PID=$!

    for i in $(seq 1 20); do
        if port_in_use $FRONTEND_PORT; then
            break
        fi
        sleep 1
    done

    if port_in_use $FRONTEND_PORT; then
        log "前端启动成功 (:$FRONTEND_PORT) PID=$FRONTEND_PID"
    else
        err "前端启动超时，请检查 $LOG_DIR/frontend.log"
        exit 1
    fi
fi

# ---- 6. 健康检查 ----
echo ""
info "运行健康检查..."
HEALTH=$(curl -s http://localhost:$BACKEND_PORT/api/health 2>/dev/null || echo "failed")
if echo "$HEALTH" | grep -q '"ok"'; then
    log "后端健康检查通过"
else
    warn "后端健康检查未通过: $HEALTH"
fi

# ---- 完成 ----
echo ""
echo "  ╔═══════════════════════════════════════╗"
echo "  ║         所有服务已启动                 ║"
echo "  ╠═══════════════════════════════════════╣"
echo "  ║  前端:  http://localhost:$FRONTEND_PORT          ║"
echo "  ║  后端:  http://localhost:$BACKEND_PORT          ║"
echo "  ║  API:   http://localhost:$BACKEND_PORT/docs     ║"
echo "  ╠═══════════════════════════════════════╣"
echo "  ║  停止:  ./start.sh --stop             ║"
echo "  ║  状态:  ./start.sh --status           ║"
echo "  ║  日志:  data/logs/                    ║"
echo "  ╚═══════════════════════════════════════╝"
echo ""
