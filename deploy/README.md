# deploy/ · 生产部署手册

> 目标环境：**Alibaba Cloud Linux 4（OpenAnolis Edition，RHEL9 兼容）**
> 形态：**Nginx 静态托管 `web/`（PWA）+ 反代 Uvicorn（FastAPI）+ systemd 托管 + PostgreSQL 18**
> 对应决策：`docs/08-tech/16 §1 D5–D8`、`docs/11-planning/14 ADR-034~037`。本目录只放"怎么装、怎么运维"，不放业务代码。

---

## 一、目录内容

| 文件 | 作用 |
|---|---|
| `install.sh` | 一键安装（幂等）：Python 3.11 / PostgreSQL 18 / Nginx / venv / `.env` / systemd / 站点配置 |
| `systemd/jiazu-api.service` | API 服务单元（Uvicorn 多 worker，读取 `/opt/jiazu/.env`） |
| `nginx/jiazu.conf` | 站点配置（静态 + `/api/` 反代 + **SSE 关闭缓冲** + 安全头） |
| `README.md` | 本文（运维手册） |

---

## 二、快速开始（5 分钟）

```bash
# 1. 拉代码到服务器（任意目录），以 root 执行
sudo bash deploy/install.sh

# 2. 填密钥（install.sh 已生成 .env 模板，只管密钥与数据库连接）
sudo -u jiazu vi /opt/jiazu/.env
#   DEEPSEEK_API_KEY=sk-...        # 不填则 MOCK_LLM=1（模板叙事，不产生费用）
#   DATABASE_URL=postgresql+psycopg://jiazu:<pass>@127.0.0.1:5432/jiazu

# 3. 重启并验证
sudo systemctl restart jiazu-api
curl -fsS http://127.0.0.1:8000/healthz
journalctl -u jiazu-api -n 50 --no-pager

# 4. 浏览器访问服务器公网 IP（80 端口）
#    静态站点：/
#    API：     /api/v1/...
```

参数：

| 参数 | 用途 |
|---|---|
| `--skip-db` | 使用云数据库 **RDS for PostgreSQL 18** 时跳过本机安装（之后改 `.env` 的 `DATABASE_URL`） |
| `--skip-nginx` | 前面已有负载均衡/WAF 时跳过 Nginx |
| `--help` | 查看说明 |

---

## 三、install.sh 做了什么（可重复执行）

| 步骤 | 动作 | 幂等保证 |
|---|---|---|
| 0 | 前置检查：root、Anolis/RHEL9、源码目录 | 不满足直接退出并提示 |
| 1 | `dnf install -y python3.11 python3.11-devel nginx git gcc make tar curl` | dnf 已安装即跳过 |
| 2 | PostgreSQL 18：**PGDG 源** → `postgresql18-server` → `initdb` → `systemctl enable --now postgresql-18` | 检测 `psql --version` 与 `PG_VERSION` 文件；失败给出 **RDS 提示** |
| 3 | 系统用户 `jiazu`、目录 `/opt/jiazu` | `id -u` 判断 |
| 4 | 同步代码到 `/opt/jiazu/app`（排除 `.git/.venv/dev.db`） | 覆盖同步，保留 `.env` 与 `venv` |
| 5 | `python3.11 -m venv` + `pip install -r requirements.txt`（**不装 dev 依赖**） | venv 存在则复用 |
| 6 | 生成 `/opt/jiazu/.env`（600，随机 `SECRET_KEY` 与数据库密码） | **已存在绝不覆盖** |
| 7 | 建角色 `jiazu`、建库 `jiazu`、`CREATE EXTENSION vector`（可选，失败不阻断） | `pg_roles`/`pg_database` 查询判断 |
| 8 | 安装 systemd unit、`daemon-reload`、`enable + restart`、健康检查（最多 20s） | `install -m 0644` + restart |
| 9 | 安装 Nginx 站点、SELinux 上下文、`nginx -t`、`reload`、放行防火墙 80/443 | `install` + `reload` |
| 10 | 打印后续必做项 | — |

> **幂等提醒**：重复执行不会改数据库密码、不会覆盖 `.env`、不会删数据。升级代码 = 重新执行一次 + `systemctl restart jiazu-api`。

