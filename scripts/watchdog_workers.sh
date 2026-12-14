#!/usr/bin/env bash
# 生产 worker 守护（systemd timer 兜底）：
# - 正常情况下由 Gunicorn 自动补回被杀的 worker；
# - 本脚本作为 systemd timer 的兜底，检查主进程子 worker 数。
#
# 期望 worker 数从服务 ExecStart 的 --workers 自动推导，gunicorn / uvicorn 通用，
# 避免旧版硬编码 3 个 gunicorn worker，装 uvicorn 单元时每 20 秒误判重启。
set -euo pipefail
SERVICE="${JIAZU_API_SERVICE:-jiazu-api}"

detect_expected() {
  local exec_line n
  exec_line="$(systemctl show -p ExecStart --value "$SERVICE" 2>/dev/null | head -n1 || true)"
  n="$(printf '%s' "$exec_line" | sed -nE 's/.*--workers[ =]+([0-9]+).*/\1/p' | head -n1)"
  if [ -n "$n" ]; then printf '%s' "$n"; return; fi
  printf '1'
}
EXPECTED="${JIAZU_WORKERS_EXPECTED:-$(detect_expected)}"

main="$(systemctl show -p MainPID --value "$SERVICE" 2>/dev/null || true)"
if [ -z "$main" ] || [ "$main" = "0" ]; then
  logger -t jiazu-watchdog "main pid missing; restarting $SERVICE"
  systemctl restart "$SERVICE"
  exit 0
fi

# 直接统计主进程的直接子进程（worker）数，gunicorn/uvicorn 通用，不再按命令行关键字猜。
count_workers() {
  pgrep -P "$main" 2>/dev/null | wc -l | tr -d ' '
}

workers="$(count_workers)"
if [ "$workers" -lt "$EXPECTED" ]; then
  sleep 3
  workers="$(count_workers)"
fi
if [ "$workers" -lt "$EXPECTED" ]; then
  logger -t jiazu-watchdog "workers=$workers expected=$EXPECTED; restarting $SERVICE"
  systemctl restart "$SERVICE"
fi
