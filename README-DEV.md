# README-DEV · 《人间》开发手册

> **一句话**：从西周初年的中国出发，玩家被随机投生为一个真实存在过的家庭中的真实之人，带着前世记忆活过一生、再入轮回；三千年人间，一时一日，史册翻页。
> 本文件面向**写代码的人**。产品/设计请读 [`README.md`](README.md) 与 [`docs/`](docs/)。
> 研发基线：**docs/08-tech/16（v3.0 开工版）** + **docs/00-overview/00 v2.2**。冲突裁决顺序：`00 宪法 > 16 工程/时间基线（含 ADR-034+） > 85 当前总说明书 > 84 审计 > 86 矩阵 > 87 验收索引 > 其他`。

---

## 一、当前状态（P0 第一批）

| 模块 | 状态 | 位置 |
|---|---|---|
| 设计文档 00–16 | ✅ 完成（v2.2/v3.0 基线） | `docs/` |
| 内核共享契约 + 平衡常数 | ✅ 骨架就绪 | `packages/kernel/jiazu_kernel/{contracts,balance}.py` |
| 双时钟 / 随机 / IDL / 人物 / 世界 / 叙事 | 🚧 建设中（见 `docs/11-planning/17` 下一批任务） | `packages/kernel/jiazu_kernel/` |
| FastAPI 服务 | 🚧 仅有包骨架 | `apps/api/jiazu_api/` |
| 静态 PWA（手机优先） | 🚧 外壳与样式就绪，逻辑待补 | `web/index.html`、`web/styles.css` |
| 部署 / 脚本 / 研发看板 | ✅ 本轮完成 | `deploy/`、`scripts/`、`docs/11-planning/17` |

> 若 `apps/api/jiazu_api/main.py` 尚不存在，`scripts/dev.sh` 会只起静态预览并给出提示，属预期。

---

## 二、仓库结构（约定，勿随意改）

```
jiazu/
├─ docs/                      # 设计、决策、基线（docs/08-tech/16 = 研发基线；docs/11-planning/17 = 看板；总索引 docs/README.md）
├─ packages/kernel/           # 纯领域内核（无 I/O，可单测）
│  ├─ jiazu_kernel/
│  │  ├─ contracts.py         # 共享类型（dataclass/enum）★接口契约，改动需同步 docs/08-tech/16
│  │  ├─ balance.py           # 常量与派生时间参数（唯一来源）
│  │  ├─ clock.py             # 双时钟、时间债、tick        （待建）
│  │  ├─ rng.py               # 确定性随机                  （待建）
│  │  ├─ calendar.py          # 王年/年号/纪年显示          （待建）
│  │  ├─ identity.py          # IDL 六态 + 四元组           （待建）
│  │  ├─ person.py            # 人物/人生/首世保护/记忆     （待建）
│  │  ├─ world.py             # 世界状态/卷/刚性事件        （待建）
│  │  ├─ social.py            # 陌生人社交（相遇/榜文/信匣）（待建）
│  │  └─ narrative.py         # 提示组装 + 闸门 + 管线      （待建）
│  └─ tests/                  # 内核单测（pytest）
├─ apps/api/                  # FastAPI 服务
│  ├─ jiazu_api/{main,config,db,models,repositories,routes/,llm/,narrative/}
│  ├─ migrations/             # SQL 迁移（MySQL；001_init.sql 为 PG 蓝图）
│  └─ tests/
├─ web/                       # 静态 PWA（手机优先；无构建步骤）
│  ├─ index.html  styles.css  app.js(待建)  manifest.webmanifest(待建)  sw.js(待建)  icons/
├─ scripts/                   # dev.sh / check.sh / run_demo.py(待建) / seed.py(待建)
├─ deploy/                    # install.sh / systemd / nginx / README（部署手册）
├─ pyproject.toml  requirements*.txt  .env.example  Makefile
└─ README-DEV.md              # 本文件
```

**三条铁律**

1. `packages/kernel` **不得** import FastAPI / SQLAlchemy / httpx / 任何 I/O；领域逻辑必须能在无网络、无 DB 下单测。
2. **时间/随机/ID 必须可注入**（`Clock`、`Rng`、`IdGen`）；领域代码禁止 `datetime.now()` / `random`。
3. **禁止双时钟混用**：凡涉及"现实时长/游戏日"的变量与函数，必须显式写明 `world` 或 `scene`（`docs/08-tech/16 §2`）。

---

## 三、环境要求：本地 ≠ 生产