---

## 四、PostgreSQL 18 说明（两种路径）

### 路径 A：本机安装（install.sh 默认）

```bash
# install.sh 内部等价于：
sudo dnf install -y https://download.postgresql.org/pub/repos/yum/reporpms/EL-9-$(uname -m)/pgdg-redhat-repo-latest.noarch.rpm
sudo dnf -qy module disable postgresql
sudo dnf install -y postgresql18-server postgresql18
sudo /usr/pgsql-18/bin/postgresql-18-setup initdb
sudo systemctl enable --now postgresql-18
sudo -u postgres psql -c "CREATE ROLE jiazu LOGIN PASSWORD '<pass>'"
sudo -u postgres psql -c "CREATE DATABASE jiazu OWNER jiazu"
su - postgres -c "psql -d jiazu -c 'CREATE EXTENSION IF NOT EXISTS vector;'"   # 可选
```

### 路径 B：云数据库 RDS for PostgreSQL 18（推荐生产）

1. 在阿里云 RDS 控制台创建 **PostgreSQL 18** 实例，记下内网/公网地址、账号密码；
2. 安全组放行本机出口与该端口（5432）；
3. 改 `/opt/jiazu/.env`：
   ```
   DATABASE_URL=postgresql+psycopg://<user>:<url-encoded-pass>@<rds-host>:5432/jiazu
   ```
4. 在 RDS 上执行 `apps/api/migrations/` 下 SQL（迁移脚本落地后）；
5. `sudo systemctl restart jiazu-api`。

> `postgresql+psycopg` 需要 `psycopg[binary]`（在 `requirements.txt` 中；若缺失请补装）。
> 密码含 `@ : / ? #` 等字符时必须 URL 编码，否则连接串解析失败。

---

## 五、Nginx 路由与 SSE

| 路径 | 去向 | 说明 |
|---|---|---|
| `/` | `/opt/jiazu/app/web` | 静态 PWA；`index.html`、`sw.js`、`manifest` 不缓存，其余静态资源 7 天缓存 |
| `/api/*` | `http://127.0.0.1:8000/*` | `proxy_pass` 末尾带 `/`，会剥掉 `/api` 前缀。前端统一请求 `/api/v1/...` |
| `/healthz` | 直连 API | 负载均衡健康检查用 |
| `/metrics` | 直连 API，**仅内网允许** | Prometheus 抓取；公网 403 |

**SSE（叙事流式输出）关键配置**：

```nginx
proxy_buffering off;
proxy_cache off;
proxy_request_buffering off;
chunked_transfer_encoding on;
proxy_read_timeout 3600s;
proxy_send_timeout 3600s;
add_header X-Accel-Buffering no always;
```

> 若不关缓冲，前端会"等整段生成完才一次性出现"，移动端体感极差（对应 12 章 AC-M-05「流式不跳屏」）。
> 若在 Nginx 前面还有 SLB/CDN，**同样要关闭其响应缓冲**，否则白配。

---

## 六、systemd 运维

```bash
sudo systemctl status jiazu-api
sudo journalctl -u jiazu-api -f            # 实时日志
sudo journalctl -u jiazu-api --since -1h   # 近 1 小时
sudo systemctl restart jiazu-api           # 改 .env 后必须重启
sudo systemctl reload-or-restart nginx     # 改 nginx 配置后
sudo nginx -t                              # 改完先校验
```

- 服务只监听 `127.0.0.1:8000`，外部流量一律经 Nginx。
- `JIAZU_WORKERS` 默认 2（`/opt/jiazu/.env` 可改；`EnvironmentFile` 会覆盖 unit 内默认值）。
- `--proxy-headers --forwarded-allow-ips=127.0.0.1`：让应用正确读取真实客户端 IP（限流/审计/移动端定位判断都依赖它）。
- 崩溃自动重启（`Restart=always`，`RestartSec=3`）。

---

## 七、升级与回滚

```bash
# 升级（在仓库目录）
git pull
sudo bash deploy/install.sh          # 幂等：同步代码 + 装依赖 + 重启服务
curl -fsS http://127.0.0.1:8000/healthz

# 回滚
cd /opt/jiazu/app && git -C <repo> checkout <上一个 commit>   # 或在源仓库切 tag
sudo bash deploy/install.sh
```

