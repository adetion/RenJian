# AGENTS.md · 《人间》/ jiazu 共享工作区指令

> 本文件是 `/Users/adetion/Desktop/adetion/jiazu` 的**跨 DSH session 共享记忆**。DSH 会从项目根（含 `.git`）到当前 session 工作目录逐级加载本文件；**两个独立任务都会读到同一份**。
>
> **稳定规则放这里，会变化的状态/决策放 [`MEMORY.md`](MEMORY.md)。** 不要把密钥、token、一次性日志写进本文件。

## 0. 新 session / 新任务的第一句话

开始工作前，按顺序做四件事：

1. 读本文件（DSH 会自动注入）。
2. 读 [`MEMORY.md`](MEMORY.md) 的「当前状态」「并行任务」「决策日志」。
3. 在 `MEMORY.md` 的「并行任务」表里确认/登记自己的**任务名与写作用域**。
4. 只改自己写作用域内的文件；新决策只**追加**到 `MEMORY.md`，不覆盖旧记录。

可以直接把下面这句发给每个新任务：

> 你是 jiazu 工作区的 DSH 任务。先读 `AGENTS.md` 和 `MEMORY.md`，按「当前状态 / 并行任务」继续；只改你登记的写作用域；新决策追加到 `MEMORY.md`，不覆盖旧记录。

## 1. 项目是什么

- **产品**：《人间》——AI 历史人生模拟 MUD；真实历史身份、双时钟、记忆轮回、共享世界、史册/列传。
- **仓库**：`/Users/adetion/Desktop/adetion/jiazu`，HEAD 以 `git log -1` 为准，PWA v0.3.374，生产 https://renjian.wop.cc。
- **本地**：macOS，Python 3.11 的 `.venv`（只用于跑通/测试）；**生产 Python 3.11 + MySQL 5.7 + gunicorn 3 workers**，本地默认 SQLite + `MOCK_LLM=1`。
- **当前阶段**：第一赛季旗舰制作（A 路线，2027-02-06 上线）；赛季调度/身份生成/重启已实现（见 `routes/season.py`），设计文档 120–123 已产出。

## 2. 权威文档与阅读顺序

冲突裁决顺序（来自 `docs/README.md`）：

> `00 宪法 > 16 工程/时间基线（含 ADR-034+） > 85 当前总说明书 > 84 审计 > 86 矩阵 > 87 验收索引 > 其他`

必读：

1. [`docs/README.md`](docs/README.md)：文档总索引 / 权威链。
2. [`docs/00-overview/00-设计宪法与术语.md`](docs/00-overview/00-设计宪法与术语.md)：C1–C14。
3. [`docs/08-tech/16-研发基线与环境约定.md`](docs/08-tech/16-研发基线与环境约定.md)：工程/时间基线。
4. [`docs/15-design/120-决策落地与创意升级（v2.0）.md`](docs/15-design/120-决策落地与创意升级（v2.0）.md)：当前总纲。
5. [`docs/15-design/121-第一赛季旗舰制作计划（2027-02-06）.md`](docs/15-design/121-第一赛季旗舰制作计划（2027-02-06）.md)：执行计划。
6. [`docs/15-design/122-人间·宝藏电子书目录与100藏宝点选目.md`](docs/15-design/122-人间·宝藏电子书目录与100藏宝点选目.md) 与 [`123-...正式文案100页.md`](docs/15-design/123-人间·宝藏电子书正式文案100页.md)。
7. 网页电子书：[`docs/15-design/ebook/index.html`](docs/15-design/ebook/index.html)。

## 3. 当前已拍板（不可在未确认前推翻）

- **单轨制**：游戏内文本 = 外部传播内容；不写第二套“爽文版”；外部运营只有选段/排版/出处标注权。
- **三条主线都做**：世界卷、宗史、上古《残卷七问》；个人命途 + “未了之事”是每世主线。
- **赛季**：3 个月（90 天）赛季档；一赛季 = 一轮三千年；20 个可玩世代、单世约 4.5 天。
- **第一赛季完全免费，且不透露任何收费信息**；第二赛季如何收费届时再定（逻辑按订阅架构预留）。
- **身份唯一性永不复用**：真实历史身份全局唯一；普通身份每赛季生成；历史名人池用尽后只作 NPC/背景。
- **《人间·宝藏》**：非商业先行，先做免费电子书；不做实体商业化。
- **内容预算不设上限，按“最牛”标准开发**；生产路线 A：延期至 **2027-02-06** 上线。
- **不卖数值/身份/复活/跳过/指定名人/抽卡/排行榜**；不做实体商品；不做双轨。

> 更细的决策、待办与开放问题见 `MEMORY.md`；最终以主理人最新拍板为准。

## 4. 常用命令（本地）

```bash
cd /Users/adetion/Desktop/adetion/jiazu

./scripts/dev.sh                 # 一键开发：API + 静态预览（默认 MOCK_LLM=1）
make test                        # pytest（.venv/bin/python）
make lint                        # ruff check packages apps
make api                         # uvicorn --reload :8000
make web                         # python http.server 5173 --directory web
make demo                        # 内核演示
make e2e                         # MOCK_LLM=1 端到端 API
make e2e-ws                      # MOCK_LLM=1 WebSocket 端到端
```