| 项 | 本地（macOS，当前） | 生产（Alibaba Cloud Linux 4） |
|---|---|---|
| OS | macOS（Apple Silicon / Intel） | Alibaba Cloud Linux 4（OpenAnolis，RHEL9 兼容） |
| Python | **3.8.2**（现有 `.venv`，仅测试） | **3.11.6** |
| 数据库 | SQLite（`sqlite+aiosqlite:///./dev.db`） | **MySQL 5.7** |
| Web 服务 | Uvicorn `--reload` + `python -m http.server`（静态预览） | Nginx + Gunicorn（systemd，3 worker，监听 8010） |
| 模型 | `MOCK_LLM=1`（默认，零成本）或真实 key | `deepseek-flash`（`DEEPSEEK_API_KEY`） |
| 前端 | `web/` 静态文件，直接预览 | Nginx 直出 `web/`，PWA |

### 3.1 Python 3.8 本地环境注意事项（重要）

本机 `.venv` 是 **Python 3.8.2**，与生产的 3.11.6 有差异，只用于"跑得起来、测得过"：

| 限制 | 说明 | 对策 |
|---|---|---|
| 不能用 3.12+ 语法 | `type X = ...`、PEP 695 泛型等 | 一律 `from __future__ import annotations` |
| 运行时泛型受限 | `list[int]` 在 3.8 注解中需 future 导入才安全 | 注解统一 future；运行时不依赖 `list[int]` 求值 |
| `match` 语句不可用 | 3.10+ 才有 | 用 `if/elif` |
| 部分新库不兼容 | 最新 fastapi/uvicorn/pydantic 可能装不上 | `scripts/dev.sh` 安装失败时会回退"复用现有 .venv"并继续 |
| `str.removeprefix` 等 3.9+ API | 不可用 | 用切片或自定义工具函数 |
| `zoneinfo`（3.9+） | 不可用 | 时间一律走内核 `Clock`，不直接依赖系统时区库 |

```bash
# 若想用 3.11 本地跑（更接近生产；推荐）
brew install python@3.11
python3.11 -m venv .venv311 && . .venv311/bin/activate
pip install -r requirements-dev.txt
```

> 生产**必须** 3.11.6；CI 必须同时跑 3.11（本地 3.8 通过 ≠ 生产通过）。

---

## 四、三分钟跑起来

```bash
# 1) 一键开发（推荐）：准备 .env + venv + 依赖，起 API 与静态预览
./scripts/dev.sh

# 打开 http://127.0.0.1:5173/（静态壳）   API: http://127.0.0.1:8000/healthz
```

等价的手工步骤：

```bash
cp .env.example .env               # 无 key 时保持 MOCK_LLM=1
python3.11 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
PYTHONPATH=packages/kernel:apps/api MOCK_LLM=1 \
  python -m uvicorn jiazu_api.main:app --reload --port 8000
( cd web && python -m http.server 5173 )     # 另一个终端：静态预览
```

`Makefile` 也提供了快捷入口：

```bash
make venv     # 建 venv + 装 dev 依赖
make test     # pytest
make lint     # ruff
make api      # uvicorn --reload（PYTHONPATH 已内置）
make demo     # 内核演示（scripts/run_demo.py 落地后可用）
```

### 4.1 `scripts/dev.sh` 参数

| 参数 | 说明 |
|---|---|
| `--real` | 使用 `.env` 中的 `DEEPSEEK_API_KEY` 走真实模型；无 key 自动回退 MOCK |
| `--mock` | 强制 MOCK（默认） |
| `--no-web` | 只起 API，不起静态预览 |
| `--no-install` | 跳过依赖安装（离线/复用现有 `.venv`） |
| `--port 8010` / `--web-port 5180` | 自定义端口 |

---

## 五、环境变量

`.env` 由 `.env.example` 复制而来；**不要提交 `.env`**。

| 变量 | 默认 | 说明 |
|---|---|---|
| `APP_ENV` | `dev` | `dev` / `staging` / `prod` |
| `SECRET_KEY` | `change-me` | 生产必须随机（install.sh 自动生成） |
| `DATABASE_URL` | `sqlite+aiosqlite:///./dev.db` | 生产：`mysql+aiomysql://user:pass@host:3306/jiazu?charset=utf8mb4` |
| `DEEPSEEK_API_KEY` | 空 | 空 → 自动 MOCK |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | OpenAI 兼容 |
| `DEEPSEEK_MODEL` | `deepseek-flash` | 模型名 |
| `MOCK_LLM` | 空 | `1` = 模板叙事（零成本、可离线） |
| `SEASON_MODE` | `true` | 新角色是否进入当前纪元赛季 |
| `SEASON_GAME_YEARS` | `3000` | 一个纪元覆盖的游戏年数 |
| `SEASON_WINDOW_COUNT` | `20` | 90 天赛季内的可玩窗口数 |
| `LEGACY_DEV_AUTH` | `true` | 是否仍接受 `dev-<id>` Bearer（生产建议关） |
| `JIAZU_WORKERS` | `3` | 生产 gunicorn worker 数（systemd 读取） |

