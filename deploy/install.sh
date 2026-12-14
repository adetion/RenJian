#!/usr/bin/env bash
# =============================================================================
# 《人间》生产环境一键安装脚本
# -----------------------------------------------------------------------------
# 目标环境：Alibaba Cloud Linux 4（OpenAnolis Edition，RHEL9 兼容）
#   - Python 3.11.6
#   - PostgreSQL 18（PGDG 源安装 postgresql18-server；失败则提示改用云 RDS）
#   - Nginx + systemd + Uvicorn（后端纯 Python，前端静态 PWA）
#
# 特性：
#   - 幂等：可重复执行，不会破坏已有数据/配置/密钥
#   - 严格：set -euo pipefail，任一步失败立即停止并给出可操作提示
#   - 不写真实密钥：.env 只生成占位与随机值，密钥需人工填写
#
# 用法：
#   sudo bash deploy/install.sh                # 完整安装
#   sudo bash deploy/install.sh --skip-db      # 跳过 PostgreSQL（用云 RDS 时）
#   sudo bash deploy/install.sh --skip-nginx   # 跳过 Nginx（前面已有负载均衡时）
#   sudo bash deploy/install.sh --help
#
# =============================================================================
# 【已废弃 / DEPRECATED】本脚本是 PG18 + uvicorn 的旧蓝图，与现网不符。
# -----------------------------------------------------------------------------
# 现网（renjian.wop.cc / 39.105.141.12）实际为 MySQL 5.7 + gunicorn 3 workers，
# 部署走 scripts/deploy_prod.sh（rsync 代码 + systemctl restart），
# 服务与 Nginx 配置见 deploy/production/（gunicorn 127.0.0.1:8010，443 -> 8010）。
#
# 切勿在现网主机上直接跑本脚本：它会覆盖可用单元、把 nginx 指到 8000、安装 PG18。
# 本脚本仅供「从零重建 PG18 蓝图」的离线参考，不再维护。
# =============================================================================

set -euo pipefail

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
APP_DIR="/opt/jiazu"
CODE_DIR="${APP_DIR}/app"
VENV_DIR="${APP_DIR}/venv"
ENV_FILE="${APP_DIR}/.env"
APP_USER="jiazu"
APP_GROUP="jiazu"
DB_NAME="jiazu"
DB_USER="jiazu"
SERVICE_NAME="jiazu-api"
API_PORT="8000"

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

SKIP_DB=0
SKIP_NGINX=0

# ---------------------------------------------------------------------------
# 日志与工具
# ---------------------------------------------------------------------------
STEP=0
log()  { printf '\n[jiazu][%02d] %s\n' "${STEP}" "$*"; }
info() { printf '        %s\n' "$*"; }
warn() { printf '[jiazu][WARN] %s\n' "$*" >&2; }
die()  { printf '[jiazu][ERROR] %s\n' "$*" >&2; exit 1; }

have() { command -v "$1" >/dev/null 2>&1; }

rand_hex() {
  local bytes="${1:-32}"
  if have openssl; then
    openssl rand -hex "${bytes}"
  elif [ -r /dev/urandom ]; then
    # 退化为 od 读取（POSIX 环境可用）
    od -An -tx1 -N "$((bytes * 2))" /dev/urandom | tr -d ' \n'
  else
    die "无法生成随机串：缺少 openssl 且不可读 /dev/urandom"
  fi
}

# PostgreSQL 以 postgres 用户执行 SQL（兼容 runuser / su）
pg_sql() {
  local sql="$1"
  if have runuser; then
    runuser -u postgres -- "${PG_PSQL}" -v ON_ERROR_STOP=1 -tAc "${sql}"
  else
    su - postgres -c "$(printf '%q -v ON_ERROR_STOP=1 -tAc %q' "${PG_PSQL}" "${sql}")"
  fi
}

pg_sql_db() {
  local db="$1"; shift
  local sql="$1"
  if have runuser; then
    runuser -u postgres -- "${PG_PSQL}" -v ON_ERROR_STOP=1 -d "${db}" -tAc "${sql}"
  else
    su - postgres -c "$(printf '%q -v ON_ERROR_STOP=1 -d %q -tAc %q' "${PG_PSQL}" "${db}" "${sql}")"
  fi
}

