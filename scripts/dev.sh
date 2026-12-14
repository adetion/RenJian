#!/usr/bin/env bash
# =============================================================================
# 《人间》本地一键开发脚本
# -----------------------------------------------------------------------------
# 做四件事：
#   1. 准备 .env（若不存在则从 .env.example 复制；无 key 时强制 MOCK_LLM=1）
#   2. 准备 Python 虚拟环境（优先 python3.11，其次 python3 —— macOS 本地常见 3.8）
#   3. 安装开发依赖（可用 --no-install 跳过）
#   4. 启动 API（uvicorn --reload）+ 静态前端预览（可选）
#
# 用法：
#   ./scripts/dev.sh                 # MOCK 模式，API :8000 + 静态预览 :5173
#   ./scripts/dev.sh --real          # 真实 LLM（需 .env 内 DEEPSEEK_API_KEY）
#   ./scripts/dev.sh --no-web        # 只起 API
#   ./scripts/dev.sh --no-install    # 跳过依赖安装（离线条目，复用已有 .venv）
#   ./scripts/dev.sh --port 8010 --web-port 5180
#
# 说明：生产环境 Python 3.11.6；本地 macOS 允许 3.8（仅测试用，见 README-DEV.md）。
# =============================================================================

set -euo pipefail

# ---------------------------------------------------------------------------
# 路径与默认值
# ---------------------------------------------------------------------------
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

API_HOST="${API_HOST:-127.0.0.1}"
API_PORT="${API_PORT:-8000}"
WEB_PORT="${WEB_PORT:-5173}"
RUN_WEB=1
DO_INSTALL=1
USE_REAL=0

# ---------------------------------------------------------------------------
# 日志
# ---------------------------------------------------------------------------
log()  { printf '\n[dev] %s\n' "$*"; }
info() { printf '      %s\n' "$*"; }
warn() { printf '[dev][WARN] %s\n' "$*" >&2; }
die()  { printf '[dev][ERROR] %s\n' "$*" >&2; exit 1; }

have() { command -v "$1" >/dev/null 2>&1; }

usage() {
  sed -n '2,25p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  exit 0
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --no-web)     RUN_WEB=0 ;;
    --no-install) DO_INSTALL=0 ;;
    --real)       USE_REAL=1 ;;
    --mock)       USE_REAL=0 ;;
    -h|--help)    usage ;;
    --port)       [ "$#" -ge 2 ] || die "--port 需要一个端口号"; API_PORT="$2"; shift ;;
    --web-port)   [ "$#" -ge 2 ] || die "--web-port 需要一个端口号"; WEB_PORT="$2"; shift ;;
    --port=*)     API_PORT="${1#*=}" ;;
    --web-port=*) WEB_PORT="${1#*=}" ;;
    *) die "未知参数：$1（用 --help 查看）" ;;
  esac
  shift
done

case "${API_PORT}" in (*[!0-9]*) die "API 端口非法：${API_PORT}" ;; esac
case "${WEB_PORT}" in (*[!0-9]*) die "前端端口非法：${WEB_PORT}" ;; esac

# ---------------------------------------------------------------------------
# 1. 选择 Python：优先 3.11，其次 python3（本地 3.8 亦可，仅测试）
# ---------------------------------------------------------------------------
log "选择 Python 解释器"
PY_BIN=""
for cand in python3.11 python3.12 python3; do
  if have "${cand}"; then PY_BIN="$(command -v "${cand}")"; break; fi
done
[ -n "${PY_BIN}" ] || die "未找到 Python（需要 python3.11，或至少 python3.8）"

PY_VER="$("${PY_BIN}" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
info "使用 ${PY_BIN}（Python ${PY_VER}）"
case "${PY_VER}" in
  3.11|3.12|3.13) : ;;
  3.8|3.9|3.10)
    warn "本机 Python ${PY_VER} < 3.11：仅用于本地测试；生产为 3.11.6。"
    warn "请勿使用 3.12+ 语法；代码须兼容 3.11（见 docs/16 §6）。"
    ;;
  *) die "Python 版本过低：${PY_VER}（最低 3.8，推荐 3.11）" ;;
esac

# ---------------------------------------------------------------------------
# 2. .env
# ---------------------------------------------------------------------------
log "准备环境变量 .env"
if [ ! -f .env ]; then
  [ -f .env.example ] || die "缺少 .env.example"
  cp .env.example .env
  info "已从 .env.example 创建 .env"
else
  info ".env 已存在，保持不变"
fi

# 无 key 时强制 MOCK（不修改 .env，仅本次进程环境生效）
if [ "${USE_REAL}" -eq 1 ]; then
  if grep -qE '^DEEPSEEK_API_KEY=.+$' .env; then
    info "真实 LLM 模式（来自 .env 的 DEEPSEEK_API_KEY）"
    export MOCK_LLM=0
  else
    warn "请求 --real 但 .env 未配置 DEEPSEEK_API_KEY，回退 MOCK 模式"
    export MOCK_LLM=1
  fi