> **双时钟**：`WORLD_RATE ≈ 10.146 游戏日/现实小时`（由寿命目标反推）与 `SCENE_RATE = 1` 是两个量，**不可互相替代**。任何新配置项若涉及时间，写清是 world 还是 scene。

---

## 六、API 一览（P0 规划；以 `apps/api/jiazu_api/routes/` 实际实现为准）

| 方法 | 路径 | 说明 | 任务 |
|---|---|---|---|
| GET | `/healthz` | 健康检查（负载均衡、systemd 探活） | task-19 |
| GET | `/metrics` | Prometheus 文本指标（仅内网，Nginx 限制源 IP） | task-19 |
| GET | `/v1/bootstrap` | 前端启动包：世界钟、当前卷、角色摘要、UI 默认、locale | task-19 |
| POST | `/v1/incarnate` | 降生（抽天命、首世保护、领取身份） | task-19 |
| GET | `/v1/character` | 当前角色摘要 | task-19 |
| GET | `/v1/books/{family\|relations\|chronicle\|memory}` | 六本册子数据（家谱/关系/史册/宿忆） | task-19 |
| POST | `/v1/command` | 提交一条指令，**SSE 流式**返回场景块（`data: {SceneBlock}`） | task-19/20 |
| GET | `/v1/encounters` | 当前可遇陌生人（NPC/真实玩家混合） | task-19 |
| POST | `/v1/encounters/{id}/approach` | 搭话（触发相遇场景） | task-19 |
| GET/POST | `/v1/board` | 榜文/招贴（本地） | task-19 |
| GET/POST | `/v1/letters` | 信匣（异步、可跨地） | task-19 |
| GET | `/v1/chronicle?year=` | 编年史/史册 | task-19 |
| GET | `/v1/volumes` | 卷信息与进度 | task-19 |
| POST | `/v1/social/block` | 拉黑/拒收（P1 随社交系统落地） | P1 |

> 约定：MVP 鉴权用 `Authorization: Bearer dev-<player_id>`（缺失 → 401）；生产经 Nginx 时前端请求 `/api/v1/...`（Nginx 剥掉 `/api`）。SSE 接口是 **POST**，不要写成 EventSource。

约定：

- 一律 JSON；错误响应带 `JZ-*` 错误码与 `request_id`。
- 生产经 Nginx 时，前端请求 `/api/v1/...`（Nginx 剥掉 `/api` 前缀）。
- SSE 接口在 Nginx 上必须关闭缓冲（`deploy/nginx/jiazu.conf` 已配）。

---

## 七、Mock 与真实 LLM

| 模式 | 触发 | 行为 | 用途 |
|---|---|---|---|
| **MOCK**（默认） | `MOCK_LLM=1` 或 `DEEPSEEK_API_KEY` 为空 | 用「模板 + 事实包」生成场景；全部接口可跑；零费用 | 本地开发、CI、离线、单测 |
| **真实** | 设置 `DEEPSEEK_API_KEY` 且 `MOCK_LLM` 非 `1` | 调 `deepseek-flash`；超时 45s、重试 2 次（指数退避）、流式 SSE | 联调、验收、成本核算 |

```bash
# 真实模式
export DEEPSEEK_API_KEY=sk-...
./scripts/dev.sh --real
```

- 每次调用必须落 `llm_calls` 表（模型/token 估算/耗时/成本/场景 id），用于 `docs/09-cost-ops/09` 成本核算。
- 无 key 时**不得**抛错阻塞启动——这是 CI 与新人 onboarding 的前提。

---

## 八、测试与检查

```bash
./scripts/check.sh            # ruff + pytest + node --check web/app.js（全部）
./scripts/check.sh --test     # 只跑 pytest
make test / make lint

# 单个测试
.venv/bin/python -m pytest packages/kernel/tests/test_clock.py -q
```

门禁（提交前必须全绿）：

| 检查 | 标准 |
|---|---|
| `ruff check packages apps` | 0 error |
| `pytest -q` | 全绿；时钟/IDL/双率换算必须有回归测试 |
| `node --check web/app.js` | 前端无语法错误（无构建步骤，靠这一关） |
| 覆盖率 | 内核模块 ≥85%（P0 起逐步达成） |