usage() {
  sed -n '2,30p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  exit 0
}

# ---------------------------------------------------------------------------
# 参数
# ---------------------------------------------------------------------------
for arg in "$@"; do
  case "${arg}" in
    --skip-db)    SKIP_DB=1 ;;
    --skip-nginx) SKIP_NGINX=1 ;;
    -h|--help)    usage ;;
    *) die "未知参数：${arg}（可用：--skip-db / --skip-nginx / --help）" ;;
  esac
done

# ---------------------------------------------------------------------------
# 0. 前置检查
# ---------------------------------------------------------------------------
log "前置检查"
[ "${EUID}" -eq 0 ] || die "请用 root 执行：sudo bash deploy/install.sh"
[ -f "${SRC_DIR}/requirements.txt" ] || die "未找到 ${SRC_DIR}/requirements.txt，请在仓库根目录执行本脚本"
have dnf || die "本脚本面向 RHEL9 系（Alibaba Cloud Linux 4 / OpenAnolis），未找到 dnf"
if [ -r /etc/os-release ]; then
  # shellcheck disable=SC1091
  . /etc/os-release
  info "检测到系统：${PRETTY_NAME:-unknown}（ID=${ID:-?}）"
  case "${ID:-}${ID_LIKE:-}" in
    *anolis*|*alinux*|*rhel*|*centos*|*fedora*) : ;;
    *) warn "当前系统不在推荐列表（Anolis / Alibaba Cloud Linux 4），继续但可能有包名差异" ;;
  esac
fi
info "源码目录：${SRC_DIR}"
info "安装目录：${APP_DIR}"

# ---------------------------------------------------------------------------
# 1. 系统软件包（幂等：dnf install 已安装时直接返回）
# ---------------------------------------------------------------------------
STEP=$((STEP + 1)); log "安装系统软件包（python3.11 / nginx / git / 编译工具）"
PKGS=(python3.11 python3.11-devel nginx git gcc make tar curl)
dnf install -y "${PKGS[@]}" || die "dnf 安装失败。请检查网络/镜像源；也可手动执行：dnf install -y ${PKGS[*]}"
have python3.11 || die "python3.11 安装后仍不可用，请确认软件源是否提供 python3.11"
info "python3.11 版本：$(python3.11 -V 2>&1)"

# ---------------------------------------------------------------------------
# 2. PostgreSQL 18（优先 PGDG；失败给出云 RDS 提示）
# ---------------------------------------------------------------------------
STEP=$((STEP + 1))
PG_OK=0
PG_PSQL=""
if [ "${SKIP_DB}" -eq 1 ]; then
  log "跳过 PostgreSQL 安装（--skip-db）"
  warn "请确保已配置云数据库：编辑 ${ENV_FILE} 的 DATABASE_URL（postgresql+psycopg://...）"
else
  log "安装 PostgreSQL 18"
  if have psql && psql --version 2>/dev/null | grep -qE 'psql \(PostgreSQL\) 18\.'; then
    PG_PSQL="$(command -v psql)"
    info "已安装：$(psql --version)"
    PG_OK=1
  elif [ -x /usr/pgsql-18/bin/psql ]; then
    PG_PSQL="/usr/pgsql-18/bin/psql"
    info "已安装：$(${PG_PSQL} --version)"
    PG_OK=1
  else
    info "添加 PGDG 仓库（EL-9）"
    if dnf install -y "https://download.postgresql.org/pub/repos/yum/reporpms/EL-9-$(uname -m)/pgdg-redhat-repo-latest.noarch.rpm" \
       && { dnf -qy module disable postgresql || true; } \
       && dnf install -y postgresql18-server postgresql18; then
      PG_PSQL="/usr/pgsql-18/bin/psql"
      # 初始化数据目录（幂等）
      if [ ! -f /var/lib/pgsql/18/data/PG_VERSION ]; then
        info "初始化数据库集群：/usr/pgsql-18/bin/postgresql-18-setup initdb"
        /usr/pgsql-18/bin/postgresql-18-setup initdb || warn "initdb 失败，稍后将提示使用云数据库"
      fi
      systemctl enable --now postgresql-18 || warn "postgresql-18 启动失败"
      if systemctl is-active --quiet postgresql-18; then
        PG_OK=1
        info "PostgreSQL 18 运行中"
      fi
    fi
  fi

  if [ "${PG_OK}" -ne 1 ]; then
    warn "=================================================================="
    warn " PostgreSQL 18 安装/启动失败。"
    warn " 可选方案（二选一）："
    warn "   1) 按 PGDG 官方文档手动安装：https://www.postgresql.org/download/linux/redhat/"
    warn "   2) 使用阿里云 RDS for PostgreSQL 18（推荐生产）："
    warn "      在 RDS 控制台创建实例后，把连接串写入 ${ENV_FILE}："
    warn "      DATABASE_URL=postgresql+psycopg://<user>:<pass>@<rds-host>:5432/${DB_NAME}"
    warn "  RDS 还需在安全组放行本机出口，并执行 migrations/ 下的 SQL。"
    warn "=================================================================="
    PG_PSQL=""
  fi
