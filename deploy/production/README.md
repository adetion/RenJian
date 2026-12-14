# 生产部署（实测形态）

> **【已废弃 / DEPRECATED】** 本 README 描述的是旧 PG18（Docker）+ Redis + Nginx 8090 的部署蓝图，与现网不符。
> 现网（renjian.wop.cc / 39.105.141.12）实际为 **MySQL 5.7 + gunicorn 3 workers（UvicornWorker，监听 127.0.0.1:8010）**，
> 发布走 `scripts/deploy_prod.sh`（rsync → 重启 → healthz）。系统单元见 `deploy/production/jiazu-api.service`。
> 下文仅供「从零重建 PG18 蓝图」的离线参考，勿在现网主机上照做。

2026-10-23 在 Alibaba Cloud Linux 4 / 4C14G 上实测通过；详见 `docs/08-tech/20-生产部署实录.md`。

组件：Python 3.11.6 venv、PostgreSQL 18.6（Docker `postgres:18-alpine`）、Redis、Nginx 8090、systemd。

```bash
# 1) 数据库（仅本机）
docker run -d --name jiazu-pg --restart unless-stopped \
  -e POSTGRES_DB=jiazu -e POSTGRES_USER=jiazu -e POSTGRES_PASSWORD=*** \
  -p 127.0.0.1:55432:5432 -v /opt/jiazu/pgdata:/var/lib/postgresql postgres:18-alpine
docker exec -i jiazu-pg psql -U jiazu -d jiazu -v ON_ERROR_STOP=1 < apps/api/migrations/001_init.sql

# 2) venv
python3.11 -m venv /opt/jiazu/venv
/opt/jiazu/venv/bin/pip install -r requirements.txt

# 3) systemd / nginx
cp deploy/production/jiazu-api.service /etc/systemd/system/
cp deploy/production/nginx-jiazu.conf /www/server/panel/vhost/nginx/jiazu.conf  # 宝塔
systemctl daemon-reload && systemctl enable --now jiazu-api
nginx -t && nginx -s reload
```

验证：`curl -s http://127.0.0.1:8090/healthz`、`python scripts/loadtest.py`、`python scripts/audit_uniqueness.py --backfill`。

## HTTPS（renjian.wop.cc）

```bash
# HTTP-01 challenge vhost（80）已存在；证书用 acme.sh webroot 签发：
/root/.acme.sh/acme.sh --issue -d renjian.wop.cc --webroot /opt/jiazu/acme \
  --server letsencrypt --accountemail admin@wop.cc
/root/.acme.sh/acme.sh --install-cert -d renjian.wop.cc --ecc \
  --key-file /opt/jiazu/cert/privkey.pem \
  --fullchain-file /opt/jiazu/cert/fullchain.pem \
  --reloadcmd "/www/server/nginx/sbin/nginx -s reload"
cp deploy/production/nginx-renjian-https.conf /www/server/panel/vhost/nginx/renjian.conf
nginx -t && nginx -s reload
```

## worker 守护

`uvicorn --workers 2` 的主进程不会自动补回被 SIGKILL 的 worker。生产启用：

```bash
cp deploy/production/jiazu-watchdog.service /etc/systemd/system/
cp deploy/production/jiazu-watchdog.timer /etc/systemd/system/
cp scripts/watchdog_workers.sh /opt/jiazu/app/scripts/
chmod +x /opt/jiazu/app/scripts/watchdog_workers.sh
systemctl daemon-reload
systemctl enable --now jiazu-watchdog.timer
```

日志：`journalctl -t jiazu-watchdog -n 20`。
