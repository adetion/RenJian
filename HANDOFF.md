# HANDOFF.md · 第二个 DSH 任务启动包

> 这不是自动加载文件；是给**另一个 DSH 任务/新 session** 的 handoff。
> 第一件事：读 [`AGENTS.md`](AGENTS.md) → [`MEMORY.md`](MEMORY.md) → 本文件。
> 当前基线：HEAD 以 `git log -1` 为准；共享记忆与设计文档已提交；`.vscode/` 未跟踪；**第一赛季调度/身份生成/重启已实现（v0.3.374）**。

## 1. 你是谁 / 你该做什么

- 你是 jiazu 工作区的第二个独立 DSH 任务，默认角色 **TASK-B：开发/实现**。
- 你与 TASK-A（设计/内容/电子书）共享同一份 `AGENTS.md` + `MEMORY.md`，但**各自是独立会话**；不要试图合并 session 日志。
- 你的写作用域：`apps/`、`packages/`、`web/`、`scripts/`、`deploy/`。
- 不要改：`docs/15-design/` 的设计结论（需要时先在 `MEMORY.md` 写“接口/变更请求”，由 TASK-A/主理人确认）。

## 2. 先读什么（按顺序）

1. `AGENTS.md`：项目、命令、边界、当前不可违背决策。
2. `MEMORY.md`：当前状态、并行任务、接口约定、开放问题、TASK-A 交接。
3. `docs/15-design/120-决策落地与创意升级（v2.0）.md`：总纲（§4 是赛季/身份/重启）。
4. `docs/15-design/121-第一赛季旗舰制作计划（2027-02-06）.md`：执行计划（§6 工程、§10 验收）。
5. `README-DEV.md`：本地环境与命令。
6. `docs/README.md`：文档权威链。

## 3. 当前状态（一句话）

**设计已定，代码已实现。** 第一赛季 = 3 个月赛季档、90 天走完三千年、20 个可玩世代、单世约 4.5 天；第一赛季完全免费、不透露收费；身份 C3 永不复用；A 路线 2027-02-06 上线。当前代码 PWA v0.3.374，赛季调度/身份生成/重启已落地。

## 4. 你的前三个动作（不要跳）

### 动作 1：登记 TASK-B

在 `MEMORY.md` 第 3 节「并行任务」表里，把 TASK-B 的“当前状态/负责人/最近更新”填上。只改这一行，不要动 TASK-A 的行。

### 动作 2：跑基线

```bash
cd /Users/adetion/Desktop/adetion/jiazu
make test
make lint
git status
git log -1 --oneline
```

把结果写进 `MEMORY.md` 的「最近改动」：通过/失败数、HEAD、日期。**不要为了让测试过而改测试断言**；先记录差异。

### 动作 3：P0（首发前，6–10 人日）

按 121 §6/§10、120 §4.10 做最小闭环：

- [ ] 重置到 `gy0` 第一赛季；旧数据入 `season_id=0` 归档；保留回滚。
- [ ] `season_one_life=false`；死亡可连续转世。
- [ ] 世界钟权威最小修复：禁止玩家 `skip`/死亡推进共享世界钟。
- [ ] `seasons/epochs` 记录；`characters/life_archives/season/volumes` 加 `season_id`。
- [ ] 分享链路 `/share` `/og` PNG；埋点；零收费 `feature flag`；身份生成器 MVP；20 窗口调度 MVP。

每完成一项：更新 `MEMORY.md` 的「当前状态/最近改动」，再 commit。

## 5. 不能做的事

- 不要拼接 `~/.dsh/sessions/**/session.v4.jsonl.zstd`；不要手改 DSH 会话日志。
- 不要在没有 ADR/确认的情况下改 `contracts.py`、`balance.py`、C1–C14、时间基线。
- 不要在 `packages/kernel` 引入 I/O / FastAPI / SQLAlchemy / httpx / `datetime.now()` / `random`。
- 不要在生产直接改数据；不要动 `.env`/密钥。
- 不要把“设计已定”说成“已实现”；状态以代码+`MEMORY.md` 为准。
- 不要与 TASK-A 同时编辑同一文件；一个文件同一时间只有一个 writer。

## 6. 常用命令

```bash
./scripts/dev.sh                 # API + 静态预览（MOCK_LLM=1）
make test                        # pytest
make lint                        # ruff
make api                         # uvicorn :8000
make web                         # 静态 web :5173
make e2e                         # MOCK_LLM=1 API e2e
make e2e-ws                      # MOCK_LLM=1 WS e2e
```

本地 `.venv` 是 Python 3.8（只跑通/测试）；生产 3.11.6 + MySQL 5.7。本地通过 ≠ 生产通过。

## 7. 与 TASK-A 的接口

- 设计/内容/电子书以 `docs/15-design/` 为准；你只读，不改结论。
- 需要改契约/时间/身份/赛季规则：先在 `MEMORY.md` 第 4 节「接口约定」写变更请求，等确认。
- 需要 TASK-A 产出：写进 `MEMORY.md` 的「开放问题」或交接段，不要私聊式假设。
- 代码完成后：把实际表/字段/路由补进 `MEMORY.md` 第 4 节，再 commit。

## 8. 如果主理人要“合并两个任务”

- 不要合并日志；选一个主任务。
- 另一个任务把结论写进 `MEMORY.md` 的「决策日志/交接」，然后 `/export` 归档。
- 新任务读 `AGENTS.md` + `MEMORY.md` 即可继续。

## 9. 一句话

> 先把共享记忆读进来，再把 P0 最小闭环做出来；每完成一步写回 `MEMORY.md`。**不要重新发明设计，也不要假装已经实现。**