fi

# ---------------------------------------------------------------------------
# 3. 系统用户与目录
# ---------------------------------------------------------------------------
STEP=$((STEP + 1)); log "创建系统用户与目录"
if ! getent group "${APP_GROUP}" >/dev/null 2>&1; then
  groupadd -r "${APP_GROUP}" || die "创建用户组 ${APP_GROUP} 失败"
  info "已创建用户组 ${APP_GROUP}"
fi
if ! id -u "${APP_USER}" >/dev/null 2>&1; then
  useradd -r -g "${APP_GROUP}" -m -d "${APP_DIR}" -s /sbin/nologin "${APP_USER}" \
    || die "创建用户 ${APP_USER} 失败"
  info "已创建系统用户 ${APP_USER}（属组 ${APP_GROUP}）"
else
  info "用户 ${APP_USER} 已存在"
fi
mkdir -p "${APP_DIR}" "${CODE_DIR}"
chown -R "${APP_USER}:${APP_GROUP}" "${APP_DIR}"
chmod 755 "${APP_DIR}"

# ---------------------------------------------------------------------------
# 4. 同步代码（保留 .env / venv / dev.db）
# ---------------------------------------------------------------------------
STEP=$((STEP + 1)); log "同步代码到 ${CODE_DIR}"
tar -C "${SRC_DIR}" \
    --exclude='./.git' \
    --exclude='./.venv' \
    --exclude='./dev.db' \
    --exclude='./.DS_Store' \
    --exclude='./__pycache__' \
    --exclude='*.pyc' \
    --exclude='./.pytest_cache' \
    -cf - . | tar -C "${CODE_DIR}" -xf -
chown -R "${APP_USER}:${APP_GROUP}" "${CODE_DIR}"
info "代码已同步（保留已有 .env 与 venv）"

# ---------------------------------------------------------------------------
# 5. 依赖与 .env
# ---------------------------------------------------------------------------
STEP=$((STEP + 1)); log "创建虚拟环境并安装生产依赖"
if [ ! -x "${VENV_DIR}/bin/python" ]; then
  python3.11 -m venv "${VENV_DIR}" || die "创建 venv 失败"
fi
"${VENV_DIR}/bin/python" -m pip install -U pip
if [ -f "${CODE_DIR}/requirements.txt" ]; then
  "${VENV_DIR}/bin/pip" install --no-cache-dir -r "${CODE_DIR}/requirements.txt" \
    || die "生产依赖安装失败（requirements.txt）。请检查网络与 pip 源"
else
  die "缺少 ${CODE_DIR}/requirements.txt"
fi
info "Python：$("${VENV_DIR}/bin/python" -V 2>&1)"

# 生成本机数据库密码（若 .env 已存在则复用；避免重复执行改密码）
DB_PASS=""
if [ -f "${ENV_FILE}" ]; then
  DB_PASS="$(sed -n 's|^DATABASE_URL=.*://[^:]*:\([^@]*\)@.*|\1|p' "${ENV_FILE}" | head -n1)"
fi
if [ -z "${DB_PASS}" ]; then
  DB_PASS="${JIAZU_DB_PASSWORD:-$(rand_hex 16)}"
fi
case "${DB_PASS}" in
  *[!A-Za-z0-9_-]*) warn ".env 中的数据库密码含 URL 特殊字符，可能需 URL 编码" ;;
esac