> 数据库迁移**不自动回滚**：升级前先备份（见下节）；破坏性迁移必须单独评审。

---

## 八、备份（P0 起必须做）

```bash
# 每日备份
sudo -u postgres pg_dump -Fc jiazu > /var/backups/jiazu-$(date +%F).dump

# 恢复
sudo -u postgres pg_restore -d jiazu --clean /var/backups/jiazu-2026-10-23.dump
```

建议（P1 起）：`pg_dump` 每日 + WAL 归档；异地对象存储；**每月一次恢复演练**（对应 12 章 AC-N-12「恢复 <30 分钟」）。

---

## 九、常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `dnf install postgresql18-server` 找不到包 | 未加 PGDG 源 / 系统不是 EL9 系 | 用 `--skip-db` 改云 RDS；或按 PGDG 文档手工装 |
| 服务起不来，日志报 `ModuleNotFoundError: jiazu_api` | `PYTHONPATH` 或工作目录不对 | 确认 unit 内 `PYTHONPATH=/opt/jiazu/app/packages/kernel:/opt/jiazu/app/apps/api`，`WorkingDirectory=/opt/jiazu/app/apps/api` |
| 502 Bad Gateway | Uvicorn 未起 / 端口不一致 | `systemctl status jiazu-api`；`curl 127.0.0.1:8000/healthz`；检查 `/api/` 反代端口 |
| SSE 一次性吐出全部文本 | 缓冲未关（Nginx 或上层 SLB/CDN） | 确认 `proxy_buffering off` 与 `X-Accel-Buffering no`；CDN 关缓冲 |
| 静态页 403 | SELinux 或权限 | `chcon -R -t httpd_sys_content_t /opt/jiazu/app/web`；`chmod -R a+rX` |
| 数据库连接失败 | 密码含特殊字符未编码 / RDS 白名单 | URL 编码密码；RDS 安全组放行 |
| 改了 `.env` 不生效 | 未重启 | `systemctl restart jiazu-api` |

---

## 十、安全清单（上线前逐项确认）

- [ ] `.env` 权限 600、属主 `jiazu`，**未提交到仓库**
- [ ] `SECRET_KEY` 为随机值（install.sh 已生成），未使用示例值
- [ ] 数据库不对公网开放（或安全组白名单）
- [ ] 启用 HTTPS（`certbot --nginx` 或云证书），HTTP 301 跳转
- [ ] `/metrics` 仅内网可访问
- [ ] 关闭 `server_tokens`（已在配置中）
- [ ] 开启审计日志留存（`/var/log/nginx/jiazu.*.log` + journald）
- [ ] 域名备案完成（中国大陆）


## 多 worker 与 REDIS_URL

单 worker（默认）无需 Redis。多实例时在 `.env` 设置：

```bash
REDIS_URL=redis://127.0.0.1:6379/0
```

所有 worker 的 WebSocket 同席广播经 Redis pub/sub 跨进程投递；Redis 不可用时自动回退到本进程房间（仅影响跨 worker 可见性）。


## Docker 快速部署（PG18 + Redis + 2 worker + Nginx）

```bash
cp .env.docker.example .env.docker   # 改 POSTGRES_PASSWORD / SECRET_KEY / ADMIN_TOKEN
docker compose -f deploy/docker-compose.yml --env-file .env.docker up -d --build
# 打开 http://localhost:8080
```

- `db: postgres:18-alpine`，首次启动自动执行 `apps/api/migrations/001_init.sql`；
- `redis:7-alpine`：API 以 `--workers 2` 运行，同席广播走 Redis pub/sub；
- `api`：`deploy/Dockerfile.api`（Python 3.11.6 + uvicorn + 健康检查）；
- `web`：`deploy/Dockerfile.web`（Nginx 静态 PWA + `/v1/`/`/ws/` 反代，SSE 不缓冲）；
- 生产可把 `DEEPSEEK_API_KEY` 放进 `.env.docker`；留空则自动 MOCK 模板叙事。