- 本地 `.venv` 是 Python 3.8，**不能**用 3.10+ 语法（`match`、PEP 695 等）；注解统一 `from __future__ import annotations`。
- 生产 Python 3.11.6 + MySQL 5.7；本地通过 ≠ 生产通过，CI 必须跑 3.11。
- 真实模型：`./scripts/dev.sh --real`（需要 `.env` 的 `DEEPSEEK_API_KEY`）；否则保持 MOCK，避免无谓成本。
- 网页电子书无需构建：`docs/15-design/ebook/index.html` 直接打开；本地服务 `python3 -m http.server 8000`（在 `ebook/` 下）。

## 5. 仓库铁律（写代码时）

1. `packages/kernel` **不得** import FastAPI / SQLAlchemy / httpx / 任何 I/O；必须能无网络、无 DB 单测。
2. 时间/随机/ID 必须可注入（`Clock`、`Rng`、`IdGen`）；领域代码禁止 `datetime.now()` / `random`。
3. 禁止双时钟混用：凡“现实时长/游戏日”变量必须显式标 `world` 或 `scene`。
4. 真实历史不可改；不写真实墓葬/未公开文物/盗掘；真实人物只作背景。
5. 改名/改契约/改宪法条款：先写 ADR/文档，再改代码；不要静默改 `contracts.py`/`balance.py`。
6. 不在生产直接改数据；迁移/回滚要有脚本与演练。

## 6. 共享记忆协议（两个任务都遵守）

- **`AGENTS.md` = 规则**：项目、命令、边界、当前不可违背决策；改动需主理人确认。
- **`MEMORY.md` = 状态**：当前状态、决策日志、并行任务、开放问题、最近改动。
- **只追加，不覆盖**：决策日志按 `日期 / 负责人 / 结论 / 证据链接` 追加；不要删除别人的条目。
- **冲突裁决**：主理人最新拍板 > 较新日期 > 较旧日期；不确定就写进“开放问题”，不要猜。
- **一个文件同一时间只有一个 writer**：写作用域见 `MEMORY.md` 的“并行任务”表；重叠时先拆分或先登记。
- **里程碑即 commit**：每完成一个可验收节点，`git add/commit`，让共享记忆与代码状态同步；`MEMORY.md` 记录 commit hash。
- **新决策先写记忆，再改代码**；改完更新“最近改动”和“当前状态”。
- **不要**把密钥、token、私人数据、未公开生产数据写进 `AGENTS.md`/`MEMORY.md`。

## 7. 两个独立 DSH 任务怎么协作

- 两个任务各自独立对话，**不能合并 session 日志**；共享的是同一个 workspace 的文件。
- 默认分工建议（可在 `MEMORY.md` 改），第二个任务先读 [`HANDOFF.md`](HANDOFF.md)：
  - **TASK-A 设计/内容**：`docs/15-design/`、`docs/15-design/ebook/`、设计文档；不改 `apps/`/`packages/` 代码。
  - **TASK-B 开发**：`apps/`、`packages/`、`web/`、`scripts/`、`deploy/`；不改设计文档（需要时先提 issue/记忆）。
  - 两边都可**追加** `MEMORY.md`；`AGENTS.md` 只在主理人确认后改。
- 并行开发时：一个文件只给一个任务写；跨文件接口先写进 `MEMORY.md` 的“接口约定”。
- 需要“合并”时：选一个主任务，另一个任务把结论写进 `MEMORY.md` 的“交接”段并归档；**不要拼接 `.jsonl.zstd` 会话日志**。
- 会话备份/归档：DSH 里 `/export`（或 Session Header → 下载 Session 日志）；不要手动改 `~/.dsh/sessions/...`。

## 8. DSH 记忆加载机制（为什么这样能共享）

- DSH 的 `dsh-agent-instructions` 会在第一次请求时加载：`~/.dsh/AGENTS.md` → `~/.agents/AGENTS.md` → 从项目根到 session cwd 的 `AGENTS.md` / `CLAUDE.md`（含 `.local.md` overlay）。
- 项目根由 `.git` 标记；`jiazu` 有 `.git`，所以只要两个任务的 cwd 在 `jiazu` 下，都会加载根 `AGENTS.md`。
- 后续成功的 `read`/`write`/`edit` 到更深目录时，会加载对应的嵌套 `AGENTS.md`；它不持续监视外部编辑。
- `MEMORY.md` 不会被自动注入；所以每个任务开始时要主动 `read`，或把它链接在 `AGENTS.md` 里。

## 9. 禁止

- 禁止把两个 DSH session 的日志拼在一起；禁止手改 `~/.dsh/sessions`。
- 禁止两个任务同时编辑同一文件；禁止覆盖 `MEMORY.md` 的旧日志。
- 禁止在 `AGENTS.md`/`MEMORY.md` 写密钥或生产隐私。
- 禁止未经确认改宪法/时间基线/`contracts.py`/`balance.py`。
- 禁止把“设计文档已定”说成“代码已实现”；状态以 `MEMORY.md` 和实际代码为准。

---

*本文件 v0.1 · 2026-10-29 · 由当前 DSH 任务建立；主理人确认后可提交。*