STEP=$((STEP + 1)); log "写入环境变量模板 ${ENV_FILE}"
if [ -f "${ENV_FILE}" ]; then
  info "已存在，不覆盖（如需修改请 sudo -u ${APP_USER} vi ${ENV_FILE}）"
else
  umask 077
  SECRET_KEY="$(rand_hex 32)"
  cat > "${ENV_FILE}" <<EOF
# ===== 《人间》生产环境变量（由 deploy/install.sh 生成）=====
# 注意：本文件含密钥，勿提交到仓库；权限应为 600 且属主 ${APP_USER}
APP_ENV=prod
SECRET_KEY=${SECRET_KEY}

# 数据库：本机 PG18（若改用云 RDS，请把 host/user/pass 替换为 RDS 信息）
DATABASE_URL=postgresql+psycopg://${DB_USER}:${DB_PASS}@127.0.0.1:5432/${DB_NAME}

# AI（deepseek-flash，OpenAI 兼容）。留空则自动进入 MOCK 模式
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-flash
MOCK_LLM=1

# Uvicorn 进程数（systemd 读取）
JIAZU_WORKERS=2

# 时间参数（docs/08-tech/16 §2；默认值即可，勿随意改）
LIFE_SPAN_GY=60
LIFE_TARGET_REAL_DAYS=90
SCENE_RATE_GD_PER_HOUR=1.0
BUBBLE_QUOTA_REAL_HOURS=6
EOF
  chown "${APP_USER}:${APP_GROUP}" "${ENV_FILE}"
  chmod 600 "${ENV_FILE}"
  info "已生成（含随机 SECRET_KEY 与数据库密码）"
fi

# ---------------------------------------------------------------------------
# 6. 建库建用户（幂等）
# ---------------------------------------------------------------------------
STEP=$((STEP + 1)); log "初始化数据库（库：${DB_NAME}，用户：${DB_USER}）"
if [ "${PG_OK}" -eq 1 ] && [ -n "${PG_PSQL}" ] && systemctl is-active --quiet postgresql-18; then
  if pg_sql "SELECT 1 FROM pg_roles WHERE rolname='${DB_USER}'" | grep -q 1; then
    info "用户 ${DB_USER} 已存在"
  else
    pg_sql "CREATE ROLE ${DB_USER} LOGIN PASSWORD '${DB_PASS}'" || die "创建数据库用户失败"
    info "已创建用户 ${DB_USER}"
  fi
  if pg_sql "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | grep -q 1; then
    info "数据库 ${DB_NAME} 已存在"
  else
    pg_sql "CREATE DATABASE ${DB_NAME} OWNER ${DB_USER}" || die "创建数据库失败"
    info "已创建数据库 ${DB_NAME}"
  fi
  # pgvector 可选：失败不阻断（P0 不依赖向量检索）
  if pg_sql_db "${DB_NAME}" "CREATE EXTENSION IF NOT EXISTS vector;" >/dev/null 2>&1; then
    info "pgvector 已就绪"
  else
    warn "pgvector 不可用（可选组件，不阻断；需要时安装 postgresql18-contrib 或 pgvector 扩展）"
  fi
else
  warn "跳过建库：PostgreSQL 未就绪（请使用云 RDS 后手动执行 apps/api/migrations/ 下 SQL）"
fi

# ---------------------------------------------------------------------------
# 7. systemd 服务
# ---------------------------------------------------------------------------
STEP=$((STEP + 1)); log "安装 systemd 服务 ${SERVICE_NAME}"
[ -f "${CODE_DIR}/deploy/systemd/jiazu-api.service" ] || die "缺少 deploy/systemd/jiazu-api.service"
install -m 0644 "${CODE_DIR}/deploy/systemd/jiazu-api.service" "/etc/systemd/system/${SERVICE_NAME}.service"
systemctl daemon-reload
systemctl enable "${SERVICE_NAME}" >/dev/null 2>&1 || warn "systemctl enable 失败（可稍后手动执行）"
systemctl restart "${SERVICE_NAME}" || warn "服务启动失败，请查看：journalctl -u ${SERVICE_NAME} -n 100 --no-pager"
info "服务状态：$(systemctl is-active "${SERVICE_NAME}" 2>/dev/null || true)"

