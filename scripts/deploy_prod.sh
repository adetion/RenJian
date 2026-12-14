#!/usr/bin/env bash
# 生产部署：固定 web 权限，避免 rsync 把 600 的 index.html 带上去导致 Nginx 403。
# 用法：DEPLOY_KEY=/tmp/jiazu_deploy_key ./scripts/deploy_prod.sh
set -euo pipefail
KEY="${DEPLOY_KEY:?set DEPLOY_KEY}"
HOST="${DEPLOY_HOST:-root@39.105.141.12}"
PORT="${DEPLOY_PORT:-2222}"
ROOT="${DEPLOY_ROOT:-/opt/jiazu/app}"
SSH=(ssh -i "$KEY" -p "$PORT" -o StrictHostKeyChecking=no "$HOST")
RSYNC=(rsync -az -e "ssh -i $KEY -p $PORT -o StrictHostKeyChecking=no")
./scripts/check_web_syntax.sh
"${RSYNC[@]}" apps/api/jiazu_api/ "$HOST:$ROOT/apps/api/jiazu_api/"
# kernel 被 gates/prompts/idfactory/honor 等 import（PYTHONPATH 指向 packages/kernel），
# 漏发会导致 kernel 改动永远上不了线；排除 __pycache__/tests 只发生产代码。
"${RSYNC[@]}" --exclude='__pycache__' --exclude='*.pyc' --exclude='tests/' packages/kernel/ "$HOST:$ROOT/packages/kernel/"
# 迁移 SQL（生产手动执行，但必须随发布同步到现网，否则 signoff 等路由缺表）。
"${RSYNC[@]}" apps/api/migrations/ "$HOST:$ROOT/apps/api/migrations/"
"${RSYNC[@]}" web/ "$HOST:$ROOT/web/"
"${RSYNC[@]}" scripts/ "$HOST:$ROOT/scripts/"
"${RSYNC[@]}" requirements.txt "$HOST:$ROOT/requirements.txt"
"${SSH[@]}" "chown -R jiazu:jiazu '$ROOT/apps/api/jiazu_api' '$ROOT/packages/kernel' '$ROOT/apps/api/migrations' '$ROOT/web' '$ROOT/scripts'; chmod -R a+rX '$ROOT/apps/api/jiazu_api' '$ROOT/packages/kernel' '$ROOT/web'; systemctl restart jiazu-api; sleep 12; systemctl is-active jiazu-api; curl -fsS https://renjian.wop.cc/healthz"
