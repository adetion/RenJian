#!/usr/bin/env bash
# 部署前检查前端 JS 语法；app.js 是 ES module，不能用普通 node --check。
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v node >/dev/null 2>&1; then
  echo "[skip] node not found; web syntax check skipped" >&2
  exit 0
fi
node --input-type=module --check < web/app.js
for f in web/guides.js web/ambient-webgl.js web/sw.js; do
  [ -f "$f" ] && node --check "$f"
done
echo "web syntax ok"
