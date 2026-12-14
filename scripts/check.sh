#!/usr/bin/env bash
# =============================================================================
# 《人间》本地检查脚本（提交前必跑）
# -----------------------------------------------------------------------------
# 依次执行（任一失败不中断，最后汇总退出码）：
#   1. ruff check packages apps        （未安装 ruff 则跳过并警告）
#   2. python -m pytest -q             （按 pyproject 的 testpaths）
#   3. node --check web/app.js         （文件存在且有 node 时；前端语法门禁）
#
# 用法：
#   ./scripts/check.sh            # 全部
#   ./scripts/check.sh --lint     # 只跑 ruff
#   ./scripts/check.sh --test     # 只跑 pytest
#   ./scripts/check.sh --web      # 只跑前端语法检查
# =============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

RUN_LINT=1
RUN_TEST=1
RUN_WEB=1

log()  { printf '\n[check] %s\n' "$*"; }
info() { printf '        %s\n' "$*"; }
warn() { printf '[check][WARN] %s\n' "$*" >&2; }

have() { command -v "$1" >/dev/null 2>&1; }

usage() {
  sed -n '2,17p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  exit 0
}

if [ "$#" -gt 0 ]; then
  RUN_LINT=0; RUN_TEST=0; RUN_WEB=0
  for arg in "$@"; do
    case "${arg}" in
      --lint) RUN_LINT=1 ;;
      --test) RUN_TEST=1 ;;
      --web)  RUN_WEB=1 ;;
      -h|--help) usage ;;
      *) warn "未知参数：${arg}（已忽略）" ;;
    esac
  done
fi

# ---------------------------------------------------------------------------
# 选择 Python：优先仓库 .venv（与 dev.sh 一致），其次 python3.11 / python3
# ---------------------------------------------------------------------------
PY=""
for cand in "${ROOT_DIR}/.venv/bin/python" python3.11 python3; do
  if [ -x "${cand}" ] || have "${cand}"; then
    PY="${cand}"
    break
  fi
done
[ -n "${PY}" ] || { warn "未找到 Python，跳过 Python 检查"; exit 1; }
info "Python：$("${PY}" -c 'import sys; print(sys.executable, "%d.%d" % sys.version_info[:2])' 2>/dev/null || echo "${PY}")"

FAILED=()
pass_note() { printf '        ✓ %s\n' "$*"; }
fail_note() { printf '        ✗ %s\n' "$*" >&2; FAILED+=("$*"); }

# ---------------------------------------------------------------------------
# 1. ruff
# ---------------------------------------------------------------------------
if [ "${RUN_LINT}" -eq 1 ]; then
  log "ruff check packages apps"
  if "${PY}" -m ruff --version >/dev/null 2>&1; then
    if "${PY}" -m ruff check packages apps; then
      pass_note "ruff 通过"
    else
      fail_note "ruff 未通过（运行 '${PY} -m ruff check --fix packages apps' 可自动修复部分问题）"
    fi
  elif have ruff; then
    if ruff check packages apps; then pass_note "ruff 通过"; else fail_note "ruff 未通过"; fi
  else
    warn "未安装 ruff（pip install ruff），跳过静态检查"
  fi
fi

# ---------------------------------------------------------------------------
# 2. pytest
# ---------------------------------------------------------------------------
if [ "${RUN_TEST}" -eq 1 ]; then
  log "pytest -q"
  if [ -d packages/kernel/tests ] || [ -d apps/api/tests ]; then
    if "${PY}" -m pytest -q; then
      pass_note "pytest 通过"
    else
      fail_note "pytest 未通过（加 -x 可定位首个失败）"
    fi
  else
    warn "尚未有测试目录（packages/kernel/tests、apps/api/tests），跳过 pytest"
  fi
fi

# ---------------------------------------------------------------------------
# 3. 前端语法（无构建步骤，用 node --check 做最低限度门禁）
# ---------------------------------------------------------------------------
if [ "${RUN_WEB}" -eq 1 ]; then
  log "前端语法检查（node --check）"
  if [ ! -f web/app.js ]; then
    warn "web/app.js 不存在，跳过"
  elif ! have node; then
    warn "未找到 node，跳过前端语法检查（CI 上必须安装 Node 22）"
  else
    if node --check web/app.js; then
      pass_note "web/app.js 语法通过"
    else
      fail_note "web/app.js 语法错误"
    fi
    if [ -f web/sw.js ]; then
      if node --check web/sw.js; then pass_note "web/sw.js 语法通过"; else fail_note "web/sw.js 语法错误"; fi
    fi
  fi
fi

# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
printf '\n────────────────────────────────────────────────────────\n'
if [ "${#FAILED[@]}" -eq 0 ]; then
  printf '[check] 全部通过 ✓\n'
  exit 0
fi
printf '[check] 失败 %d 项：\n' "${#FAILED[@]}"
for f in "${FAILED[@]}"; do printf '  - %s\n' "${f}"; done
exit 1

# PG18 DDL 静态校验（需要 sqlglot；无则跳过）
if [ -x ".venv/bin/python" ]; then
  MOCK_LLM=1 .venv/bin/python scripts/check_pg_ddl.py || exit 1
fi