# 健康检查（最多 20 秒；失败只警告，不阻断安装）
HEALTH_URL="http://127.0.0.1:${API_PORT}/healthz"
for _ in $(seq 1 20); do
  if have curl && curl -fsS --max-time 2 "${HEALTH_URL}" >/dev/null 2>&1; then
    info "健康检查通过：${HEALTH_URL}"
    break
  fi
  sleep 1
done
if ! have curl || ! curl -fsS --max-time 2 "${HEALTH_URL}" >/dev/null 2>&1; then
  warn "健康检查未通过：${HEALTH_URL}（若代码尚未实现 /healthz，属预期；实现后再验证）"
fi

# ---------------------------------------------------------------------------
# 8. Nginx
# ---------------------------------------------------------------------------
if [ "${SKIP_NGINX}" -eq 1 ]; then
  STEP=$((STEP + 1)); log "跳过 Nginx（--skip-nginx）"
else
  STEP=$((STEP + 1)); log "安装 Nginx 站点配置"
  [ -f "${CODE_DIR}/deploy/nginx/jiazu.conf" ] || die "缺少 deploy/nginx/jiazu.conf"
  install -m 0644 "${CODE_DIR}/deploy/nginx/jiazu.conf" /etc/nginx/conf.d/jiazu.conf
  # 让 nginx 用户可读静态资源
  chmod 755 "${APP_DIR}" "${CODE_DIR}"
  chmod -R a+rX "${CODE_DIR}/web" 2>/dev/null || true
  # SELinux（RHEL9 默认 enforcing）：静态目录与反代
  if have selinuxenabled && selinuxenabled; then
    chcon -R -t httpd_sys_content_t "${CODE_DIR}/web" 2>/dev/null || warn "SELinux 上下文设置失败"
    setsebool -P httpd_can_network_connect 1 2>/dev/null || warn "SELinux httpd_can_network_connect 设置失败"
    info "已处理 SELinux（静态目录 + 反代）"
  fi
  nginx -t || die "nginx 配置校验失败：请检查 /etc/nginx/conf.d/jiazu.conf"
  systemctl enable --now nginx >/dev/null 2>&1 || warn "nginx 启动失败"
  systemctl reload nginx 2>/dev/null || systemctl restart nginx 2>/dev/null || warn "nginx 重载失败"
  info "Nginx 状态：$(systemctl is-active nginx 2>/dev/null || true)"
  # 防火墙放行 80/443（存在 firewalld 时）
  if have firewall-cmd && firewall-cmd --state >/dev/null 2>&1; then
    firewall-cmd --permanent --add-service=http >/dev/null 2>&1 || true
    firewall-cmd --permanent --add-service=https >/dev/null 2>&1 || true
    firewall-cmd --reload >/dev/null 2>&1 || true
    info "已放行防火墙 http/https"
  fi
fi

# ---------------------------------------------------------------------------
# 9. 完成
# ---------------------------------------------------------------------------
cat <<EOF

===============================================================================
 安装完成（幂等，可重复执行）
-------------------------------------------------------------------------------
 代码目录    : ${CODE_DIR}
 虚拟环境    : ${VENV_DIR}  ($( "${VENV_DIR}/bin/python" -V 2>&1 ))
 环境变量    : ${ENV_FILE}  (600, 属主 ${APP_USER})
 服务        : systemctl status ${SERVICE_NAME}   |   journalctl -u ${SERVICE_NAME} -f
 静态站点    : /  (root: ${CODE_DIR}/web)
 API 反代     : /api/  ->  http://127.0.0.1:${API_PORT}/
 健康检查    : curl -fsS http://127.0.0.1:${API_PORT}/healthz
 指标        : curl -fsS http://127.0.0.1:${API_PORT}/metrics

 后续必做：
   1) sudo -u ${APP_USER} vi ${ENV_FILE}      # 填 DEEPSEEK_API_KEY（否则保持 MOCK_LLM=1）
   2) 若用云数据库：改 DATABASE_URL 为 RDS 连接串，再 systemctl restart ${SERVICE_NAME}
   3) 前端上线：把 web/ 构建产物（无构建，直接静态文件）放到 ${CODE_DIR}/web
   4) 备份：每日 pg_dump ${DB_NAME}（P1 起加 WAL 归档）

 安全提示：本脚本不会输出真实密钥；请勿把 ${ENV_FILE} 提交到仓库。
===============================================================================
EOF