else
  export MOCK_LLM=1
  info "MOCK 模式（模板叙事，不产生费用、可离线）"
fi

# ---------------------------------------------------------------------------
# 3. 虚拟环境与依赖
# ---------------------------------------------------------------------------
VENV_DIR="${ROOT_DIR}/.venv"
log "准备虚拟环境 .venv"
if [ -x "${VENV_DIR}/bin/python" ]; then
  VENV_PY_VER="$("${VENV_DIR}/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo "?")"
  if [ "${VENV_PY_VER}" != "${PY_VER}" ]; then
    warn ".venv 为 Python ${VENV_PY_VER}，与当前 ${PY_VER} 不一致；沿用现有 .venv"
  fi
  info "复用 ${VENV_DIR}"
else
  "${PY_BIN}" -m venv "${VENV_DIR}" || die "创建 venv 失败（Debian/Ubuntu 需 python3-venv）"
  info "已创建 ${VENV_DIR}"
fi
PY="${VENV_DIR}/bin/python"

if [ "${DO_INSTALL}" -eq 1 ]; then
  log "安装开发依赖（requirements-dev.txt）"
  "${PY}" -m pip install -U pip >/dev/null 2>&1 || warn "pip 升级失败，继续"
  if ! "${PY}" -m pip install -r requirements-dev.txt; then
    warn "依赖安装失败（常见于 Python 3.8 与最新 fastapi/uvicorn 的兼容性）。"
    warn "若当前 .venv 已能 import fastapi/pydantic，可继续启动；也可用 --no-install 跳过。"
    if ! "${PY}" -c 'import fastapi, pydantic, uvicorn' >/dev/null 2>&1; then
      die "缺少核心依赖且无法安装：请手动 pip install -r requirements-dev.txt 后重试"
    fi
  fi
else
  info "跳过依赖安装（--no-install）"
fi

# ---------------------------------------------------------------------------
# 4. 启动
# ---------------------------------------------------------------------------
API_PID=""
WEB_PID=""
cleanup() {
  printf '\n[dev] 正在停止本地服务...\n'
  if [ -n "${API_PID}" ]; then kill "${API_PID}" 2>/dev/null || true; fi
  if [ -n "${WEB_PID}" ]; then kill "${WEB_PID}" 2>/dev/null || true; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# 4.1 静态前端预览（无构建步骤：直接 python -m http.server）
if [ "${RUN_WEB}" -eq 1 ]; then
  if [ -f web/index.html ]; then
    log "启动静态前端预览 http://${API_HOST}:${WEB_PORT}/  （目录 web/）"
    ( cd web && "${PY}" -m http.server "${WEB_PORT}" --bind "${API_HOST}" >/dev/null 2>&1 ) &
    WEB_PID=$!
  else
    warn "web/index.html 不存在，跳过静态预览"
  fi
fi

# 4.2 API（uvicorn --reload）
if [ -f apps/api/jiazu_api/main.py ]; then
  log "启动 API http://${API_HOST}:${API_PORT}/ （uvicorn --reload）"
  info "健康检查：http://${API_HOST}:${API_PORT}/healthz    指标：/metrics"
  PYTHONPATH="${ROOT_DIR}/packages/kernel:${ROOT_DIR}/apps/api" \
    "${PY}" -m uvicorn jiazu_api.main:app \
      --host "${API_HOST}" --port "${API_PORT}" --reload --reload-dir apps/api --reload-dir packages/kernel &
  API_PID=$!

  # 等健康检查就绪（最多 15 秒）；不阻断，仅提示
  for _ in $(seq 1 15); do
    if have curl && curl -fsS --max-time 1 "http://${API_HOST}:${API_PORT}/healthz" >/dev/null 2>&1; then
      info "API 已就绪"
      break
    fi
    sleep 1
  done
  if have curl && ! curl -fsS --max-time 1 "http://${API_HOST}:${API_PORT}/healthz" >/dev/null 2>&1; then
    warn "健康检查未通过：若 /healthz 尚未实现属预期；启动日志见上方"
  fi
else
  warn "apps/api/jiazu_api/main.py 尚未实现，跳过 API 启动（只起静态预览）"
fi

cat <<EOF

-------------------------------------------------------------------------------
 本地开发已启动
   API      : http://${API_HOST}:${API_PORT}/        (MOCK_LLM=${MOCK_LLM})
   前端预览 : $( [ "${RUN_WEB}" -eq 1 ] && echo "http://${API_HOST}:${WEB_PORT}/" || echo "未启动（--no-web）" )
   演示内核 : ${PY} scripts/run_demo.py --seed 42   （若脚本已存在）
   测试     : ./scripts/check.sh
 停止：Ctrl-C（会同时结束 API 与静态预览）
-------------------------------------------------------------------------------
EOF

# 前台等待：任一进程退出则整体退出
wait