**CI 要求**：同时跑 Python 3.11（生产一致）与本地可用的 3.8（兼容性兜底）；Node 22 仅用于 `node --check`。

---

## 九、部署

完整手册见 [`PROD_STATUS.md`](PROD_STATUS.md) 第 5 节。当前生产（MySQL 5.7 + gunicorn 3 workers，监听 `127.0.0.1:8010`）用 rsync 发布：

```bash
DEPLOY_KEY=/tmp/jiazu_deploy_key ./scripts/deploy_prod.sh   # rsync web/api/kernel/migrations/scripts → 39.105.141.12，重启并 healthz
```

要点：

- 服务只监听 `127.0.0.1:8010`（gunicorn 3 workers），外部一律经 Nginx（443 → 8010）；`/api/*` 反代。
- **SSE 必须关缓冲**（Nginx + 上层 SLB/CDN 都要关），否则移动端"等整段"。
- `.env` 600、属主 `jiazu`，**永不提交**。
- 数据库为 MySQL 5.7（`mysql+aiomysql://...?charset=utf8mb4`）；`deploy/install.sh` 是旧 PG18+uvicorn 蓝图，已废弃、勿在现网主机上跑。

---

## 十、常见问题（FAQ）

### Q1. `deploy/install.sh` 还能用吗？

**不能。** 它是旧 PG18 + uvicorn 蓝图，已废弃（文件头已标 DEPRECATED）。现网生产是 MySQL 5.7 + gunicorn 3 workers，发布走 `scripts/deploy_prod.sh`，勿在现网主机上跑 `install.sh`。

### Q2. 没有 API key，能不能开发？

**能。** 保持 `MOCK_LLM=1`（默认）。叙事走模板，全部功能可跑、零费用、可离线。**不要**把未实现的 key 写进 `.env` 或代码。

### Q3. 本地是 Python 3.8，会不会写坏生产？

按 `docs/08-tech/16 §6` 写：`from __future__ import annotations`、不用 3.12 语法、不依赖 3.9+ 标准库新 API。CI 必须跑 3.11。若依赖装不上（3.8 与新 fastapi 冲突），`scripts/dev.sh` 会回退复用现有 `.venv` 并继续。

### Q4. 微信 WebView 里怎么调试？

1. 手机微信打开页面 → 微信开发者工具「微信内网页」模式，或用 **vConsole**（临时注入）看日志；
2. 关键检查项：微信内**不显示支付按钮**（只提示"浏览器打开"，见 `docs/10-safety/10 §10.13.1`）；PWA 安装提示不可用（预期）；字体用系统字族；
3. 服务端日志看 `X-Forwarded-For`（需 Nginx 正确传头）与 `User-Agent` 里的 `MicroMessenger`；
4. 想验证"微信外"行为：UA 改成普通 Safari/Chrome 对比。

### Q5. 前端改了不生效 / 样式旧

静态资源带 7 天缓存，但 `index.html`、`sw.js`、`manifest` 是 `no-cache`。若还旧：强刷（`Cmd+Shift+R`）→ 清 Service Worker（DevTools → Application → Unregister）→ 确认 Nginx 指向 `/opt/jiazu/app/web` 而非旧目录。

### Q6. SSE 在本地正常、线上一次性吐完

上层有缓冲：Nginx `proxy_buffering off`、`X-Accel-Buffering no`；若前面有 SLB/CDN，同样关缓冲。详见 `deploy/README.md §5`。

### Q7. 端口被占用

```bash
lsof -i :8000     # 找进程后 kill，或 ./scripts/dev.sh --port 8010 --web-port 5180
```

### Q8. 数据库连不上（生产）

- 密码含 `@ : / ? #` → URL 编码；
- RDS 安全组/白名单是否放行本机；
- `pg_hba.conf`（本机 PG）是否允许 `jiazu` 从 `127.0.0.1` 登录；
- `journalctl -u jiazu-api -n 100` 看具体错误。

---

## 十一、编码约定（摘要）

1. 中文注释与日志；错误码 `JZ-*`；API 一律 JSON + `request_id`。
2. 一切世界变更走「事件」；事件可幂等重放；**叙事文本不产状态**。
3. 数值全部集中在 `balance.py`（或 yaml），领域代码不写魔法数字。
4. 一个任务一个 commit；不提交 `.env`、密钥、`dev.db`、`__pycache__`。
5. 移动优先：改前端必须自查 320px 无横滚、44px 点击目标、200% 字号（`docs/11-planning/12 §12.3.4`）。
6. 任务进度以 `docs/11-planning/17-研发看板与环境对照.md` 为准。
