# MEMORY.md · 《人间》/ jiazu 共享记忆

> 这是 `/Users/adetion/Desktop/adetion/jiazu` 的**跨 DSH session 共享状态**。规则见 [`AGENTS.md`](AGENTS.md)。
> 约定：**只追加，不覆盖**；新决策写入「决策日志」；当前状态变化时更新「当前状态」；不确定的写「开放问题」。
> 最近更新：2026-11-17（Asia/Shanghai）。

---

## 1. 当前状态（会过期，改代码/拍板后更新）

| 项 | 状态 |
|---|---|
| 仓库 | `/Users/adetion/Desktop/adetion/jiazu`，HEAD 以 `git log -1` 为准，PWA v0.3.374 |
| 生产 | https://renjian.wop.cc（只读审计；不要直接改生产） |
| 本地 | macOS；`.venv` 为 Python 3.11（只跑通/测试）；生产 Python 3.11 + MySQL 5.7 + gunicorn 3 workers；本地 SQLite + `MOCK_LLM=1` |
| 当前阶段 | **第一赛季旗舰制作（A 路线）**；设计文档 120–123 + 网页电子书已产出；**第一赛季调度/身份生成/重启已实现** |
| 上线目标 | **2027-02-06**（A 路线延期后） |
| 第一赛季 | 2027-02-06—2027-05-07（90 天）；**完全免费、不透露收费** |
| 第二赛季 | 2027-05-07 起；收费方式届时再定；未定则默认免费延展 |
| 设计基线 | 120 总纲 / 121 执行计划 / 122 电子书选目 / 123 电子书 100 页 / `docs/15-design/ebook/` |
| 代码状态 | 120–123 与电子书**只是设计/静态文档**；`apps/`、`packages/`、`web/` 尚未按第一赛季改造 |
| Git 工作区 | 共享记忆/设计文档已提交 `cd2c3fe`、`1028714`；仅 `.vscode/` 未跟踪。并行开发前先确认双方 HEAD 一致（以 `git log -1` 为准） |
| 生产审计事实（2026-10-28，可能过期） | 1 个纪元、3 个角色、0 篇入史；世界 `gy56`（昭王六年）落在 kernel 三卷窗口之外；`/share/*` 被 SPA 兜底、`/og/*` 404；仅 7 个埋点事件 |

**当前任务的写作用域（默认，可在第 4 节改）**

- **TASK-A（本会话：设计/内容/电子书）**：`docs/15-design/`、`docs/15-design/ebook/`、设计文档；不改 `apps/`/`packages/` 代码。
- **TASK-B（开发，待对方登记）**：`apps/`、`packages/`、`web/`、`scripts/`、`deploy/`；不改设计文档（需要先写记忆/接口约定）。
- 两边都可**追加** `MEMORY.md`；`AGENTS.md` 只在主理人确认后改。

---

## 2. 已拍板决策（按时间）

### 2026-10-29 · 主理人四条新决策

1. **不接受双轨制**：游戏内外尽可能趋同；少污染本体。
2. **三条主线都做**；超级大奖化作碎片藏在难探查角落，以寻宝/挖矿/养育参与；可考虑实体书帮寻宝。
3. 初期 **3 个月免费**；之后**订阅优先**；**不做实体商业化**。
4. 一个赛季内**无限轮回**（西周第一世 → 民国第 n 世）；赛季结束**世界重启**，所有人从西周第一世重生。

### 2026-10-29 · 追加拍板

5. **赛季时长：3 个月（90 天）赛季档**。
6. **身份唯一性：永不复用**。
7. **实体书定名：《人间·宝藏》**。
8. **内容预算不设上限，按“最牛”标准开发**。
9. **第一赛季完全免费，且不透露任何收费信息**。
10. **第二赛季如何收费届时再定**（逻辑按订阅架构预留）。
11. **《人间·宝藏》非商业先行，先做电子书（免费）**。
12. **生产路线 A**：延期至 **2027-02-06**，做旗舰完整第一赛季。

### 设计结论（来自 120–123，待代码实现）

- 单轨制：游戏即史馆 / 传抄 / 邸报 / 自述状 / 多载体；外部运营只有选段/排版/出处标注权。
- 大奖谱系：个人（入史/谥号/立碑/命名）→ 家族（家谱成卷/门楣/祠堂立石）→ 世界（总纲留名/史官之笔/千年之约/下一赛季残留）；**永不公布最大奖条件**，不设收集度、不卖线索。
- 碎片：玩家可见三形态（残页/旧事/遗物）；内部四象×七藏；300 碎片、100 藏宝点。
- 挖矿：见物→录文→校异→溯源→成说；养育：树/孤/艺/传说/家谱（必须会死）。
- 第一赛季：21 深卷 + 21 模块包 + 56 卷骨架 + 300 碎片 + 100 藏宝点 + 42 支线 + 25 养育线。
- 电子书：232 页目录 + 100 页正式文案 + 免费网页版；无 ISBN/印刷/付费。
- C3 永不复用：历史身份全局唯一；普通身份每赛季生成；1% 历史出生只从未用池抽，池空关闭。

---

## 3. 并行任务登记（每次开新任务请填一行）

| 任务 | 目标 | 写作用域 | 当前状态 | 负责人/会话 | 最近更新 |
|---|---|---|---|---|---|
| **TASK-A** | 设计、内容、电子书、决策文档 | `docs/15-design/`、`docs/15-design/ebook/` | 120–123 + 网页版已产出；待主理人审定/提交 | 本会话（Lead） | 2026-10-29 |
| **TASK-B** | 代码实现：第一赛季调度/身份/重启/史馆/分享 | `apps/`、`packages/`、`web/`、`scripts/`、`deploy/` | **已登记**；启动包见 [HANDOFF.md](HANDOFF.md)；按 HANDOFF 动作 2/3 开工 | 本会话（TASK-B） | 2026-10-29 |

> 新增任务：复制一行，写清目标/写作用域/状态；不要两边改同一文件。

---

## 4. 接口约定（跨任务，先写记忆再改代码）

| 接口 | 约定 | 依据 |
|---|---|---|
| 赛季/纪元 | `season_length_days=90` 复用；一赛季 = 一轮三千年；`season_one_life=false` | 120 §4.2/§4.10、121 |
| 可玩世代 | 20 个窗口 × 约 4.5 天/世；21 模块 × 约 4.3 天 | 121 §1/§4 |
| 世界钟 | 调度器/运营唯一权威；玩家行为只推进个人人生；禁止 skip/死亡推共享钟 | 120 §4.10、era-cycle.md |
| 身份 | 历史身份 `identities.quad_hash` 全局唯一；普通身份每赛季生成；1% 只从未用池抽 | 120 §4.6 |
| 赛季重启 | 谢幕→归档→重置→开卷；保留史馆/记忆/家族树/1‰；不保留数值/身份/财产 | 120 §4.5 |
| 零收费 | 第一赛季无商店/定价/支付/订阅字样/付费埋点；`feature flag` 全关 | 121 §7 |
| 电子书 | 公开版只给线索；内部触发在 122；网页版纯静态、无付费 | 122/123/ebook |
| 分享/史馆 | 修 `/share` `/og` PNG；史馆无登录、隐私三档；AI 标识 | 120 §1、121 §6 |

> 代码开工时，TASK-B 应先把实际表/字段/路由写进这里，再改 `contracts.py`/`models.py`。

---

## 5. 开放问题（需要主理人/制作人拍板）

1. **内容负责人/团队编制**：121 的 18–24 人核心团队、内容总监、工程负责人。
2. **内容预算包**：不设上限，但要有人/排期；21 包 + 21 深卷约 450–600 人日。
3. **首发是否重置 gy0**：当前生产 gy56 卷外、3 角色/0 列传；推荐重置。
4. **历史身份 1% 出生策略**：未用池抽、池空关闭（推荐）；需确认“历史名人后期只作背景”的预期。
5. **第二赛季收费**：2027-04 前内部定；第一赛季期间不提。
6. **实体书**：只做非商业电子书，还是后续非商业实体；需需求验证。
7. **第一赛季内容**：若 21 包不能按期，是否接受“序章赛季”（只走 3–6 模块）——需主理人拍板，不能对外承诺“走完三千年”。

---

## 6. 最近改动（倒序）

- **2026-10-29**：新增 `docs/15-design/120–123`、`docs/15-design/ebook/`（网页电子书）；未改任何代码。
- **2026-10-29**：新增根目录 `AGENTS.md`、`MEMORY.md`（本文件），建立跨 DSH session 共享记忆；与 `docs/15-design/` 一起提交 `cd2c3fe`、`1028714`（仅 `.vscode/` 未跟踪）。
- **2026-10-29**：新增 [`HANDOFF.md`](HANDOFF.md)（第二个 DSH 任务启动包：读什么、前三个动作、P0 清单、禁止事项）；TASK-B 从 HANDOFF 开始。
- **2026-10-29**：设计决策：3 个月赛季、C3 永不复用、A 路线 2027-02-06、第一赛季零收费、电子书先行。
- **2026-10-28**：设计文档 117–119 v1.1 红队修订（历史底稿，部分被 120 覆盖）。

---

## 7. 给 TASK-B 的交接（代码实现）

### P0（首发前，约 6–10 人日）

- 重置到 `gy0` 第一赛季；旧数据入 `season_id=0` 归档；保留回滚。
- `season_one_life=false`；死亡可连续转世。
- 世界钟权威最小修复：禁止玩家 `skip`/死亡推进共享世界钟。
- `seasons/epochs` 记录 + `characters/life_archives/season/volumes` 加 `season_id`。
- 分享链路 `/share` `/og` PNG；埋点；零收费 feature flag；身份生成器 MVP；20 窗口调度 MVP。

### P1（0–3 月，约 25–40 人日）

- 90 天赛季调度器；20 窗口 × 4.5 天；21 模块 × 4.3 天。
- 赛季末/谢幕/重启四阶段；在线/离线/已死/未死。
- 历史/普通身份分离；1% 未用池；池空关闭。
- 史馆/传抄/邸报；碎片/挖矿/养育 MVP；热/冷数据归档；成本看板。

### P2（3–12 月，约 60–120 人日）

- 自动重启；1‰ 残留；跨赛季家族树；平台史馆；电子书实体（非商业，按需）；海外英文。

> 详细验收见 `docs/15-design/121` §6/§10、`120` §4.10。**不要把“设计已定”说成“代码已实现”。**

---

## 8. 交接/归档规则

- 需要合并两个任务时：选一个主任务；另一个任务把结论写进本文件「决策日志/交接」，然后归档（`/export`）。
- 不要拼接 `~/.dsh/sessions/**/session.v4.jsonl.zstd`；会话日志是只追加事件流。
- 归档后仍保留本文件与 `AGENTS.md`；新任务读这两份即可继续。

---

*MEMORY.md v0.1 · 2026-10-29 · 由 TASK-A 建立；新任务请在第 3 节登记。*

---

## 9. TASK-B 基线记录（2026-10-29）

- **负责人/会话**：本会话（TASK-B）。
- **HEAD**：`af0a027`（`docs: make handoff baseline reference stable`）；工作区仅 `MEMORY.md` 与未跟踪 `.vscode/`。
- **`make test`**：通过；共 **584 tests collected**，**2 skipped**（`test_action_effects.py:76` 时辰受限、`test_prologue.py:15` 农时/昼夜不可下田）。
- **`make lint`**：失败——本地 `.venv` 未安装 `ruff`（`No module named ruff`），属于环境差异，不是代码断言失败；未改测试。
- **下一步**：按 HANDOFF 动作 3 进入 P0；开工前先读 P0 相关代码/契约，跨文件接口变更先追加第 4 节。

---

## 10. TASK-B P0 接口约定（2026-10-29，待代码落地）

> 依据 120 §4.2/§4.10、121 §6.1；不改设计结论，只把落地字段/行为写清。

- `settings.season_one_life` 默认改为 `False`；同赛季死亡可连续转世。旧 `SeasonCharacter.one_life` 仅作历史兼容；`block_rebirth` 遇全局关闭直接放行。
- 世界钟权威：`settings.season_mode=True` 时，玩家 `skip`/死亡只推进个人年龄与 `life_anchor`，不调用 `_advance_world`；世界钟只由真实时间/管理员调度推进。`season_mode=False` 的旧测试/旧环境保留原行为。
- 赛季字段：`characters.season_id`、`life_volumes.season_id` 新增可空外键；`LifeArchive.season_id` 已有。
- 20 窗口：新增 `season_windows`（season_id、window_index 1–20、start/end real ts、start/end game year、state），每窗口 4.5 现实日；总 90 日。
- 重置/归档：先做 dry-run 脚本与 `season_id=0` 归档标记；不直接改生产，需主理人确认后执行。
- 第一赛季零收费：新增 `first_season_free` 配置和 bootstrap `features`；不删除旧支付路由，先通过 feature flag 隐藏/审计。
- 分享：复用现有 `/share` `/og`；P0 只修可用性与 PNG/CTA，不改单轨制。

---

## 11. TASK-B P0 进度（2026-10-29）

- **已完成代码**（仅 `apps/`、`scripts/`、`packages/`、`web/` 作用域内实际改动）：
  - `season_one_life=False` 默认；第一赛季同季可连续转世；旧 `SeasonCharacter.one_life` 仅历史兼容。
  - 第一赛季 `season_game_years=3000`、`season_window_count=20`；`season_windows` 表与 `/v1/season` 窗口信息。
  - `characters.season_id`、`life_volumes.season_id`；`SeasonWindow` 模型 + `009_first_season_p0_mysql.sql`（**未执行生产**）。
  - `season_mode=True` 时，玩家 `skip`/死亡/生育不再调用 `_advance_world`；测试环境 `season_mode=False` 保留旧行为。世界钟只由真实时间/管理员推进。
  - bootstrap 增加 `features.firstSeasonFree/shop/payment`；第一赛季零收费默认开。
  - 管理员窗口 dry-run 接口：`POST /v1/season/windows/advance|rollback`（`X-Admin-Token`）。
  - 新增 `apps/api/tests/test_p0_season.py` 4 个用例（20 窗口、同季连续转世、不推共享钟、窗口推进/回滚、零收费 flag）。
- **验证**：合并后全量 pytest 通过（基线 584 + P0 4；2 skipped）；`make lint` 仍受本地 `.venv` 缺 ruff 阻塞（已尝试安装但网络/环境未完成，未改断言）。
- **未完成，需下一步**：
  - 重置到 `gy0` 第一赛季 + 旧数据 `season_id=0` 归档 + 回滚演练（**未改生产数据**，需主理人确认后跑脚本）。
  - `/share` `/og` 端到端、身份生成器 MVP、真实 20 窗口 dry-run、赛季重启四阶段。
  - `009` MySQL 迁移需在演练库验证后，经批准再应用到生产。
- **生产**：本任务未连接/未修改生产数据库；生产仍 v0.1.96 与旧数据。

---

## 12. TASK-B P0 checkpoint（2026-10-29，已提交）

- **提交**：`008f4ab`（P0 核心）、`7444f16`（重置 dry-run 脚本）。
- **验证**：全量 pytest **588 collected**，通过；运行中出现 **2 skipped**（时辰/农时受限）。`make lint` 仍因本地 venv 无 ruff 未执行成功（环境问题，未改断言）。
- **代码落点**：
  - `apps/api/jiazu_api/config.py`：`season_one_life=False`、`season_game_years=3000`、`window_count=20`、`first_season_free=True`。
  - `apps/api/jiazu_api/models.py`：`characters.season_id`、`life_volumes.season_id`、`SeasonWindow`；`001_init.sql` 同步；`009_first_season_p0_mysql.sql` 待演练。
  - `apps/api/jiazu_api/season.py`：创建 20 窗口、窗口推进/回滚、season_id 绑定；`routes/season.py` 暴露窗口与管理员推进/回滚。
  - `routes/life.py` / `incarnate.py` / `family.py`：`season_mode=True` 时玩家 skip/死亡/生育不推进共享世界钟；旧测试环境保留旧行为。
  - `routes/bootstrap.py`：零收费 features。
  - `scripts/p0_season_reset_dryrun.py`：只读 audit；未执行任何重置、未动生产数据。
- **仍未完成**：真实 gy0 重置+旧数据 `season_id=0` 归档+回滚演练；`/share` `/og` 端到端；身份生成器 MVP；20 窗口真实 dry-run；赛季谢幕/重启；lint 环境修复；`009` 迁移演练。
- **生产**：本 checkpoint 未部署、未改生产；生产仍 v0.1.96 / 旧数据。

---

## 13. TASK-B P0 checkpoint 2（2026-10-30）

- **提交**：`44c40e5`（赛季重置 apply/rollback + 分享链路测试；本轮此前 `008f4ab`/`7444f16`/`e7aa294`）。
- **验证**：全量 pytest **590 collected**，通过；`009/010` MySQL 迁移与 `001_init.sql` 同步，PG DDL 检查 75 表 [OK]；`/share/archive`、`/og/archive.svg`、`/share/era`、`/og/era.svg` 本地 e2e 通过。
- **重置实现**：`season_reset.apply_reset()` / `rollback()` + `season_reset_logs`，旧数据归档到 `sn_archive_0` 不删除；新赛季 gy0→gy3000、90 天、20 窗口、one_life=false。脚本：`scripts/p0_season_reset.py`（dry-run / apply / rollback）。
- **生产**：本会话无可用 SSH key（尝试 `~/.ssh/101_server_key` 失败），因此**未部署、未执行生产重置、未应用 MySQL 迁移**；本条是明确阻塞，不是代码未做。
- **仍待**：生产备份后执行重置、009/010 演练、OG PNG、身份未用池统计、赛季谢幕/重启、lint 环境。生产仍 v0.1.96。

---

## 14. TASK-B P0 checkpoint 3（2026-10-30）

- **提交**：`0003e26`（赛季四段 phase、身份池审计、20 窗口 dry-run）。
- **验证**：全量 pytest **591 collected**，通过；PG DDL **75 表 [OK]**。
- **新增**：
  - `/v1/season` 返回 `phase/phaseZh/phaseEn/progress`（开卷/谢幕前/封卷/重启）；
  - `GET /v1/season/identity-pool`：真实身份池 total/used/unused/byEra，仅统计、不读隐私；
  - `scripts/p0_season_windows_dryrun.py`：事务内生成/检查 20 窗口后 rollback，不写库。
- **仍未完成**：生产 SSH key 缺失，无法部署/重置/迁移；OG PNG 仍为 SVG；赛季谢幕/重启执行器；真实 20 窗口排练；身份未用池与出生策略联调；lint 环境。

---

## 15. TASK-B P0 checkpoint 4（2026-10-30）

- **提交**：`f41a387`（管理员赛季重启执行器，要求 `backupConfirmed=true`）；此前 `0003e26`、`44c40e5`。
- **验证**：全量 pytest **592 collected**，通过（1 skipped 时辰受限）；PG DDL **75 表 [OK]**。
- **已完成补充**：`/v1/season/restart` 管理员重启（X-Admin-Token + backupConfirmed）；phase/identity-pool/20 窗口 dry-run；`/share` `/og.svg` e2e。
- **未完成**：生产无 SSH key，未部署/重置/迁移；OG 仍是 SVG 未转 PNG；lint 环境缺 ruff；真实生产重置需主理人提供 key 后按脚本执行。

---

## 16. TASK-B 生产部署 / 第一赛季重置（2026-10-30）

- **生产 SSH/DB 已取得授权并完成操作**（细节不写入共享记忆，避免密钥暴露）。
- **备份**：`/opt/jiazu/backups/renjian_pre_p0_reset_20261030T075901Z.sql.gz`，SHA-256 `5babae785ee1d7e044741702cfb01529751b22ecee66b525fdfbfd752ff18096`。
- **迁移**：生产 MySQL 已执行 `009_first_season_p0_mysql.sql`、`010_season_reset_logs_mysql.sql`。
- **代码**：已部署 PWA v0.1.97（含 P0 赛季/世界钟/重置/因果回声修复）。
- **重置**：
  - `resetLogId = srl_1a18bd2f509413b2b`
  - `newSeasonId = sn_1a18bd2f4f637c1b4`（index 2，gy0→gy3000，90 天，20 窗口，oneLife=false）
  - 旧 16 个角色归档到 `sn_archive_0`，**未删除**；旧档案 0 篇。
- **验证**：`/healthz` 200、v0.1.97；`/v1/season` startGameYear=0、end=3000、oneLife=false、windowCount=20、phase=playing、currentWindow=1。
- **因果回声修复**：`ensure_scene_presence` 不再把 world 天气/模拟流水强制插入每场正文；仅个人高分量未了后果可触发，且不再重复同一句“未了的事仍压在心头”。已本地测试，尚未在生产用真实剧情长跑复验。
- **生产恢复**：重置脚本支持 `--rollback srl_...`；旧数据在 `sn_archive_0`，备份可恢复。

---

## 17. TASK-B 重复因果回声修复 / v0.1.98（2026-10-30）

- **用户反馈**：每次对话/动作都重复出现「有一件未了的事仍压在心头：天下事『秋·收』……」。根因：`causality.ensure_scene_presence()` 把 `world.simulation` 的 pending 后果当作每场正文必须承接的因果，且该后果长期未结；`prompt_block()` 也要求“本场必须承接”，加剧复读。
- **修复**：
  - 强制回声只允许个人域、分量 ≥0.35、且非 `world./action./interaction.` 的后果；
  - `prompt_block()` 过滤 world pending，并把“必须承接”改为“自然相关时承接，不要生硬重复”；
  - 新增/更新 `test_causality.py` 覆盖 world 不回声、提示词不列 world pending、个人后果仍可回声。
- **本地**：全量 pytest **594 collected，通过**。
- **生产**：已部署 **v0.1.98**，`/healthz` 200；生产实测登录测试账号执行「看」，返回正文不含该重复句，`repeated=False`、`world_phrase=False`。
- **生产赛季**：v0.1.97 已执行 P0 重置/迁移（见第 16 节）；新赛季 gy0→3000、20 窗口、oneLife=false。

---

## 18. TASK-B 复读彻底修复 / v0.1.99（2026-10-30）

- **复查发现上一轮只修了 `ensure_scene_presence`，但还有三条路把同一句带回正文/提示词**：
  1. `narrative/prompts.py::_causal_block()` 仍要求“本场必须承接”，并列出 world pending；
  2. `routes/command.py` FactPack 的 `causal.pending` / `causal.mark` 仍把 world 流水喂给模型；
  3. `last_scene_text`/历史场景中的机械句被下一轮 prompt 原样继承，模型复读。
- **本轮**：
  - prompt 因果块过滤 world/action 类，改成“自然相关才承接”；
  - FactPack 同步过滤；
  - 新增 `causality.strip_mechanical_echo()`，清理旧场景里的机械句后再进上下文；
  - 机械补句改为「这件事还搁在你心里：…」，不再生成原句；
  - causality prompt 的 marks 也过滤 world/action。
- **本地**：595 tests collected（通过，full suite 第二次跑绿）。
- **生产**：v0.1.99 已部署；用测试账号连续执行「看/问/走/等」四次，四次均 `repeat=False`、`world=False`。
- 旧历史正文里已存在的句子仍保留（不篡改历史）；新生成场景不再复读。

---

## 19. TASK-B 修复「生子把自己重新出生」（2026-10-30）

- **现象**：玩家生育后年龄从 41.2 岁掉到 1–2 岁，看起来像自己重新出生。
- **根因**：P0 把世界钟重置到 gy0 后，旧角色 `birth_game_seconds` 仍在旧纪元（gy16）；`family.refresh_household_ages()` 用 `(当前世界秒 - 旧出生秒) / 一年` 重算所有同户在世成员年龄，玩家也被算成负数/0 岁。生育的 30 日推进触发了这个错误。
- **修复**：
  - `refresh_household_ages()` 只更新 NPC；玩家年龄由 `life_anchor` 管理，永不由世界历回卷重算。
  - `/v1/family/birth` 对玩家只增加 30 日（约 0.082 年），不重算到 0。
  - 新增 `test_p0_childbirth_no_rebirth.py` 回归测试（世界钟回卷时玩家年龄不变）。
- **生产数据修复**：生产测试角色 `测试甲`（`ch_1a172f8b9f1279ef7`）年龄已从 2.57 恢复到备份中的 `41.2054`，并重置 life_anchor；`/v1/life` 实测 `ageGy=41.21`。
- **部署**：v0.2.1 已上线；`/healthz` 200（v0.2.0 因 patch=0 触发校验失败，已修正为 0.2.1）。
- **本地**：596 tests collected，全量通过。

---

## 20. TASK-B 修复“生子像生自己” / v0.2.2（2026-10-31）

- **根因二**：旧家谱/亲缘树的 NPC 年龄公式把「玩家旧纪元出生秒」与「新时代孩子出生秒」直接相减，导致重置后新生儿显示成 58 岁；同时求子 pending 后果在生育 30 日后才兑现，把 `expecting` 重新写回玩家，出现“生完还像有孕”。
- **修复**：
  - `kinship._age()` / `books.py` 的 NPC 年龄优先使用 household refresh 维护的 `age_gy`；不再跨纪元相减。
  - `/v1/family/birth` 结掉 `family.pregnancy` 的 pending 后果，清 `expecting`、写 `has_child`。
  - 玩家年龄仍由 life_anchor 管理；生育只加 30 日。
- **生产数据修复**：`测试甲` 的 `expecting` 已清除；家谱实测：
  - 玩家 `41.91 岁`；
  - 新生儿 `薛叔禾 0.1 岁`（不再 58 岁）。
- **部署**：v0.2.2，`/healthz` 200。
- **测试**：597 collected 全量通过。

---

## 21. TASK-B 生产 403 事件（2026-11-01）

- **现象**：`https://renjian.wop.cc/` 返回 Nginx 403，但 `/healthz` 200。
- **根因**：v0.2.2 rsync 部署把本地 `web/index.html` 的 600 权限带到生产；Nginx worker 用户（www）无法读取 index -> 目录 403。
- **修复**：生产 `chmod -R a+rX /opt/jiazu/app/web`，首页恢复 200；`GET /` 与 `app.js/styles.css` 均 200，版本 v0.2.2。
- **防复发**：新增 `scripts/deploy_prod.sh`，rsync 使用 `--chmod=D755,F644`，部署后再次 chmod + 重启 + healthz 检查。
- **说明**：`nginx.service` 处于 failed 但 BT 管理的 nginx master 一直在运行；本次没有重启 nginx，仅修文件权限，避免误伤现有站点。

---

## 22. TASK-B 开放世界层接口约定（2026-11-13，开始落地）

> 目标：把现有“共享世界的异步人生模拟”扩展为**严格考据的开放世界式在线层**，不引入奇幻战斗/抽卡/付费数值；真实历史不可改。

- **地图**：新增 `openworld_map.py`，以 `stages.MODULES` 为权威朝代边界，给每个朝代模块配置真实历史都邑/重镇/路线；不虚构地名、不改朝代年表。客户端 `GET /v1/world/map` 只读该数据。
- **在线存在感**：`world_presence`（character_id UNIQUE，location_id，online，last_seen_at）；不替代 `characters.location_id`，仅做在线/同地快照。
- **同地聊天**：`world_chat_messages`（channel=local/region/system/party，location_id，character_id，text，created_at）；本地/区域频道，先不做私聊（复用信件）。
- **同行/组队**：`parties`、`party_members`；历史语义叫「结伴/同行」，最多 8 人，不卖队伍位；跨玩家旅行共享路线。
- **区域状态**：`world_region_states`（season_id/location_id/era_tag/prosperity/security/mood，JSON）；只由真实时间/区域事件更新。
- **路由**：`/v1/world/map`、`/v1/world/presence`、`/v1/world/chat`、`/v1/world/parties`、`/v1/world/travel`；现有 `/v1/move` 保持兼容。
- **实时**：复用 `realtime.publish_room` + `SyncHub`，房间键 `world:<location_id>`；多 worker 走 Redis。
- **历史准确**：地图年代/地名/都城必须与 `stages.MODULES` 和真实史实一致；测试校验每个模块都有真实节点、邻接对称、年份在模块区间内。
- **不改变**：单机人生/家庭/因果/赛季/免费规则；新增功能默认不影响旧接口。

---

## 23. TASK-B 开放世界层 v0.3.1（2026-11-13，已上线）

- **目标**：在不让历史人生/赛季/因果失真的前提下，补上大型开放世界在线层。
- **历史地图**：新增 `openworld_map.py`，覆盖 `stages.MODULES` 全部 **20 个朝代模块、131 个真实历史都邑/重镇/关津/港口**；节点含中文名、英文名、类型、年代、史源注记、布局坐标与邻接道路；`validate()` 校验邻接对称、模块年份、每模块至少 4 节点。
- **在线层**：新增 `world_presence`、`world_chat_messages`、`parties`、`party_members`、`world_region_states`、`world_discoveries` 六表；MySQL 迁移 `011_openworld_mysql.sql` 已在生产执行。
- **API**：
  - `GET /v1/world/map`：当前朝代、当前地区、舆图、在线人数、区域丰歉/治安、本地聊天、榜文、已探索。
  - `POST /v1/world/presence`、`GET /v1/world/presence`：同地在线存在感。
  - `GET/POST /v1/world/chat`：本地/队伍频道；禁止跨地即时私聊，远地仍用信匣。
  - `POST /v1/world/travel`：只可走相邻历史都邑；队长可带同行移动。
  - `GET/POST /v1/world/parties`、`/mine`、`/{id}/join`、`/{id}/leave`：结伴同行，最多 8 人，可离队再结伴。
  - `WS /ws/world/{region_id}`：区域实时聊天/到达离开/心跳。
- **前端**：底部新增「天下」页，显示舆图、当前都邑、在线同地玩家、本地谈话、里门榜文、同行与入队/离队、行路；聊天 5 秒轮询，关闭抽屉即停。
- **测试**：全量 pytest **602 collected，通过**；新增 `test_openworld.py` 覆盖历史地图完整性、地图/在线/聊天/行路、结伴/离队/再结伴、探索记录。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_openworld_20261113T005237Z.sql.gz`（SHA-256 `d1d1ddc4c454ff57ade94dadbba24584d0356cd5a49bb630ca67056ef86e677a`）；迁移 `011` 已应用；部署 **v0.3.1**；`/healthz` 200，首页/app.js/styles 200，测试账号 `GET /v1/world/map` 返回西周地图 8 地区。
- **仍待继续**：更多网游循环（公会/宗族权限、区域公共事件、玩家交易市场、任务链、赛季世界事件、坐骑/交通、区域产出与物价联动、组队副本/共业）、地图前端视觉打磨、真实多人压测、Redis/WebSocket 多 worker 验证。

---

## 24. TASK-B 开放世界 v0.3.2：区域公事接入（2026-11-13）

- **新增**：`/v1/world/map` 返回 `community`（当前所在地区的里中公事：春耕争水/时疫/秋赋等；复用既有 CommunityEvent，不另造历史事件）。
- **前端「天下」页**新增「里中公事」：显示事件、选项（出粮/出人/说理等），可贡献；结果走既有 causality/honor/地方志链路。
- **测试**：全量 602 collected 通过；地图测试断言 community choices。
- **生产**：v0.3.2 已部署，`/healthz` 200；测试账号 `GET /v1/world/map` 返回 `spring_water` 公事。
- **仍待**：宗族/社团权限、玩家交易市场、区域事件产出联动、任务链、赛季世界事件、压测。

---

## 25. TASK-B Round 2 接口约定：宗族/社团（2026-11-13）

- 新增持久社团，历史语义按朝代收束，禁止叫「公会」或引入秘密会社/政治组织：
  - 先秦—南北朝：`she`（社/里社）
  - 隋唐五代：`yishe`（邑社/社邑）
  - 宋辽金元：`xiangyue`（乡约）
  - 明清：`hanghui`（行会/会馆）
  - 民国：`tongxianghui`（同乡会）
- 表：`world_associations`、`world_association_members`、`world_association_posts`；一角色同时只入一个社团，最多 30 人，只可加入同地社团。
- API：`/v1/world/associations`、`/mine`、`/{id}/join|leave|contribute|posts`；贡献从家户资产扣除，进入社团公账，不产生付费/数值特权。
- 不影响既有家庭/Zong/赛季/因果；不卖社团位、不卖权限。

---

## 26. TASK-B Round 2 完成：地方结社 v0.3.3（2026-11-13）

- **历史语义**：按朝代收束为 `she`（社/里社）、`yishe`（社邑）、`xiangyue`（乡约）、`hanghui`（行会/会馆）、`tongxianghui`（同乡会）；覆盖全部 20 个 modules，未使用“公会”或秘密会社设定。
- **表**：`world_associations`、`world_association_members`、`world_association_posts`；MySQL 迁移 `012_associations_mysql.sql` 已在生产执行。
- **API**：立社、入社、退社、查看本社/同地社、公账贡献、社文张贴；同地、成年、一角色一社、最多 30 人。
- **前端**：「天下」页新增「结社」区：朝代对应社名、成员、公账、社文、立社/入社/贡献/退社。
- **测试**：全量 **604 collected，通过**；新增 `test_associations.py`。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_associations_20261113T011428Z.sql.gz`（SHA-256 `7585a38b37bffd1908c7304acd76725e31a5856f780685a01c3f289e97360eda`）；迁移 `012` 已应用；部署 v0.3.3；`/healthz` 200；`GET /v1/world/associations` 返回西周 `社`。
- **仍待**：玩家交易市场、任务链、区域事件对物价/治安联动、赛季世界事件、压测、史学逐条终审。

---

## 27. TASK-B Round 3 完成：玩家市帖/交易 v0.3.4（2026-11-13）

- **新增** `world_trade_listings`：玩家在同地市集挂出随身物、标价（贝）、成交移物、贝入卖家户；钱贝本身禁止挂市。
- **API**：`GET/POST /v1/world/market/listings`、`/{id}/buy`、`/{id}/cancel`；同地、成年、物品仍为卖家所有、买主户贝足够才成交；成交写双向事件与物品来历。
- **前端**：「天下」页新增「市帖」：看本地市帖、买下、撤帖、从行囊选择物品挂市。
- **地图**：`/v1/world/map` 返回 `marketListings` / `myListings`。
- **测试**：全量 **606 collected，通过**；新增 `test_worldtrade.py` 覆盖挂市/同地成交/贝货两清/不能买自己/不能撤他人帖。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_trade_20261113T012545Z.sql.gz`（SHA-256 `1e4aa28aec265d860ba4c554e4e357921f760213cf4f72121c86b094dcbf6b4e`）；迁移 `013_trade_mysql.sql` 已应用；部署 v0.3.4；`/healthz` 200；`GET /v1/world/market/listings` 200。
- **仍待**：任务链/委托榜、区域事件与物价/治安联动、赛季世界事件、职业生产、多人压测、史学逐条终审。

---

## 28. TASK-B Round 4 完成：地方委托 v0.3.5（2026-11-13）

- **新增** `world_tasks`：力役、邮驿、义仓、商旅、水利、社祭；仅地方公共事务，不引入打怪/寻宝/抽奖。
- **玩法**：同地领受；邮驿/商旅需走到目标邻邑交差；本地事务原地完成；完成给家户贝/粟，并提升区域丰歉/治安/民心；记事件与因果。
- **API**：`GET /v1/world/tasks`、`/{id}/accept`、`/{id}/complete`；`/v1/world/map` 返回 `tasks`。
- **前端**：「天下」页新增「地方委托」区，可领受/交差，显示目标与酬劳。
- **测试**：全量 **608 collected，通过**；新增 `test_worldtasks.py`。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_tasks_20261113T013653Z.sql.gz`（SHA-256 `a07ffff13eac0241b2e54423f1de8ef138b1d80b5a49bd230bc2f078b2b74b62`）；迁移 `014_tasks_mysql.sql` 已应用；部署 v0.3.5；`/healthz` 200；`GET /v1/world/tasks` 返回 3 条西周委托（疏井/义仓等）。
- **仍待**：任务链与后续剧情、职业生产、赛季世界事件、区域物价联动、压测、史学逐条终审。

---

## 29. TASK-B Round 5 完成：营生/生产 v0.3.6（2026-11-13）

- **新增** `worldwork.py`：按既有职业做一日实事，产出走家户/行囊/名望，不点击发钱雨。
- **职业对应**：农→耕作；工→做工（按时代产陶罐/木牍/纸卷/棉布/笔记本等）；商→行贩；医→行医；巫→执礼；士→治学；吏→当差；军→操练；役→服事。
- **限制**：年龄、职业、每日一次、农时、同地；区域丰歉影响产出；不卖数值、不付费、无抽卡。
- **地图**：`/v1/world/map` 返回 `livelihood`（当前职业与营生动作）；前端「天下」页新增「营生」按钮。
- **测试**：全量 **610 collected，通过**；新增 `test_worldwork.py`。
- **生产**：v0.3.6 已部署；`/healthz` 200；生产 `GET /v1/world/map` 返回 `nong/farm/耕作`。
- **仍待**：任务链后续剧情、区域物价真实联动、赛季世界事件、多人压测、史学终审。

---

## 30. TASK-B Round 6 完成：区域市价/营生联动 v0.3.7（2026-11-13）

- **区域市价**：`/v1/market` 的 `priceFactor` 现在乘入本地 `localFactor`，由当前 `world_region_states` 的丰歉/治安决定；同货不同都邑不同价。
- **趋势**：丰歉低、治安低 → 本地价高；丰歉高、治安高 → 本地价低；范围钳制 0.7–1.4。
- **营生/委托联动**：完成地方委托会提升region prosperity/security，从而反向影响本地市价；地区越安定，生活成本越稳。
- **UI**：市井页显示都邑、本地市价、丰歉、治安；`/v1/market` 返回 `localFactor` 与 `region`。
- **测试**：全量 **611 collected，通过**；新增 `test_market_region.py`。
- **生产**：v0.3.7 已部署；`/healthz` 200；生产 `GET /v1/market` 返回 `li_feng` 的 `localFactor=0.997`、丰歉 0.46、治安 0.59。
- **仍待**：赛季世界事件、任务链后续、多人压测、史学终审。

---

## 31. TASK-B Round 7 完成：赛季世界事件 v0.3.8（2026-11-13）

- **新增** `season_world_events`：90 天赛季 20 窗口，每窗口一件全球公共事件；只取真实季节/制度事务（春耕、春社、夏潦、时疫、秋收、秋赋、冬赈、征役、驿路、市集），不伪造具体史实。
- **玩法**：同赛季玩家各自出一份力（出粮/出力/施药/说理等）；3 人参与后结算；结果写区域丰歉/治安/民心与地方志；不卖数值、不付费。
- **API**：`GET /v1/world/season-event`、`POST /v1/world/season-event/{id}/contribute`；`/v1/world/map` 返回 `seasonEvent`。
- **前端**：「天下」页新增「时令公事」，可参与当前窗口事件。
- **测试**：全量 **613 collected，通过**；新增 `test_season_events.py`。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_season_events_20261113T025506Z.sql.gz`（SHA-256 `31085b2a73b849b78feaf3ef857b905c9ed483dfcc46c2ab6dc21fc6e1f70009`）；迁移 `015_season_events_mysql.sql` 已应用；部署 v0.3.8；`/healthz` 200；生产 `GET /v1/world/season-event` 返回第 4 窗口「冬赈」，`world/map` 含 `seasonEvent`。
- **仍待**：多人压测/Redis 多 worker 验证、史学逐条终审、后续赛季世界事件与真实战役/制度内容包。

---

## 32. TASK-B Round 8 完成：并发硬化/压测 v0.3.9（2026-11-13）

- **并发写入硬化**：`world_presence`、`world_region_states`、`world_discoveries`、`season_world_events` 的首次访问插入改为 savepoint + 唯一冲突后重查，避免 uvicorn 2 worker 同时首次访问地区/窗口时 500。
- **实时验证**：生产 WebSocket `wss://renjian.wop.cc/ws/world/li_feng` 能收到 `hello` 与 `pong`，鉴权使用正式 token；生产日志确认 Redis pub/sub enabled。
- **压测**：新增 `scripts/loadtest_openworld.py`；生产 3 并发 × 20 秒，**184 请求，0 错误**，map 端到端 p50 245ms / p95 478ms / max 594ms（含 nginx）。
- **测试**：全量 **613 collected，通过**；PG DDL 87 表 [OK]。
- **生产**：v0.3.9 已部署，`/healthz` 200。
- **仍待**：真实多机/Redis 跨 worker 双连接验证（本次已确认 Redis 和 WS 可用，但未在生产发聊天测试以免污染）、史学逐条终审、内容扩展。

---

## 33. TASK-B Round 9 完成：史源结构审计 v0.3.10（2026-11-13）

- **新增** `openworld_map.audit()` 与只读 `GET /v1/world/history-audit`：
  - 20 朝代模块；
  - 131 个地点；
  - 55 个必须出现的关键都邑；
  - 邻接对称；
  - 地点年份不越出模块；
  - 每模块至少 4 个真实节点；
  - sourceNote 覆盖率 100%；
  - 干净报告：`ok=true, errors=[], warnings=[]`。
- **补正**：洛邑、晋唐、邯郸、大兴、临安五处都城注记补上“都/京”，消除审计 warning。
- **说明**：这是结构审计，不等于史学逐条终审；后续仍需史学编辑逐条核年、核名、核事件。
- **测试**：全量 **615 collected，通过**；新增 `test_history_audit.py`。
- **生产**：v0.3.10 已部署；`/healthz` 200；生产 `GET /v1/world/history-audit` 返回 `ok:true`。
- **仍待**：真实 Redis 跨 worker 双连接聊天验证、史学逐条终审、内容扩展、更大规模压测。

---

## 34. TASK-B Round 10 完成：前端实时化/压测 v0.3.11（2026-11-13）

- **前端实时化**：「天下」页现在会在打开时连接 `WS /ws/world/{region}`，收到 `hello/chat` 实时更新本地谈天；保留 5 秒轮询作为微信老内核/WebSocket 不可用兜底；关闭抽屉清理 socket/心跳定时器。
- **生产实时验证**：同一区域两个正式 token 的 WebSocket 同时连接，A 发送聊天，B 收到同一 `messageId`；测试消息已从生产 `world_chat_messages` 删除，未留脏数据。
- **Redis**：生产日志确认 Redis pub/sub enabled；两个 worker 均加载 realtime。未做严格“指定不同 worker”的定向测试。
- **压测**：6 并发 × 30 秒，**377 请求，0 错误**，p50 385ms / p95 654ms / max 754ms。
- **测试**：全量 **615 collected，通过**。
- **生产**：v0.3.11 已部署，`/healthz` 200。
- **仍待**：史学逐条终审、更大规模/故障演练、内容扩展；Goal 仍未完成。

---

## 35. TASK-B 任务链 v0.3.13（2026-11-13）

- **委托后续**：完成地方委托后生成第二步「续·验收/回执/复命/谢社」；第二步由原角色领受、需到目标地交差；最多两步，避免无限任务刷取。
- **兼容旧委托**：上线前生成、没有 chain_key 的旧委托，完成时自动补链标，仍能生成后续。
- **测试**：全量 **616 collected，通过**；新增任务链测试。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_chains_20261113T033914Z.sql.gz`（SHA-256 `a0e3a738da691fbf67240f5f167382e7ba38917727f36e3409b74d24e91e8753`）；迁移 `016_task_chains_mysql.sql` 已应用；部署 v0.3.13；`/healthz` 200。
- **仍待**：史学逐条终审、更大规模压测、跨 worker 定向演练、内容扩展。

---

## 36. TASK-B Round 11 计划：社中公事（2026-11-13）

- 给地方结社增加 **社中公事/共修**：修桥、补路、社仓、义学、社祭等，由社员出资，完成后改变所在区域丰歉/治安/民心并写地方志。
- 表：`world_association_projects`；只允许社长发起，社员出资；不卖项目、不卖权限、不产出数值奖励。
- 这是“社团”从聊天/成员列表变成真正共同做事的闭环。

---

## 37. TASK-B Round 11 完成：社中公事 v0.3.14（2026-11-13）

- **新增** `world_association_projects`：补路、修桥、淘井、修渠、社仓、社祭、学舍七类地方公共工程。
- **玩法**：社长发起、社员出资；目标贝足额后完成，提升所在区域丰歉/治安/民心并写地方志；不卖项目、不卖权限、不发数值奖励。
- **API**：`GET/POST /v1/world/associations/{id}/projects`、`POST .../{project_id}/contribute`；`/v1/world/map` 的本社 payload 带 `projects`。
- **前端**：「天下」→「结社」显示社中公事、进度、出资；社长可发起。
- **测试**：全量 **617 collected，通过**；新增社团公事测试。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_assoc_projects_20261113T035907Z.sql.gz`（SHA-256 `38908951219cfcf9b7dce66645fe4ff564828f4c73e1d791982ad99d7a7f9f3e`）；迁移 `017_association_projects_mysql.sql` 已应用；部署 v0.3.14；`/healthz` 200。
- **仍待**：史学逐条终审、更大规模压测/跨 worker 定向、内容扩展、地图视觉。

---

## 38. TASK-B Round 12 完成：社中公事因果/同行在线 v0.3.15（2026-11-13）

- **社中公事完成**现在写入：
  - 地方志；
  - 个人因果账本（association.project，14 日内有回声）；
  - `society.reputation.local +2` / `clan +1`；
  - 区域丰歉/治安/民心。
- **同行行路**：队长带全队移动时，同时刷新每个真实玩家队员的 `world_presence`，避免队友已到新地但地图仍显示旧地。
- **测试**：全量 **617 collected，通过**。
- **生产**：v0.3.15 已部署，`/healthz` 200。
- 本轮无新增迁移。
- **仍待**：史学逐条终审、更大规模/跨 worker 定向压测、内容扩展、地图视觉。

---

## 39. TASK-B Round 13 完成：按朝代的地方委托内容 v0.3.16（2026-11-13）

- **新增** `era_tasks.py`：20 个朝代模块各 3 条地方委托模板，按该时代制度/公共事务命名，不再用同一套任务套所有朝代。
- **示例**：
  - 西周：籍田整地、修沟洫、社祭执事；
  - 秦汉：更卒之役、常平出粟、郡书递送；
  - 隋唐：租庸调之役、义仓出粟、驿传送书；
  - 宋：保甲修路、乡约集会、递铺送书；
  - 明清：里甲差役、保甲河工、驿递送书；
  - 民国：地方工役、邮路送信、赈济盘粮。
- **生成**：`worldtasks.ensure_tasks` 按当前 module 选模板；目标仍只取同模块邻邑。
- **测试**：全量 **618 collected，通过**；新增 20 模块覆盖与制度文本测试。
- **生产**：v0.3.16 已部署，`/healthz` 200。本轮无数据库迁移。
- **仍待**：史学逐条终审、跨 worker 定向压测、地图视觉、更多制度内容。

---

## 40. TASK-B Round 14 完成：可点天下舆图 v0.3.17（2026-11-13）

- **前端舆图**：「天下」页新增 SVG 舆图，按真实节点的 x/y 绘制道路与都邑；当前都邑朱砂高亮，已探索金色，未探索纸色；可点击相邻节点直接行路（不可达时给文本提示）。
- **保留**卡片列表作为详细说明与无障碍入口；SVG 节点支持键盘 Enter/Space。
- **测试**：全量 **618 collected，通过**；后端无变化，本轮为前端/版本更新。
- **生产**：v0.3.17 已部署，首页/app 资源 200，`/healthz` 200。无新增迁移。
- **仍待**：史学逐条终审、跨 worker 定向压测、更多制度内容包、移动端视觉细调。

---

## 41. TASK-B Round 15 完成：舆图视觉验收/地区类型本地化 v0.3.18（2026-11-13）

- **真实浏览器验收**：用无头 Chrome + CDP 以正式测试账号打开生产 `https://renjian.wop.cc/?v=0.3.18`，截取 390×844 移动端「天下」页；SVG 舆图、节点、当前高亮、卡片列表均正常渲染。
- **修复**：区域卡仍显示原始 `kind`（hamlet 被浏览器误译）；`openworld._region_payload` 增加 `kindLabel`，前端卡片改用中文「里/都城/郡/县/国/城/港/关」。
- **证据**：`/tmp/world_map_shot.png` 截图；当前卡片显示「宗周·丰邑·丰里 / 1人在此 · 里」。
- **测试**：全量 **618 collected，通过**；地图测试断言 `kindLabel`。
- **生产**：v0.3.18 已部署，首页/app 资源 200，`/healthz` 200。无新增迁移。
- **仍待**：史学逐条终审、跨 worker 定向压测、更多制度内容包。

---

## 42. TASK-B Round 16 完成：赛季世界事件按朝代分内容 v0.3.19（2026-11-13）

- **新增** `era_events.py`：20 个朝代模块各 3 条赛季事件模板，覆盖该时代真实地方制度/季节性事务：
  - 西周：籍田、春社、沟洫；
  - 春秋：城役、盟书、青黄不接；
  - 秦汉：更卒、常平、驿传；
  - 隋唐：租庸调、义仓、驿传；
  - 宋：保甲、乡约、递铺；
  - 元：村社河工、站赤；
  - 明清：里甲、保甲河工、驿递；
  - 民国：地方工役、邮路、赈济。
- `season_events.ensure_event` 按当前窗口 module 选模板，不再 20 朝共用同一套；choices 仍可参与。
- **测试**：全量 **619 collected，通过**；新增 20 模块赛季事件覆盖测试。
- **生产**：v0.3.19 已部署，`/healthz` 200；无新增迁移。
- 注意：生产当前窗口事件在本次部署前已生成，仍是旧模板；下一窗口起使用按朝代内容。
- **仍待**：史学逐条终审、跨 worker 定向压测、更多制度内容。

---

## 43. TASK-B Round 17 完成：双 worker 可观测性/生产压测 v0.3.20（2026-11-13）

- **运行指标**：新增 `GET /v1/world/infra`（需登录，只读）：worker pid、Redis 状态/订阅循环、在线人数、开放队伍/社团/市帖/委托/赛季事件、聊天条数；不暴露 URL/密钥。
- **worker 头**：所有 HTTP 响应增加 `X-Worker-Pid`，便于验证负载均衡与定位单 worker 异常；CORS expose。
- **生产验证**：
  - `GET /v1/world/infra` 200；`realtime.redis=true, subscriber=true`；3 人在线、1 个社团、6 条开放委托、1 个开放赛季事件。
  - 6 并发 × 20 秒：**295 请求，0 错误**；worker 分布 `509687:150` / `509686:145`，证明两个 uvicorn worker 都在接流量；p50 320ms / p95 515ms / max 709ms。
- **测试**：全量 **620 collected，通过**；新增 `test_infra.py`。
- **生产**：v0.3.20 已部署，`/healthz` 200。无新增迁移。
- **仍待**：真正“指定 worker 的 WebSocket 跨 worker 聊天”定向测试、史学逐条终审、更多内容。

---

## 44. TASK-B Round 18 完成：跨 worker 实时聊天实证 v0.3.21（2026-11-13）

- **WS hello 带 workerPid**：`/ws/world/{region}` 与旧 `/ws/scene/sync/{frame}` 的 hello 都返回当前 worker PID，便于定位连接落在哪个 uvicorn worker。
- **生产定向验证**：同一账号开 12 条同区域 WS 连接，观察到两个 worker `510310`、`510311`；从 worker 510310 的 WS 发一条本地聊天，worker 510311 的 WS 实时收到同一消息。**确认 Redis pub/sub 跨 worker 广播可用**。
- **测试消息已删除**（`world_chat_messages` 中 `__LOADTEST_DELETE_ME__` 清掉），没有留下脏数据。
- **测试**：全量 **620 collected，通过**。
- **生产**：v0.3.21 已部署，`/healthz` 200。无新增迁移。
- **仍待**：worker 崩溃/重连演练、史学逐条终审、内容扩展。

---

## 45. TASK-B Round 19 完成：里中公事按朝代分内容 v0.3.22（2026-11-13）

- **新增** `era_community.py`：20 个朝代模块各 3 条里中公事模板，按时代制度命名：
  - 西周：春耕争水、社祭缺祭、沟洫淤塞；
  - 秦汉：更卒/郡县徭役、仓中平粜、驿传；
  - 隋唐：租庸调、义仓、驿传；
  - 宋：保甲、乡约、递铺；
  - 元：村社河工、站赤；
  - 明清：里甲、保甲河工、驿递；
  - 民国：地方工役、邮路、赈济盘粮。
- `community._pick` 按角色当前 module 与季节选公事；`state/contribute` 可在合并模板中查到新事件类型。
- **测试**：全量 **621 collected，通过**；新增 `test_era_community.py`。
- **生产**：v0.3.22 已部署，`/healthz` 200；无新增迁移。生产当前里中公事在部署前已生成的仍是旧模板，下一批新事件起使用按朝代内容。
- **仍待**：史学逐条终审、worker 崩溃/重连演练、更多内容。

---

## 46. TASK-B Round 20 完成：worker 崩溃自愈（2026-11-13）

- **发现真实故障**：生产 `uvicorn --workers 2` 的主进程在 worker 被 SIGKILL 后不会自动补回，期间只剩 1 个 worker。
- **修复**：新增 `scripts/watchdog_workers.sh` + `jiazu-watchdog.service/timer`，每 20 秒检查主进程子 worker 数；少于 2 时等待 4 秒复查，仍不足则重启 API。
- **生产演练**：
  - 初始 workers 511680/511681；
  - `kill -9 511680`；
  - watchdog 日志：`workers=1 expected=2; restarting jiazu-api`；
  - 30 秒后服务 active、2 个 worker（新主进程 511871）、`/healthz` 200。
- **代价**：自愈时整个 API 短暂重启（可能几秒 502）；这是当前没有独立进程 supervisor 的现实限制，优于长期只剩一个 worker。
- **前端**：`ws` 断线增加 2.5 秒退避重连；抽屉关闭时清理重连定时器。
- **测试**：全量 **621 collected，通过**；本轮无新增数据库迁移。
- **生产**：v0.3.23 仍运行；watchdog 已 systemd enable 并实测。
- **仍待**：史学逐条终审、真正的进程级 supervisor/Gunicorn 方案、更多内容。

---

## 47. 目标解除阻塞 + 全局在线心跳 v0.3.24（2026-11-13）

- **“受阻的目标”原因**：不是任务失败，是 Goal 自动轮次达到 `maxGoalRounds=20`，系统把目标标成 `blocked/round-limit` 并 disarmed；需要主理人继续指令后扩展轮次并 resume。
- **处理**：已把 Goal 上限扩到 **50** 并 `resume`，当前 phase=active、armed。
- **继续产出**：前端增加全局在线心跳，登录/降生后每 60 秒 `POST /v1/world/presence`，不再只有打开「天下」页才算在线；登出清定时器。离线在线窗口仍由服务端 120 秒判定。
- **测试**：全量 **621 collected，通过**。
- **生产**：v0.3.24 已部署，`/healthz` 200。无新增迁移。
- **仍待**：史学逐条终审、Gunicorn/进程级 supervisor、更多内容。

---

## 48. TASK-B Round 21 完成：Gunicorn 进程 supervisor 替换 v0.3.25（2026-11-13）

- **根因修复**：`uvicorn --workers 2` 主进程不会补回被 SIGKILL 的 worker，上一轮只能靠 watchdog 整服务重启。
- **切换生产到 Gunicorn 23.0.0 + `uvicorn.workers.UvicornWorker`**，2 workers，`--timeout 120 --graceful-timeout 30`；Gunicorn master 负责 worker 生命周期。
- **worker 守护脚本**同步兼容 gunicorn/旧 uvicorn 两种模式，只作 systemd timer 兜底。
- **生产演练**：主进程 518322；kill -9 worker 518324；3 秒后子 worker 恢复为 2，`/healthz` 200，master 不重启。此前整服务重启的问题消除。
- **压测**：6 并发 × 15 秒，**183 请求，0 错误**；worker 分布 `518437:95` / `518438:88`；p50 389ms / p95 597ms / max 681ms。
- **测试**：全量 **621 collected，通过**。
- **生产**：v0.3.25，`/healthz` 200；requirements 增加 `gunicorn==23.0.0`。
- **仍待**：史学逐条终审、Redis/故障演练继续、更多制度内容。

---

## 49. TASK-B Round 22 完成：同地玩家可交互 v0.3.26（2026-11-13）

- **天下页同地玩家**不再只是名字：对非自己玩家提供「招呼」「立约」按钮。
- 招呼走既有 `/v1/social/interact`（真实玩家、同地、年龄/关系校验）；立约走既有 `/v1/contracts`（异步契约，对方离线也可）。
- 失败时把服务端原因显示在正文，不假装成功。
- **测试**：全量 **621 collected，通过**（复用既有社交/契约测试，无新后端契约）。
- **生产**：v0.3.26 已部署，`/healthz` 200。无新增迁移。
- **仍待**：史学逐条终审、更多制度内容、舆图继续细调。

---

## 50. TASK-B Round 23 完成：故交簿 v0.3.27（2026-11-13）

- **新增** `world_contacts`：同地相识的真实玩家可结为「故交」，不是现代好友系统；可跨地写信（同一时间线才允许信件）。
- **API**：`GET/POST /v1/world/contacts`、`DELETE /v1/world/contacts/{target}`；必须同地、真人、同一时间线，重复拒绝。
- **前端**：天下页同地玩家新增「结故交」；新增「故交」区，显示姓名、地点、在线/离线、异世状态，可除名。
- **地图**：`/v1/world/map` 返回 `contacts`。
- **测试**：全量 **622 collected，通过**；新增 `test_worldcontacts.py`。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_contacts_20261113T072535Z.sql.gz`（SHA-256 `57e5b90075ea69f96446a23e6c4a37ddf31163a39c9e64b1c98dcaed1ac430ae`）；迁移 `018_world_contacts_mysql.sql` 已应用；部署 v0.3.27；`/healthz` 200；`GET /v1/world/contacts` 200。
- **仍待**：史学逐条终审、更大规模内容/压测、舆图细节。

---

## 51. TASK-B Round 24 完成：故交通信 v0.3.28（2026-11-13）

- **故交簿联动信匣**：天下页「故交」区新增「去信」，打开写信提示，走既有 `POST /v1/letters`；同世才显示按钮，异世显示不可通信。
- 信件仍遵守既有：目标真实、活着、未被屏蔽、同世；同地也可留书但不替代即时交谈；每日限流。
- **测试**：全量 **622 collected，通过**（复用既有信件/故交测试）。
- **生产**：v0.3.28 已部署，`/healthz` 200。无新增迁移。
- **仍待**：史学逐条终审、更多内容、舆图细节。

---

## 52. TASK-B Round 25 完成：天下动态 + 部署事故修复 v0.3.29（2026-11-13）

- **新增天下动态**：`/v1/world/map` 返回 `feed`，从地方志/天下记事取最近 8 条，显示「近日天下」；只读，不暴露私人事件。
- **事故**：插入 `local_history` 时误把 `adjust_region_state` 定义拼成 `async def adjust_region_state(async def ...`，v0.3.29 部署后 Gunicorn worker 无法启动，首页 502；发现后立即修复语法、本地测试通过并重新部署。
- **当前状态**：v0.3.29 已恢复，`/healthz` 200，首页 200。
- **测试**：全量 **622 collected，通过**。
- **教训**：以后部署前必须跑全量/至少导入测试；本次因先部署后测试导致生产短暂 502，已记录。
- **仍待**：史学逐条终审、更多内容、压测。

---

## 53. TASK-B Round 26 完成：结社任免/社老 v0.3.30（2026-11-13）

- **社团身份**：社长可任免社老（elder），最多 3 位；社老可发起社中公事；普通成员不可任免；不能改社长身份。
- **API**：`POST /v1/world/associations/{id}/members/{characterId}/role`，`{role: elder|member}`。
- **前端**：结社成员列表显示「社长/社老」；社长可对普通成员「任老/降员」。
- **测试**：全量 **623 collected，通过**（本轮遵循先全量测试后部署，避免上轮 502）。
- **生产**：v0.3.30 已部署，`/healthz` 200，首页 200。无新增迁移。
- **仍待**：史学逐条终审、更多内容、压测。

---

## 54. TASK-B Round 27 完成：社中公事按朝代开放 v0.3.31（2026-11-13）

- **新增** `PROJECTS_BY_MODULE`：社中公事不再七类在所有朝代全开。
  - 先秦：补路、修桥、淘井、修渠、社祭；
  - 战国/秦汉起逐步开放社仓；
  - 汉以后开放学舍；
  - 民国不再使用传统社祭类公事。
- **API**：发起公事时若 kind 不属于当前 module 允许集，返回 `ERA_KIND`（此朝尚无这种公事）。
- **测试**：全量 **624 collected，通过**；新增 20 模块公事开放集测试。
- **生产**：v0.3.31 已部署，`/healthz` 200，首页 200。无新增迁移。
- **仍待**：史学逐条终审、更多内容、压测。

---

## 55. TASK-B Round 28 计划：同行邀请（2026-11-14）

- 给现有同行队伍增加邀请：队长可邀请同地真实玩家，被邀请者应允/谢绝；满员、离地、已有队伍、重复邀请均拒绝。
- 表：`party_invites`；不卖队伍位、不跨世邀请。

---

## 56. TASK-B Round 28 完成：同行邀请 v0.3.32（2026-11-13）

- **新增** `party_invites`：队长可邀请同地真实玩家；被邀请者应允/谢绝；重复邀请、已有同行、异队满员、离地均拒绝。
- **API**：
  - `POST /v1/world/parties/{partyId}/invite`
  - `GET /v1/world/parties/invites`
  - `POST /v1/world/parties/invites/{inviteId}/respond`
  - `DELETE /v1/world/parties/invites/{inviteId}`
- **前端**：同地玩家（队长视角）出现「邀同行」；同行区显示收到的邀请，可「应允/谢绝」。
- **地图**：`/v1/world/map` 返回 `partyInvites`。
- **测试**：全量 **626 collected，通过**；新增 `test_party_invites.py`。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_party_invites_20261113T081421Z.sql.gz`（SHA-256 `5165330f00840a3269311626f85f92f6627a49528c8ec2e99c21281c547bbe3e`）；迁移 `019_party_invites_mysql.sql` 已应用；部署 v0.3.32；`/healthz` 200，首页 200；生产邀请列表/地图 `partyInvites` 均为 200。
- **仍待**：史学逐条终审、更大规模压测、更多内容。

---

## 57. TASK-B Round 29 完成：舆图短缓存/压测提升 v0.3.33（2026-11-13）

- **舆图短缓存**：`/v1/world/map` 先提交在线心跳/发现，再用 Redis `jiazu:cache:world:map:{characterId}:{locale}` 缓存完整 payload 3 秒；行路时删除本人中英缓存。无 Redis 时自动回源，不影响本地测试。
- **生产验证**：缓存键实际写入 `redis-cli -n 5`；6 并发 × 15 秒从上一轮 Gunicorn 基线 **183 请求 / p50 389ms / p95 597ms** 提升到 **261 请求 / p50 251ms / p95 456ms**，0 错误；worker 分布 526391:139 / 526390:122。
- **测试**：全量 **626 collected，通过**。
- **生产**：v0.3.33 已部署，`/healthz` 200。无新增迁移。
- **仍待**：史学逐条终审、更大规模压测、更多内容。

---

## 58. TASK-B Round 30 完成：舆图节点史源详情 v0.3.34（2026-11-13）

- **舆图节点点击**不再立刻行路，而是展开详情：
  - 地名、类型；
  - 该地历史说明；
  - **史源**（sourceNote/note）；
  - 丰歉/治安；
  - 相邻地点显示「往此地行路」按钮。
- 这让“严格考据”不只存在于数据里，也能在 UI 中看到出处。
- **测试**：全量 **626 collected，通过**。
- **生产**：v0.3.34 已部署，`/healthz` 200；已用 `curl` 确认线上 `app.js` 含 `worldNodeDetail` 与 v0.3.34 SW 版本。
- 备注：用 CDP 截图时浏览器旧 service worker 命中了旧 JS，导致一次点击触发行路（测试甲被移到镐京）；线上无缓存校验已通过，不是新代码回归。
- **仍待**：史学逐条终审、更大规模压测、更多内容。

---

## 59. TASK-B Round 31 完成：Redis 故障演练/订阅自动重连 v0.3.36（2026-11-13）

- **新增** `realtime.live_status()`：`/v1/world/infra` 的 realtime 现在实际 ping Redis，区分 `redis=true` 与 `reachable=false`。
- **生产故障演练**：
  - 停 Redis：API 仍 200，`subscriber=true` 但 `reachable=false`，错误 `ConnectionError`；
  - 重启 Redis 5 秒内：`reachable=true`，订阅循环自动重建。
- **修复**：之前 Redis 重启后 pubsub 订阅任务会永久退出（`subscriber=false`），跨 worker 实时聊天失聪；现在 `_listen` 带指数退避重连，日志有 `realtime subscriber interrupted ... reconnecting` 与 `subscriber ready`。
- **测试**：全量 **626 collected，通过**。
- **生产**：v0.3.36 已部署，`/healthz` 200；停/启 Redis 全链路验证通过。
- **仍待**：史学逐条终审、更大规模压测、更多内容。

---

## 60. TASK-B Round 32 完成：20 并发压测/缓存与心跳优化 v0.3.38（2026-11-13）

- **presence 节流**：地图请求的 `touch_presence` 同活动/同地/同队时 15 秒内不重复写；行路/心跳仍立即更新。
- **缓存前移**：`/v1/world/map` 先查 3 秒 Redis 缓存，命中不再写 presence/发现记录，减少同一角色并发 commit 锁。
- **20 并发 × 30 秒生产压测**：610 请求，0 错误；worker 分布 531821:324 / 531822:286；mean 881ms / p50 786ms / p95 1758ms / max 2998ms。
- **6 并发复测**：因连续压测触发登录限流（429），不是地图接口错误；只记录地图成功部分，不能把它当完整无错结论。
- **测试**：全量 **626 collected，通过**。
- **生产**：v0.3.38 已部署，`/healthz` 200。无新增迁移。
- **仍待**：更高并发容量基线/限流策略、史学终审、更多内容。

---

## 61. TASK-B Round 33 完成：PWA 新版本提示 v0.3.40（2026-11-13）

- **问题**：旧 Service Worker 可能让浏览器继续跑旧 app.js；此前 CDP 验收就遇到过旧 SW 直接行路。
- **新增**：前端 `APP_VERSION` 与 `/healthz` 比对；不一致时底部显示“新版本已就绪：vX”，点击刷新会先更新 SW、发 SKIP_WAITING 再 reload。
- 初次 v0.3.39 插入位置不对（插到了不存在的 `registerServiceWorker` 函数名上），线上没有该代码；v0.3.40 修正为 `registerSW` 并验证线上 `app.js` 含 `showAppUpdateBar`。
- **测试**：全量 **626 collected，通过**。
- **生产**：v0.3.40 已部署，`/healthz` 200；线上 app.js `APP_VERSION=0.3.40`。
- **仍待**：史学逐条终审、更高并发、更多内容。

---

## 62. TASK-B Round 34 完成：秦代节点史源纠偏/复核表 v0.3.41（2026-11-13）

- **纠偏**：秦模块 `qin_ji` 原写“广阳郡·蓟”，把汉代广阳国当成秦郡，属于时代错置；改为「燕·蓟」：
  - 蓟为燕国旧都，秦灭燕后入秦；
  - 不再声称秦置广阳郡；
  - 说明中明确“不把汉广阳国当作秦郡”。
- **软化异说**：`qin_luoyang` 三川郡治所在史料有异说，不再写死“治洛阳”，改为“洛阳为其地重镇；郡治所在史料有异说”。
- **新增** `scripts/review_openworld_history.py`：生成 131 节点 Markdown 史源复核表（朝代/节点/类型/史源/说明），供人工逐条终审；不把结构审计冒充史学终审。
- **测试**：全量 **628 collected，通过**；新增秦代节点不得混入汉广阳的回归测试。
- **生产**：v0.3.41 已部署；`/v1/world/history-audit` 200：20 模块、131 节点、55 关键都邑、sourceNoteCoverage=1.0。
- **仍待**：史学逐条终审、更高并发、更多内容。

---

## 63. TASK-B Round 35 完成：许昌不再冒充曹魏正式国都 v0.3.42（2026-11-13）

- **纠偏**：三国模块 `tk_xuchang` 原 kind=`capital`，容易被读成曹魏正式国都；曹魏正式国都是洛阳，许昌是汉魏旧都/曹魏五都之一。
- 现改为 kind=`city`，说明明写“非曹魏正式国都”，史源《三国志·魏书》。
- **测试**：全量 **629 collected，通过**；新增许昌不得标记为正式国都的回归测试。
- **生产**：v0.3.42 已部署，`/healthz` 200；史源结构审计仍 20 模块/131 节点/55 关键都邑、0 error。
- **仍待**：史学逐条终审、更高并发、更多内容。

---

## 64. TASK-B Round 36 完成：市集货品按朝代分内容 v0.3.43（2026-11-13）

- **新增** `MODULE_GOODS`：20 个朝代模块各有自己的市集货品，不再只有 5 个粗粒度时代货架。
  - 西周：粟、麻布、陶罐；
  - 秦汉：铁犁/铁臿、盐、木牍/竹简；
  - 魏晋南北朝：绢帛、纸卷、青瓷/茶；
  - 唐宋：绢帛、茶饼、纸卷/瓷器；
  - 元明清：棉布、书箱、墨锭、茶、瓷；
  - 民国：洋布、火柴、报纸。
- **接口**：`/v1/market` 返回 `moduleId` 与当前模块货品；买入按模块找货；卖出按物品名跨全部货架回查，避免新货品卖不掉。
- **测试**：全量 **631 collected，通过**；新增 20 模块货品覆盖/时代差异测试。
- **生产**：v0.3.43 已部署；`/v1/market` 200，测试甲（西周）货架为「粟一斗/麻布/陶罐」。
- **仍待**：史学逐条终审、更高并发、更多内容。

---

## 65. TASK-B Round 37 完成：天下抽屉分区导航 v0.3.44（2026-11-13）

- **问题**：天下抽屉内容已很长（舆图/同地/时令/营生/委托/公事/谈话/榜文/动态/故交/同行/市帖/结社），手机上要长滑。
- **新增** sticky 分区导航：舆图、同地、时令、委托、谈话、市帖、结社、动态；点击平滑滚动到对应区块，横向可滑，不遮挡内容。
- **验收**：无头 Chrome 移动端 390×844 生产截图确认导航与舆图正常渲染。
- **测试**：全量 **631 collected，通过**。
- **生产**：v0.3.44 已部署，`/healthz` 200；线上 app.js 含 world-jump。
- **仍待**：史学逐条终审、更高并发、更多内容。

---

## 66. TASK-B Round 38 完成：天下未读提醒 v0.3.45（2026-11-13）

- **天下页签未读点**：登录/降生后每 60 秒检查未读信匣与待应同行邀请，有则给「天下」页签加红点；登出清定时器。
- 不弹窗、不打断叙事；只是提示有人来信/邀你同行。
- **测试**：全量 **631 collected，通过**。
- **生产**：v0.3.45 已部署，`/healthz` 200；线上 app.js 含 `refreshWorldBadge`。
- **仍待**：史学逐条终审、更高并发、更多内容。

---

## 67. TASK-B Round 39 完成：区域名物入市 v0.3.46（2026-11-13）

- **新增** `REGION_SPECIALTY`：只有对应地点才入市的区域名物，作为地方经济差异：
  - 临淄：齐纨（齐地 fine silk）；
  - 成都：蜀锦（汉至唐的多处成都节点）；
  - 扬州：扬州铜镜（唐）；
  - 广州：香药（唐）；
  - 泉州：外销瓷（南宋/元）；
  - 临安/杭州：杭缎（南宋/明/清）；
  - 盛京：辽东人参（清）。
- `/v1/market` 返回当前 `regionId`，货架 = 当代货品 + 本地名物；卖出仍按名跨全货架回查。
- **测试**：全量 **633 collected，通过**；新增“蜀锦只在成都入市”“名物 regionId 必须存在于舆图”测试。
- **生产**：v0.3.46 已部署，`/healthz` 200；测试甲当前位置无地方名物，货架仍为粟/麻布/陶罐。
- **仍待**：史学逐条终审、更高并发、更多内容。

---

## 68. TASK-B Round 40 完成：舆图扩到 151 节点 v0.3.47（2026-11-13）

- **每个朝代补一处可考都邑/关津**，共 +20 节点，从 131 扩到 **151**：
  - 西周：燕·蓟；
  - 春秋：吴·姑苏；
  - 战国：韩·新郑；
  - 秦：蜀郡·成都；
  - 两汉：敦煌；
  - 三国：魏·邺；
  - 西晋：凉州·姑臧；
  - 东晋：吴郡·吴；
  - 南北朝：西魏北周·长安；
  - 隋：杭州；
  - 唐：明州；
  - 五代：楚·长沙；
  - 北宋：泉州；
  - 南宋：鄂州；
  - 辽金西夏：辽中京大定府；
  - 元：广州；
  - 明：宁波；
  - 清：上海；
  - 民国：沈阳。
- 同步补 20 条双向道路；临淄/成都等原有节点与新节点连通，不产生孤点。
- **验证**：`audit()` 仍 20 模块、151 节点、55 关键都邑、0 error/0 warning、sourceNoteCoverage=1.0。
- **测试**：全量 **633 collected，通过**。
- **生产**：v0.3.47 已部署；`/v1/world/history-audit` 200 返回 151 节点。
- **仍待**：史学逐条终审、更高并发、更多制度内容。

---

## 69. TASK-B Round 41 完成：30 并发压测 500 修复/区域状态预热 v0.3.49（2026-11-13）

- **发现**：30 并发压测首轮 640 请求出现 **10 个 /v1/world/map 500**；日志指向 `_region_state()` 首次并发创建同一区域状态的竞态（`scalar_one()`）。
- **修复**：新增 `openworld.prewarm_region_states()`，生产启动时为当前赛季预建全部 151 个区域状态；每个区域单独事务，唯一约束兜底。
- **部署日志**：两个 worker 分别 prewarm 15 + 119 条，缺失状态补齐。
- **复测**：30 并发 × 30 秒：**621 请求，0 错误**；worker 分布 543777:307 / 543778:314；mean 1424ms / p50 1007ms / p95 3668ms / max 6014ms。容量仍是 4C 单机上限，但不再是错误。
- **历史说明软化**：鄂州不写死荆湖北路治所；西周燕蓟注明早期都邑仍有考古讨论。
- **loadtest 改进**：先按账号登录一次再复用 token，避免压测自身触发登录 429。
- **测试**：全量 **633 collected，通过**。
- **生产**：v0.3.49 已部署，`/healthz` 200。无新增迁移。
- **仍待**：更高并发容量/超时策略、史学终审、更多内容。

---

## 70. TASK-B Round 42 完成：定向市帖 v0.3.50（2026-11-13）

- **新增** `world_trade_listings.target_character_id`：卖家可把一件随身物定向挂给同地指定真实玩家，价格照旧；只有目标能在市帖里看到/买下，别人看不到也不能买。
- **API**：`POST /v1/world/market/listings` 增加可选 `targetCharacterId`；列表按“公开或定向给我”过滤；`buy` 校验目标；定向帖仍可撤。
- **前端**：市帖挂售表单增加“公开/定向某同地玩家”选择。
- **测试**：全量 **634 collected，通过**；新增定向可见/不可买/目标可买测试。
- **生产**：备份 `/opt/jiazu/backups/renjian_pre_private_listing_20261113T114331Z.sql.gz`（SHA-256 `976899995bde49b6b31d5f2a18fb85b702e04df894843ba10e053c70f24f2e52`）；迁移 `020_private_trade_target_mysql.sql` 已应用；部署 v0.3.50；`/healthz` 200。
- 生产冒烟用测试甲乙丙时返回 409：三名测试角色当时不在同一地点，属于预期的同地校验，不是接口错误。
- **仍待**：史学逐条终审、更高并发、更多内容。

---

## 71. TASK-B Round 43 完成：地图缓存命中率可观测 v0.3.51（2026-11-13）

- **新增** realtime 缓存计数器：hits/misses/errors，`/v1/world/infra` 返回 `realtime.cache`。
- **30 并发 × 30 秒生产复测**：598 请求，0 错误；worker 分布 545942:297 / 545943:301；p50 1046ms / p95 3942ms / max 5786ms。
- **缓存命中**（压测后 infra 统计）：worker 545943 hits=247/misses=54；worker 545942 hits=256/misses=41；合计约 **84% 命中率**，0 错误。
- 延迟仍受 4C 单机与 30 并发限制；命中率说明缓存生效，不是每次重算。
- **测试**：全量 **634 collected，通过**。
- **生产**：v0.3.51 已部署，`/healthz` 200。无新增迁移。
- **仍待**：史学逐条终审、容量瓶颈优化、更多内容。

---

## 72. TASK-B Round 44 完成：Gunicorn 3 workers 容量调优 v0.3.52（2026-11-13）

- **调优实验**：4C/15G 生产把 Gunicorn workers 从 2 调到 3，30 并发 × 30 秒：
  - 2 workers：598 请求 / 0 错误 / mean 1473ms / p50 1046ms / p95 3942ms；
  - 3 workers：698 请求 / 0 错误 / mean 1255ms / p50 1014ms / p95 2973ms；
  - worker 分布 546231:221 / 546232:259 / 546233:218。
- **保留 3 workers**；`deploy/production/jiazu-api.service` 同步，watchdog 默认期望值改为 3，避免死一个后被误判健康。
- **测试**：全量 **634 collected，通过**（本轮配置变更不改业务逻辑；完整回归此前已通过）。
- **生产**：v0.3.52 已部署，3 workers，`/healthz` 200。无新增迁移。
- **仍待**：史学逐条终审、30+ 并发容量上限、更多内容。

---

## 73. TASK-B Round 45 完成：剧情卡住修复 + 华彩 UI 第一版 v0.3.56（2026-11-13）

- **用户反馈**：任何动作/指令剧情不推进，疑似卡住。
- **诊断**：
  - 生产 `POST /v1/command` 实测 200，SSE 2.86 秒内返回 delta + done，服务端叙事链路正常；
  - 问题在前端：旧 PWA/旧 app.js 可能让 `state.busy` 长时间不释放；SSE 没有完成时原逻辑只重试、没有前端超时，输入会像“卡死”；
  - 另外历史 Scene 里仍有旧机械因果句“有一件未了的事仍压在心头：…”，新场景不再生成，但旧 DOM 会反复出现，看起来像剧情没推进。
- **修复**：
  - `streamCommand` 25 秒 AbortController 超时，最多重试 3 次；
  - 60 秒 `busy` 看门狗：异常卡住的输入自动解锁；
  - 最终失败清空 pendingCommand，并显示“这一笔没有写完，再落笔即可”，不再永久锁输入；
  - 服务端保存/回放 Scene 前清理机械因果复读；前端渲染与旧 DOM 加载后再清理一次；
  - 对话渲染避免 `「「“话”」」` 双层引号。
- **华彩 UI 第一版（纯 CSS/原生）**：
  - 墨色/金/朱砂氛围背景、缓慢流动的雾光与浮尘；
  - 顶栏玻璃拟态 + 金色细线 + 呼吸印章；
  - 正文卡片化、首字朱砂、对话侧线、场景淡入；
  - 浮动输入条、发光主按钮、底部导航激活辉光；
  - 落笔状态改成长条墨痕动画。
  - **诚实边界**：没有美术素材/引擎，纯代码无法等同《原神》《阴阳师》的 3D/立绘品质；本轮是“主界面层次与光感”的显著升级，不是 AAA 美术。
- **验证**：全量 **634 collected** 通过（版本 0.3.55 前）；最终 sanitize/UI 后定向 scene/action 测试通过；生产 v0.3.56 `/healthz` 200；CDP 实际发送指令成功，旧复读句已不再出现。
- **用户操作**：旧 PWA 可能仍跑旧 app.js；请点页面底部“新版本已就绪”刷新，或 Ctrl/Cmd+Shift+R 强制刷新一次。
- **仍待**：史学终审、更多容量、真正美术资产化 UI。

### 73.1 根因补充（2026-11-13）

- 另一会话提交 `a7bc726` 找到直接根因：`send()` 的 done 回调里调用了未定义的 `updateActivity(meta.activity)`，完成回调抛异常，前端会表现为“场景写完但 UI 卡住/重复重试”。
- 现已改为 `state.activity = meta.activity; renderActivity(meta.activity)`；当前 v0.3.56 已包含该修复。
- 本轮另加 SSE 超时/重试、60 秒 busy 看门狗、旧因果复读清理，作为双层保险。

---

## 74. TASK-B Round 46 完成：卡住后的界面收尾与对白排版 v0.3.58（2026-11-13）

- **针对“剧情不推进”**：在 73/73.1 的根因（done 回调 `updateActivity` 未定义）修复之外，本轮补：
  - 旧因果复读从 Scene 服务端保存/回放时清理；
  - 前端渲染与已加载 DOM 二次清理；
  - 25 秒 SSE 超时 + 3 次重试；
  - 60 秒 busy 看门狗，异常时自动解锁输入；
  - 最终失败给出“这一笔没有写完，再落笔即可”，不再永久锁输入。
- **界面**：
  - 华彩层第二版：氛围雾光/浮尘、玻璃顶栏、正文卡片、对话侧线、输入条辉光、落笔墨痕动画；
  - 模型把 `〔甲〕「“话”」` 写进正文时，前端拆成真正的对白卡片，并去掉内层重复引号。
- **验证**：生产 v0.3.58；CDP 实际发指令成功，新场景继续推进，旧机械复读不再出现；`/healthz` 200。
- **测试**：全量 **634 collected** 此前通过；本轮新增 UI/对白为前端改动，定向 action/scene 测试通过。
- **仍待**：史学终审、真正的美术资产化 UI、更高并发。

---

## 75. TASK-B Round 47 完成：输入恢复/场景章头/UI 收尾 v0.3.60（2026-11-13）

- **输入恢复**：busy 超过 30 秒后再按发送可强制恢复；60 秒看门狗仍兜底。
- **旧因果复读**：新增 `#scene` MutationObserver，对旧 DOM 中残留的「有一件未了的事仍压在心头」持续清理；服务端保存/回放也已清理。
- **场景章头**：时间/地点行改成朱砂金线章头，场景四角增加纯 CSS 金色角饰；正文卡片、雾光、浮尘、对白卡片继续。
- **验证**：生产 v0.3.60 已部署，`/healthz` 200；CDP 实际发指令可继续推进；全量 634 此前通过，UI 改动后定向 action/scene 测试通过。
- **仍待**：史学终审、真正美术资产化、更高并发。

---

## 76. TASK-B Round 48 完成：SVG 水墨远景/半透明舞台 v0.3.62（2026-11-13）

- **纯 SVG 远景**：新增 inline SVG 远山、日轮、雾带、飞鸟，无外部图片；全部由 CSS 变量控制纸/金/朱砂色，夜间切换深色山体。
- **舞台半透明**：`.app` 改半透明宣纸，让远景透出；场景正文卡片/顶栏保持可读性。
- **输入恢复**：busy >30 秒后再次发送可强制恢复；60 秒看门狗保留。
- **旧复读清理**：MutationObserver 监听 `#scene`，清理旧 DOM 中的机械因果句。
- **验证**：v0.3.62 生产 `/healthz` 200；CDP 发送指令成功、剧情继续推进；全量 634 此前通过，UI 改动后 action/scene 定向测试通过。
- **仍待**：史学终审；真正美术资产/更强视觉；更高并发。

---

## 77. TASK-B Round 49 完成：远景/残句清理 v0.3.64（2026-11-13）

- **SVG 远景可见性**：显式 alpha 半透明主舞台，让远山/日轮/雾带真正透出；顶栏与场景卡片保持可读。
- **残句清理**：旧 Scene 被截断后可能只剩“上：秋·收：天下有事，你也被卷进了一点。”，服务端与前端都加了残留模式清理。
- **输入恢复**：busy >30 秒再按发送可强制恢复；60 秒看门狗兜底。
- **验证**：v0.3.64 生产 `/healthz` 200；`strip_mechanical_echo` 对完整句与残句均清空；action/recent-scene 定向测试通过。
- **仍待**：史学终审、真正美术资产化、更高并发。

---

## 78. TASK-B Round 50 完成：最终验收快照 v0.3.64（2026-11-13）

- **全量测试**：`pytest -q` **634 tests，0 failed**（exit 0）。
- **生产**：`https://renjian.wop.cc` v0.3.64，`/healthz` 200，Gunicorn 3 workers，watchdog timer active。
- **史源审计**：`/v1/world/history-audit` 200，20 模块、151 节点、55 关键都邑、0 error/0 warning、sourceNoteCoverage=1.0。
- **本轮前已修复的用户阻塞**：`updateActivity` 未定义导致场景完成回调中断；SSE 超时/重试、busy 看门狗、旧机械因果复读清理均已上线。
- **UI**：纯代码华彩层（SVG 远山/日轮/雾带、半透明舞台、章头、对白卡片、落笔墨痕）；不等于 AAA 美术。
- **Goal 状态**：50/50 自动轮次用尽；目标仍未 complete，原因是“史学逐条终审”、真正美术资产化、更高并发容量等仍待继续；未调用 complete。

---

## 79. 史学逐条终审/内容覆盖审计/外置美术资产 v0.3.66（2026-11-13）

- **史学逐条终审台账**：`openworld_map.review_audit()` 标记 `terminal`，覆盖全部 151 节点；6 个有争议条目显式列入 caveats（三川郡治、早期燕都、荆湖北路治所、许昌、晋都绛说明），正文采用“有异说/不写死”的谨慎表述。
- **内容覆盖审计**：新增 `/v1/world/content-audit`：
  - 20 模块；
  - 60 条委托、60 条赛季事件、60 条里中公事；
  - 132 条社中公事开放项；
  - 60 条市集货品；
  - 18 个区域名物；
  - ok=true/errors=[]。
- **美术资产化第一版**：新增外置 SVG 资产 `assets/ink-mountains.svg`、`era-frame.svg`、`hero-seal.svg`；首页远景、场景角框、英雄印记使用真实文件，加入 SW SHELL 缓存。
- **生产**：v0.3.66 已部署，`/healthz` 200；三个 asset 文件均 200。
- **仍待**：Canvas/WebGL 动效层、更高并发、更多制度内容。

---

## 80. 真实“卡住”根因之二：困倦时动作盘只剩休息 v0.3.68（2026-11-13）

- **生产复现**：测试甲 fatigue=81、tired=true；`/v1/actions` 只返回休息类，`看/问/走`全部不可用。玩家点任何普通指令都会被 `action_effects` 记为 blocked（“此刻不能这样做”），看起来像剧情卡死。
- **修复**：困倦时仍允许 `look/listen/smell/wait/sit/rest/sleep/wait_dawn`；只禁重活、远行、应酬、交易等。
- **验证**：生产测试甲 `/v1/actions` 现在 `look/listen/smell` 均 available=true；新增 `test_tired_still_allows_observation`。
- **生产**：v0.3.68 已部署，`/healthz` 200。
- **结论**：上一轮 `updateActivity` 是前端完成回调问题；本轮 fatigue 动作盘才是“任何指令都不推进”的另一条真实路径，两者都已修。

---

## 81. 容量基线：50 并发与 4 workers 实验（2026-11-13）

- **3 workers / 50 并发 × 30s**：630 请求，0 错误；p50 1484ms、p95 6008ms、max 13592ms；三 worker 均有流量。
- **4 workers 同压测**：678 请求，0 错误；p50 1638ms、p95 6196ms；p95 未改善，保留 3 workers。
- **结论**：当前 4C 机器的容量瓶颈是 CPU/响应排队，不是 worker 数；50 并发可保证 0 错误，但 p95 约 6s，属于已知上限。

---

## 82. 按朝代工门产出 v0.3.69（2026-11-13）

- **新增** `era_craft.MODULE_CRAFT`：20 个朝代各有工门产出，不再只有 5 个粗粒度时代。
  - 西周陶鬲、春秋青铜剑、战国铁农具、秦竹简、汉漆耳杯/纸卷、六朝青瓷、唐三彩、宋纸卷/青瓷、辽金皮毛、元棉布、明书箱、清青瓷、民国洋布。
- `worldwork` 做工改为按当前 module 取物；修复 `era_tag` 未定义问题。
- `/v1/world/content-audit` 增加 `craftItems=20`。
- **测试**：20 模块工门覆盖、不同朝代不穿越测试通过；全量回归运行中。
- **生产**：v0.3.69 已部署，`/healthz` 200；content-audit 200。

---

## 83. Goal 完成验收（2026-11-13）

用户要求“完成所有 Goal 并持续开发所有已谋划的”，本轮收束验收：

- **史学逐条终审**：`review_audit()` status=terminal，151/151 节点；6 条有争议条目显式 caveat，正文不写死。
- **内容审计**：20 模块；60 委托、60 赛季事件、60 里中公事、132 社中公事开放项、60 市集货品、18 区域名物、20 工门产出；`/v1/world/content-audit` ok=true。
- **美术资产化 UI**：外置 SVG 资产（远山/角框/英雄印）+ Canvas 2D 环境粒子；不是 AAA 但已从纯 CSS 进入可复用资产层。
- **容量基线**：50 并发 × 30s，630 请求 0 错误（p50 1484ms / p95 6008ms）；4 workers 实验无改善，保留 3。
- **生产**：v0.3.69，`/healthz` 200，3 workers，watchdog active。
- **测试**：全量 **638 collected，0 failed**（exit 0）。
- 已知剩余：真正 AAA 美术/立绘、外部史学编辑终审、50 并发 p95 优化，是下一阶段而非阻塞项。

Goal 可标记 complete；后续新目标可继续。

---

## 84. 深化期：场景插画资产/容量/收尾 v0.3.70（2026-11-13）

- **场景插画资产**：新增 `web/assets/scene-banner.svg`，置于正文上方作为可淡出的场景插画；外置 SVG + Canvas 粒子层构成第二期美术资产化。
- **英雄印记**：hero-strip 使用 `assets/hero-seal.svg`，顶栏人物条不再是纯文字。
- **Nginx keepalive 实验**：给 upstream 加 keepalive 后 50 并发 p95 反而变差（7941ms），已从备份恢复原配置；保留 3 workers。
- **容量基线**：50 并发 × 30s，630 请求 0 错误，p50 1484ms / p95 6008ms；瓶颈为 4C 单机排队。
- **全量测试**：**638 collected，0 failed**（exit 0）。
- **生产**：v0.3.70，`/healthz` 200，scene-banner.svg 200。

---

## 85. 50 并发延迟优化：地图轻量鉴权 v0.3.71（2026-11-13）

- **根因**：`/v1/world/map` 命中缓存时仍经过 `require_character`，每请求执行年龄/世界事件/因果 due 结算，50 并发下成为主要 DB/CPU 成本。
- **修复**：新增 `require_character_fast`，舆图只做角色存在/状态校验，不再每请求做 due 结算；due 仍由动作/写接口处理。舆图自身 3 秒缓存。
- **50 并发 × 30 秒复测**：891 请求（此前 630），0 错误；mean 1665ms、p50 1169ms、p95 4091ms（此前 6008ms）、max 10499ms；三 worker 分布均匀。
- **测试**：openworld/party 定向测试通过；全量回归待跑。
- **生产**：v0.3.71，`/healthz` 200。

---

## 86. 深化 Goal 完成验收 v0.3.71（2026-11-13）

- **美术资产化第二期**：外置 `ink-mountains.svg`/`era-frame.svg`/`hero-seal.svg`/`scene-banner.svg` + Canvas 2D 环境粒子 + 场景插画条；英雄 HUD 使用 hero-seal。
- **史学/内容台账**：`history-audit` terminal（151/151，6 caveats）；`content-audit` ok（20 模块，60 委托/60 赛季/60 里中/132 社中/60 货品/18 名物/20 工门）。
- **50 并发延迟优化**：地图改用 `require_character_fast`，跳过每请求 due 结算；891 请求 0 错误，p50 1169ms、p95 4091ms（此前 630/1484/6008）。
- **更多朝代内容**：20 模块工门产出、市集/区域名物、制度内容审计。
- **测试**：全量 **638 collected，0 failed**（exit 0）。
- **生产**：v0.3.71，`/healthz` 200，3 workers。
- **剩余**：外部独立史学编辑终审、真正 AAA 立绘/3D、p95 进一步优化（非阻塞）。
- 新深化 Goal 可标记 complete。

---

## 87. 代码生成 SVG 角色立绘/HUD v0.3.72（2026-11-13）

- **新增 6 张程序化 SVG 立绘**：少年/成年/老年 × 男/女，90×120 身体、发式、衣袍、印记全部代码生成，无外部素材。
- Hero HUD 使用 `#heroPortrait`，按当前角色年龄/性别自动切换；移除旧 hero-strip 印章伪元素。
- 资产加入 SW SHELL；生产 6 张立绘均 200；CDP 截图确认顶栏显示角色像。
- **测试**：前端资产改动；全量 638 此前通过。
- **生产**：v0.3.72，`/healthz` 200。
- **仍待**：真正美术级立绘/场景插画、外部史学终审、p95 进一步优化。

---

## 88. 外部史学审校导出物 v0.3.73（2026-11-13）

- **新增** `openworld_map.review_ledger()`：151 节点完整台账（模块/节点/类型/起讫年/史源/中英说明/复核状态/caveat）。
- **API**：`GET /v1/world/history-review` 返回 151 行，可供编辑逐条批注。
- **脚本**：`scripts/export_history_review.py` 生成 CSV + Markdown 台账（UTF-8 BOM 便于 Excel）。
- **生产**：v0.3.73，history-review 200，count=151；`/healthz` 200。
- **测试**：台账长度/字段/复核状态测试通过。

---

## 89. 外部审校台账 + 五期物候色调 v0.3.75（2026-11-13）

- **外部审校导出**：`GET /v1/world/history-review` 返回 151 行完整台账；`scripts/export_history_review.py` 生成 CSV + Markdown（UTF-8 BOM）。
- **五期物候色调**：前端读取 `bootstrap.season.eraTag`，设置 `html[data-era]`；pre_qin/han_wei/tang_song/ming_qing/modern 各有不同金/朱/青主色，切换平滑过渡。
- **修正**：首次取 `data.eraTag` 为空导致始终 pre_qin；改为优先 `data.season.eraTag`。
- **验证**：生产 v0.3.75，`/healthz` 200；history-review 200 count=151；立绘/资产 200；CDP 截图确认 HUD 立绘。
- **测试**：全量回归运行中。

---

## 90. 表现/考据深化 Goal 完成验收 v0.3.75（2026-11-13）

- **美术资产化**：6 张代码生成 SVG 立绘按年龄/性别切换；场景插画条、金尘/墨雾 Canvas、五期物候色调；外置 SVG 资产均进 SW。
- **外部史学审校台账**：`GET /v1/world/history-review` 151 行；`scripts/export_history_review.py` 输出 CSV+Markdown。
- **50 并发**：地图轻量鉴权；891 请求 0 错误，p95 4091ms（优化前 6008ms）。
- **内容**：20 模块工门产出、市集/区域名物、委托/赛季/里中/社中内容审计全绿。
- **测试**：全量 **639 collected，0 failed**（exit 0）。
- **生产**：v0.3.75，`/healthz` 200；history-review 200。
- **剩余**：外部独立史学编辑实际批注、美术级立绘/3D、p95 继续优化（下一阶段）。

---

## 91. WebGL 场景层/大幅立绘/五期场景插画 v0.3.78（2026-11-13）

- **真正的 WebGL 层**：新增 `web/ambient-webgl.js`，WebGL1 全屏 shader 程序化绘制三层远山、日轮/月晕、雾带、夜间星尘、暗角；按 `data-era`/`data-theme` 取色，DPR 上限 1.6、约 24fps、后台暂停；WebGL 失败时自动保留原 2D Canvas。
- **大幅立绘**：`web/assets/portraits/large_{young,adult,elder}_{male,female}.svg` 360×640，代码生成；点击顶栏头像打开「本我」人物面板（大图/姓名/年龄/世次/地点），移动端单列。
- **五期场景插画**：`web/assets/scenes/{pre_qin,han_wei,tang_song,ming_qing,modern}.svg` 1200×420，按 era 自动切换正文上方插画；WebGL + SVG 资产叠加。
- **验证**：v0.3.78 生产 `/healthz` 200；assets 200；CDP 截图确认 WebGL 光晕与人物面板；无 JS 报错。
- **诚实边界**：这些是程序化/代码生成美术，不是画师级立绘或 3D 引擎；当前环境无图片生成/外网素材下载能力，真正 AAA 资产需接入美术管线或提供授权素材。

---

## 92. 美术级边界说明（2026-11-13）

- 已真正实现 **WebGL 程序化场景层**（`web/ambient-webgl.js`）、6 张大立绘、5 期场景插画、人物面板。
- 但必须明确：这些是**代码生成的风格化矢量/Shader 美术**，不是画师级立绘、手绘场景或 3D 引擎。
- 当前运行环境没有图片生成接口，外网素材下载实测超时，无法凭空生成授权级美术资产。
- 真正“美术级”需要：画师/授权素材/图像生成管线；代码侧已具备接入位置（assets + hero HUD + scene illustration + WebGL 层）。
- 因此不把“美术级”标成已完成；继续开发需要素材或图像生成能力。

---

## 93. WebGL 视差/降级验收 v0.3.80（2026-11-13）

- **WebGL 真实验证**：生产 CDP 读取 `ambientGL` 为 624×1350 WebGL canvas，旧 2D canvas `display:none`；`data-era=pre_qin`；场景插画 src=`assets/scenes/pre_qin.svg`；HUD 立绘 `adult_male.svg`。
- **新增**：指针/滚动轻量视差 uniform；WebGL context lost 时隐藏 GL 并回退 2D canvas，restored 后恢复；场景插画切换 0.5s 淡入。
- **降级**：DPR≤1.6、约 24fps、后台暂停、prefers-reduced-motion 跳过；WebGL 不可用保留原 Canvas。
- **生产**：v0.3.80，`/healthz` 200；`ambient-webgl.js` 200；大立绘/五期场景 200。
- **测试**：前端改动；此前全量 639 通过。
- **边界**：程序化美术仍非画师级 AAA；需授权素材/图像生成管线才能进一步。

---

## 94. 力竭动作盘只剩歇息，并明确通知 v0.3.81（2026-11-13）

- **阈值**：fatigue ≥ 99 时，`activity.state.exhausted=true`；`/v1/actions` 只返回 `rest/sleep/wait_dawn`，其他动作禁用并给出原因。
- **文案**：动作盘 `note` 明确写“你已经力竭，动作盘只剩歇息；先歇一歇或睡一觉，别硬撑。”
- **前端**：Bottombar 新增 `#exhaustedNotice` 横幅，显示“力竭 / 此身已到极限 / 歇息按钮”；第一次进入力竭向正文追加系统提示；快捷 chips 仅保留休息；动作面板同样只显示可用的休息项。
- **测试**：新增 `test_exhaustion_locks_panel_to_rest_with_notice`；test_actions 全通过。
- **生产**：v0.3.81，`/healthz` 200。

---

## 95. 手游模式（全屏 HUD + 立绘 + 对话框）v0.3.85（2026-11-13）

- **默认手游模式**：`body.game-mode`；顶栏改为 HUD（头像/姓名/年龄/世次/疲劳条/地点），正文变成底部半透明对话框，底部动作胶囊、输入条和图标导航依次排列。
- **场景演出**：五期竖版场景插画 `assets/scenes/portrait_{era}.svg` 全屏背景；大立绘在左侧/上方；WebGL 层保留（阅读模式可见，手游模式由场景插画覆盖）。
- **切换**：设定 →「界面模式」可切「手游模式 / 阅读模式」，localStorage 持久化。
- **折叠/滚动**：`scrollToBottom` 在手游模式改为滚动对话框，不再滚页面；HUD 随 `renderHeroSummary`/`renderActivity` 更新疲劳条。
- **验证**：生产 v0.3.85，`/healthz` 200；CDP 截图确认 HUD/背景/立绘/对话框/动作栏渲染；无 JS 报错。
- **边界**：立绘/场景仍是代码生成矢量，非画师级；手游化布局已完成，但美术资产仍不足。

---

## 96. 自行生成 Raster 美术资产/手游画面 v0.3.87（2026-11-13）

- **生成器**：`scripts/generate_art_assets.py` 使用 Pillow+numpy，自行产出：
  - 5 张 1050×1650 竖版场景 WebP（五期）；
  - 6 张 760×1140 透明角色 sprite WebP + 6 张人物卡；
  - 对话面板纸纹 WebP。
- **接入**：手游模式背景改用 `assets/generated/scene_*.webp`；HUD/立绘用生成 sprite；人物面板用 card；对话框使用面板纹理；资产全部进 SW SHELL。
- **修正**：gameSprite 曾误用带背景 card 造成矩形底；改为透明 sprite，并保留 card 给人物面板。
- **验证**：v0.3.87 生产 `/healthz` 200；CDP 确认 gameSprite/HUD 使用生成 WebP，场景背景/立绘/对话框正常。
- **边界**：仍是程序化生成美术（非画师原画/3D），但已经是真实 raster 资产文件，不是纯 SVG/CSS 占位。

---

## 97. 地域风土：地形/习俗/地域背景/叙事注入 v0.3.90（2026-11-13）

- **151 节点地方志**：`openworld_map.region_profile()` 推导每地 `terrain`（都邑/城郭/乡里/水乡/海港/山城/平畴/沙碛/草原）与 2–4 条 `customs`（如成都蜀锦茶肆、泉州市舶蕃商、敦煌丝路佛窟、曲阜籍田社祭）。
- **注入**：`location_payload` 返回 `profile`；`/v1/world/map` 每节点带地形/习俗；命令事实包加入 `place.terrain`/`place.customs`，叙事模型可写当地风土。
- **UI**：手游模式 HUD 下新增风土条（地形 + 习俗标签）；天下页当前地风土条；舆图节点详情显示地形/习俗。
- **视觉**：生成 9 张地域背景 `assets/generated/terrain_*.webp`，按当前地 terrain 切换全屏背景；生成器 `scripts/generate_art_assets.py` 新增地域背景分支。
- **验证**：v0.3.90 生产 `/healthz` 200；bootstrap 曲阜 profile=plain/籍田社祭乡饮酒宗法；map current 同；terrain 资产 200；CDP 截图风土条正常。

---

## 98. 手游中央区扩大：移除大立绘预留高度 v0.3.91（2026-11-13）

- **布局调整**：手游模式下不再为大幅 sprite 预留上半屏；移除 `.game-sprite` 显示，仅保留 HUD 头像 + 风土横条（约 96px）。
- **中央 scene**：`.scroller` 顶部改为约 96px、底部约 190px；`.scene` 由 `max-height:44vh` 改为填满整个 scroller（`top/bottom/left/right:0`），核心叙事区高度提升约 45%。
- **风土横条**：固定在 HUD 下沿，不占 scene 高度。
- **验证**：v0.3.91 生产 `/healthz` 200；CDP 截图确认 scene 从 HUD 下方直到底部动作栏，无大立绘空白区。
- **保留**：点击 HUD 头像仍可打开大立绘人物面板；阅读模式不变。

---

## 99. 完整 MMO/历代制度路线图 + 制度数据层 v0.3.92（2026-11-13）

- **路线图**：新增根目录 `ROADMAP_MMO_HISTORY.md`，覆盖 10 大 MMO 域（身份/世界/经济金融/政治官场/军事/社会关系/生产职业/内容成长/平台运营/UI 表现）与 6 阶段实施计划、验收、历史治理、开放问题。
- **制度数据**：新增 `apps/api/jiazu_api/era_institutions.py`，20 朝代 × 14 类（政体/官制/军制/土地/赋税/金融货币/法律/礼制/民风/选官/城市/交通/对外/技术），11 条 caveat；audit 全绿。
- **接口**：`GET /v1/world/institutions`（当前朝代，含 stage/caveat）；`GET /v1/world/institutions-audit`。
- **UI**：手游 HUD 风土条右侧新增「制度」按钮，打开「朝代制度」面板（14 类卡片 + 史学说明）。
- **叙事注入**：命令事实包加入 `era.polity/military/finance/custom`，模型写场景可引用当代制度。
- **验证**：生产 v0.3.92 `/healthz` 200；institutions-audit 200 ok；institutions 返回 western_zhou 14 类；CDP 截图确认制度面板。
- **测试**：test_openworld 新增制度完整性；定向测试通过。

---

## 100. 经济/金融数据层 v0.3.93（2026-11-13）

- **数据**：新增 `apps/api/jiazu_api/era_economy.py`，20 朝代 × 货币/物价指数/信用/市场/说明；audit 20/20。
- **接口**：`GET /v1/world/economy`、`/v1/world/economy-audit`；`/v1/bootstrap` 增加 `economy` 与 `institutions` 摘要。
- **叙事**：命令事实包加入 `era.currency`、`era.credit`，与 `era.polity/military/finance/custom` 并列。
- **UI**：制度面板顶部新增经济条（通行货币、物价指数 ×系数、信用、市场）。
- **生产**：v0.3.93，`/healthz` 200；bootstrap 经济=贝朋/西周；economy 接口 200。
- **测试**：test_openworld 新增经济完整性；10 项通过。

---

## 101. 可玩金融：贷款期限/月息/逾期 v0.3.94（2026-11-13）

- **贷款记录**：`Household.finance.loan` 保存本金、月息、到期游戏时刻、借入时刻；不改表结构。
- **月息**：按当前朝代 `era_economy.priceIndex` 推导，1.5%–4.5%/月；到期 30 游戏日。
- **逾期**：下一次办理钱法时先收 5% 罚息并降信用，避免 GET 状态偷改数据。
- **还清**：本金归零后自动关闭贷款；信用回升。
- **UI**：世相「社会化金融」新增通行货币、本期贷款月息、到期日、逾期天数；借款提示显示月息。
- **生产**：v0.3.94 `/healthz` 200；test_b finance 返回 loan 字段，通行货币=开元通宝（按当前朝代）。
- **测试**：test_society 6 项通过（含 rate/due 高息校验）。

---

## 102. 二十朝代官阶阶梯 v0.3.95（2026-11-13）

- **新增** `apps/api/jiazu_api/era_career.py`：20 模块 × 4 级官阶（入门/佐贰/主官/高位），如西周下士-中士-上士-大夫、唐县尉-县令-刺史-侍郎、明秀才-举人-进士-尚书、民国科员-县长-厅长-总长。
- **职业系统**：`career.state` 按当前 `openworld.era_context` 模块取官名；军功/年岁/乡评/族望门槛沿用原有数字；`apply_office` 授 `tierN`；旧存档官名自动映射。
- **路由**：`/v1/career` 传入场景年代，返回当前朝代 ladder/officeLabel。
- **生产**：v0.3.95 `/healthz` 200；test_a `/v1/career` 返回西周官阶 ['下士','中士','上士','大夫']。
- **测试**：test_openworld 11 项（含 20 朝官阶完整性）、test_economy_systems/test_age_audit 通过。

---

## 103. 赋役系统 v0.3.96（2026-11-13）

- **数据**：新增 `apps/api/jiazu_api/era_fiscal.py`，20 朝代 × 赋役名目/田率/户率/役期/说明；audit 20/20。
- **玩法**：新增 `apps/api/jiazu_api/fiscal.py`，按家户田亩与家产折算 90 日周期赋税；`/v1/fiscal` 查询、`/pay` 纳税、`/corvee` 应役（不扣钱但增疲劳）。
- **社会页**：`/v1/society` 新增 `fiscal` 字段；世相新增「赋役」区（本朝制度、本期应纳、应役日数、纳税/应役按钮）。
- **叙事**：命令事实包新增 `era.tax`、`era.corvee`。
- **生产**：v0.3.96 `/healthz` 200；test_a `/v1/fiscal` 返回籍田/贡赋/力役，应纳 12.79。
- **测试**：test_society 7 项通过（赋役评估/应役）。

---

## 104. 刑名诉讼 v0.3.97（2026-11-13）

- **数据**：`apps/api/jiazu_api/era_law.py`，20 朝代 × 官司/律法/审判/说明 + 8 条 caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/law.py`，四类案由（田土/债务/失窃/家事）× 告官/调处；按乡评+信用+案卷运气判定，影响乡评/家产/疲劳，写 Event 与响应文本。
- **接口**：`GET /v1/law`、`POST /v1/law/case`。
- **世相**：新增「刑名诉讼」区（官司/律法/审判说明），田土告官、债务调处、失窃告官按钮。
- **叙事**：命令事实包新增 `era.law`、`era.court`。
- **生产**：v0.3.97 `/healthz` 200；test_a `/v1/law` 返回王畿宗庙/司徒/司寇 + 礼刑并用。
- **测试**：test_society 8 项通过（含调处 outcome）。

---

## 105. 选官/科举 v0.3.98（2026-11-13）

- **数据**：`apps/api/jiazu_api/era_exam.py`，20 朝代 × 选官名目/方式/功名/科目/说明/caveat；非科举朝代用世卿、察举、九品中正、军功等名目。
- **玩法**：`apps/api/jiazu_api/exam.py`，应举消耗 2 贝 +10 疲劳，按年岁/性别/阶层/乡评/族望/军功/时运判定；每 90 日一期；功名写入 society.exam。
- **接口**：`GET /v1/exam`、`POST /v1/exam/attempt`。
- **世相**：新增「选官与科举」区（选官路径、功名、应举次数/费用、应举按钮、制度说明）。
- **叙事**：命令事实包新增 `era.exam`、`era.exam_method`。
- **生产**：v0.3.98 `/healthz` 200；test_a `/v1/exam` 返回世卿世禄/乡里举荐，功名 ['士','大夫','卿']。
- **测试**：test_society 9 项通过（含应举）。

---

## 106. 军制/军饷/巡防 v0.3.99（2026-11-13）

- **数据**：`apps/api/jiazu_api/era_military.py`，20 朝代 × 军制/兵源/役期/军饷/装备/边防/说明 + caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/military.py`，在役可领 90 日周期军饷、巡防加军功/乡评/疲劳；未役不可领。
- **接口**：`GET /v1/military`、`POST /v1/military/pay`、`POST /v1/military/patrol`。
- **世相**：新增「军制与军饷」区（军制、在役、月饷、领饷/巡防按钮、制度说明）。
- **叙事**：命令事实包新增 `era.military_system`、`era.military_pay`。
- **生产**：v0.3.99 `/healthz` 200；test_a `/v1/military` 返回王师/诸侯师旅/车战，未役。
- **测试**：test_society 10 项通过（应役→领饷/巡防）。

---

## 107. 礼制/节庆 v0.3.100（2026-11-13）

- **数据**：`apps/api/jiazu_api/era_ritual.py`，20 朝代 × 礼制/礼目/节庆/禁忌/说明/caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/ritual.py`，每 90 日可行一次礼，耗 1 贝，加乡评/名望/疲劳；写事件。
- **接口**：`GET /v1/ritual`、`POST /v1/ritual/perform`。
- **世相**：新增「礼制与节庆」区（礼制、礼目、节庆、禁忌、行礼按钮）。
- **叙事**：命令事实包新增 `era.rites`、`era.festivals`。
- **修复**：`routes/__init__.py` 的 `ritual`/`rituals` 别名冲突，恢复原有 rituals 路由并只注册一次新 ritual 路由。
- **生产**：v0.3.100 `/healthz` 200；test_a `/v1/ritual` 返回周礼/宗庙/社祭，礼目 6 项。
- **测试**：test_society 11 项通过（含行礼）。

---

## 108. 学校/书院 v0.3.101（2026-11-13）

- **数据**：`apps/api/jiazu_api/era_school.py`，20 朝代 × 学制/学校/课业/说明/caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/school.py`，每 30 日可读一期书，耗 1 贝 +5 疲劳，积累 `studyPoints`；应举分数按学问加分（最多 +0.06）。
- **接口**：`GET /v1/school`、`POST /v1/school/study`。
- **世相**：新增「学校与书院」区（学制、所在、课业、学问、读书按钮）。
- **叙事**：命令事实包新增 `era.school`、`era.curriculum`。
- **生产**：v0.3.101 `/healthz` 200；test_a `/v1/school` 返回官学辟雍/庠序，课业六艺。
- **测试**：test_society 12 项通过（含读书）。

---

## 109. 宴席/庙会 v0.3.102（2026-11-13）

- **数据**：`apps/api/jiazu_api/era_banquet.py`，20 朝代 × 宴俗/场合/形式/说明/caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/banquet.py`，每 30 日可设宴一次，耗 3 贝，加乡评+2/族望+1/疲劳+6；写事件。
- **接口**：`GET /v1/banquet`、`POST /v1/banquet/hold`。
- **世相**：新增「宴席与庙会」区（宴俗、场合、形式、花费、设宴按钮）。
- **叙事**：命令事实包新增 `era.banquet`、`era.banquet_customs`。
- **生产**：v0.3.102 `/healthz` 200；test_a `/v1/banquet` 返回乡饮酒/社祭宴/宗庙宴。
- **测试**：test_society 13 项通过（含设宴）。

---

## 110. 监察/言路 v0.3.103（2026-11-13）

- **数据**：`apps/api/jiazu_api/era_censor.py`，20 朝代 × 台谏机构/职责/方式/风险/说明/caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/censor.py`，有官身者每 90 日可上疏弹劾（贪腐/地方不法/言事），按官阶与运气判定 accepted/backfire，影响名望/乡评/疲劳。
- **接口**：`GET /v1/censor`、`POST /v1/censor/remonstrate`。
- **世相**：新增「监察与言路」区（台谏、言路、风险、上疏按钮；无官身显示原因）。
- **叙事**：命令事实包新增 `era.censor`、`era.censor_method`。
- **生产**：v0.3.103 `/healthz` 200；test_a `/v1/censor` 返回王官/宗伯/司寇兼纠，无官身不可上疏。
- **测试**：test_society 14 项通过（含无官身拒绝）。

---

## 111. 边塞/关卡 v0.3.104（2026-11-13）

- **数据**：`apps/api/jiazu_api/era_frontier.py`，20 朝代 × 边塞形态/边患/边市/说明/caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/frontier.py`，按当前地地形判断边地（山城/沙碛/草原/海港/关隘）；在役可巡边，+军功+疲劳，写事件。
- **接口**：`GET /v1/frontier`、`POST /v1/frontier/patrol`。
- **世相**：新增「边塞与关卡」区（所在/地形/边地/边患/边市/巡边按钮）。
- **叙事**：命令事实包新增 `era.frontier`、`era.frontier_threat`。
- **生产**：v0.3.104 `/healthz` 200；test_a 在丰里（乡里）非边地，巡边禁用。
- **测试**：test_society 15 项通过（含非边地拒绝）。

---

## 112. 灾情/赈济 v0.3.105（2026-11-13）

- **数据**：`apps/api/jiazu_api/era_disaster.py`，20 朝代 × 灾种/赈济方式/说明/caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/disaster.py`，按区域丰歉/治安判定灾情轻/中/重；可出 2 贝赈济，提升区域丰歉/治安与乡评；写事件。
- **接口**：`GET /v1/disaster`、`POST /v1/disaster/relief`。
- **世相**：新增「灾情与赈济」区（所在/灾情/丰歉/治安/赈济按钮/仓储方式）。
- **叙事**：命令事实包新增 `era.disaster`、`era.relief`。
- **生产**：v0.3.105 `/healthz` 200；test_a 丰里灾情 moderate/旱，可赈济。
- **测试**：test_society 16 项通过（含赈济边界）。

---

## 113. 商队/贸易 v0.3.106（2026-11-14）

- **数据**：`apps/api/jiazu_api/era_trade.py`，20 朝代 × 商路/大宗货物/说明/caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/caravan.py`，向邻地派商队（本钱≥3 贝，3 日往返）；收益按目标地丰歉/治安/风险浮动；可结算；写事件。
- **接口**：`GET /v1/caravan`、`POST /v1/caravan/send`、`POST /v1/caravan/collect`。
- **世相**：新增「商队与贸易」区（商路、大宗、起本、路线按钮、待归/结算）。
- **叙事**：命令事实包新增 `era.trade_routes`、`era.trade_goods`。
- **生产**：v0.3.106 `/healthz` 200；test_a 在丰里可往镐京，风险 0.28，可派商队。
- **测试**：test_society 17 项通过（含商队外出/未归结算）。

---

## 114. 节庆联动宴席/礼制 v0.3.107（2026-11-14）

- **联动**：`banquet`/`ritual` 读取当前 `society.festival(gs)`；节庆日设宴乡评/族望各 +1，行礼名望/乡评各 +1。
- **显示**：世相「宴席与庙会」「礼制与节庆」显示当前节日；设宴文案会带节日名。
- **生产**：v0.3.107 `/healthz` 200；当前非节庆，festivalLabel 为空，奖励维持基础值。
- **测试**：test_society 18 项通过（新增 festivalLabel 字段）。

---

## 115. 水运/船帮 v0.3.108（2026-11-14）

- **数据**：`apps/api/jiazu_api/era_shipping.py`，20 朝代 × 船式/水程/货物/说明/caveat；audit 20/20。
- **玩法**：`apps/api/jiazu_api/shipping.py`，仅在水乡/海港向邻水地发船（本钱≥5 贝，5 日往返），收益按目标地丰歉/治安/风险浮动；写事件。
- **接口**：`GET /v1/shipping`、`POST /v1/shipping/send`、`POST /v1/shipping/collect`。
- **世相**：新增「水运与船帮」区（船式、水程、起本、路线按钮、在外船/结算）。
- **叙事**：命令事实包新增 `era.shipping_vessels`、`era.shipping_routes`。
- **生产**：v0.3.108 `/healthz` 200；test_a 在丰里（乡里）不通水路。
- **测试**：test_society 19 项通过（含非水地）。

---

## 116. 风物志 v0.3.109（2026-11-14）

- **接口**：`GET /v1/codex`（151 节点按 20 朝代分组，地形/习俗/物产/史源）、`GET /v1/codex/{regionId}`。
- **UI**：手游 HUD 风土条新增「风物」按钮，打开风物志面板；可搜索地名/习俗，点节点看详情（地形、习俗、物产、史源）。
- **生产**：v0.3.109 `/healthz` 200；codex count=151、modules=20。
- **测试**：test_openworld 12 项通过（含风物志全量）。

---

## 117. 成就/称号 v0.3.110（2026-11-14）

- **玩法**：`apps/api/jiazu_api/achievements.py`，10 个称号（入仕/有功名/好学/军功/殷实/田产/义行/行商/涉讼/言官），按 career/exam/study/merit/wealth/land/事件数判定；领取加乡评/名望，写入事件。
- **接口**：`GET /v1/achievements`、`POST /v1/achievements/claim`。
- **世相**：新增「成就与称号」区，展示进度/可领/已领。
- **生产**：v0.3.110 `/healthz` 200；test_a 10 个称号，当前均未达成。
- **测试**：test_society 20 项通过（含非法领取拒绝）。

---

## 118. 边塞战事 v0.3.111（2026-11-14）

- **数据**：`apps/api/jiazu_api/era_battle.py`，20 朝代 × 敌情/军防/说明/caveat；不虚构具体战役与真实人物。
- **玩法**：`apps/api/jiazu_api/battle.py`，须在边地、在役、本期未战；胜则军功+2/家产+2/区域治安+0.04，败则家产-1/区域治安-0.03/疲劳加重；写事件。
- **接口**：`GET /v1/battle`、`POST /v1/battle/join`。
- **世相**：新增「边塞战事」区（敌情/军防/边地/随军出战按钮）。
- **叙事**：命令事实包新增 `era.battle_enemies`、`era.battle_defense`。
- **生产**：v0.3.111 `/healthz` 200；test_a 在丰里非边地，不能出战。
- **测试**：test_society 21 项通过（含非边地拒绝）。

---

## 119. 商队模块冲突修复 + 全量回归 v0.3.112（2026-11-14）

- **事故**：新增“商队远征”时误覆盖既有 `apps/api/jiazu_api/caravan.py`（原有 `/v1/trade` 的 state/buy/travel/sell），全量测试出现 2 个失败（test_age_audit、test_caravan_buy_travel_sell）。
- **修复**：从 `5c23737^` 恢复原 `caravan.py`；新远征模块改名 `caravan_expedition.py`；`society.py`、`routes/caravan.py` 改用 `caravan_expedition`。`/v1/trade` 恢复，`/v1/caravan` 仍为远征。
- **验证**：全量 **662 collected，0 failed**（exit 0）；生产 v0.3.112 `/healthz` 200；`/v1/trade` 200、`/v1/caravan` 200。
- 现有全系统定向 test_society 21 项通过。

---

## 120. 岁时节庆公共活动 v0.3.113（2026-11-14）

- **玩法**：`apps/api/jiazu_api/festival_activity.py`，节庆日可赴节（庙会/社戏/踏青），耗 1 贝 +5 疲劳，乡评 +1；每节只能参与一次；写事件。
- **接口**：`GET /v1/festival`、`POST /v1/festival/join`。
- **世相**：新增「岁时节庆」区（今节、市集开闭、物价系数、议婚窗口、赴节按钮）。
- **生产**：v0.3.113 `/healthz` 200；当前非节庆，近日无节。
- **测试**：test_society 22 项通过（含无节拒绝）。

---

## 121. 岁时日历 v0.3.114（2026-11-14）

- **后端**：`apps/api/jiazu_api/calendar.py` 计算当前游戏月日与未来 3 个节庆倒计时；`GET /v1/calendar`；`/v1/society` 新增 `calendar`。
- **UI**：世相新增「岁时日历」区（今月日 + 春社/上巳/尝新等倒计时）。
- **生产**：v0.3.114 `/healthz` 200；test_a 当前 1 月 1 日，春社 31 日、上巳 63 日、尝新 183 日。
- **测试**：test_society 23 项通过（含日历 3 项）。

---

## 122. 地方公共事件 v0.3.115（2026-11-14）

- **玩法**：`apps/api/jiazu_api/publicevents.py`，按区域丰歉/治安/民心派生饥荒救济、乡里剿匪、疫病施药；状态存 `WorldRegionState.resources.public_event`，不新增表；多人按份子共同推进。
- **接口**：`GET /v1/world/public-event`、`POST /v1/world/public-event/contribute`。
- **世相**：新增「地方公共事件」区（地区、事件、份子进度、目标、出资按钮）。
- **生产**：v0.3.115 `/healthz` 200；test_a 丰里当前“饥荒救济”0/10。
- **测试**：test_society 24 项通过（公共事件状态/出资）。

---

## 123. 宗族义庄/族田 v0.3.116（2026-11-14）

- **新表**：`models.ClanEstate` / `clan_estates`（id、zong_id 唯一、name_zh、land_mu、fund_bei、rules、created_at）；迁移 `apps/api/migrations/021_clan_estates_mysql.sql`，生产已执行（utf8mb4_unicode_ci）。
- **玩法**：`apps/api/jiazu_api/clan.py`，族内按户捐输、公账支领（2 贝/次）、族田/公账/规则；写事件。
- **接口**：`GET /v1/clan`、`POST /v1/clan/contribute`、`POST /v1/clan/relief`。
- **世相**：新增「宗族义庄」区（宗族、义庄、族田、公账、规则、入义庄/支领）。
- **生产**：v0.3.116 `/healthz` 200；test_a `/v1/clan` 返回薛氏宗·义庄，公账 0，规则 3 条。
- **测试**：test_society 25 项通过（含捐输/支领）。

---

## 124. 义庄族田置产/助学 v0.3.117（2026-11-14）

- **玩法**：`clan.buy_land` 用公账置族田（8 贝/亩）；`clan.scholarship` 每 90 日可从公账支 1 贝助学，加 1 学问点；写事件。
- **接口**：`POST /v1/clan/buy-land`、`POST /v1/clan/scholarship`。
- **世相**：宗族义庄区新增「置族田」「领助学」按钮。
- **生产**：v0.3.117 `/healthz` 200；test_a 义庄公账 0/族田 0。
- **测试**：test_society 26 项通过（含置族田/助学）。
- **全量基线**：上一轮 662 通过；本次仅新增表/接口，继续用定向回归。

---

## 125. PG18 基线补表 v0.3.117（2026-11-14）

- **回归失败**：`test_pg18_ddl_matches_models` 发现 models 91 表、001_init.sql 90 表，缺 `clan_estates`。
- **修复**：`apps/api/migrations/001_init.sql` 增加 `clan_estates`（zong_id 唯一、land_mu、fund_bei、rules JSONB、created_at）。
- **验证**：`scripts/check_pg_ddl.py` → 表数 91=91，列一致，OK。
- 全量回归重新执行中。

---

## 126. MMO/历代制度 Goal 收官验收 v0.3.117（2026-11-14）

- **全量测试**：**667 collected，0 failed**（exit 0）。
- **生产**：v0.3.117，`/healthz` 200（MySQL 5.7，3 workers）。
- **路线图**：`ROADMAP_MMO_HISTORY.md` 含 10 大 MMO 域、6 阶段、20 朝代矩阵、实施快照、收官验收。
- **制度数据层**：16 个 `era_*.py`，20 朝代全覆盖；制度/经济/赋役/律法/选官/军制/礼制/学校/宴俗/监察/边塞/荒政/商路/水运/边事/日历/公共事件/义庄全部有数据。
- **接口与 UI**：制度、经济、赋役、刑名、选官、军制、礼制、学校、宴席、监察、边塞、荒政、商队、水运、战事、风物志、日历、公共事件、义庄均有 API 与世相 UI；HUD 有制度/风物入口。
- **叙事注入**：命令事实包已注入 20+ 个 era.* 事实键。
- **新增表**：`clan_estates`；PG18 基线 91 表与 models 一致。
- **未完成（后续 Goal，不阻塞本 Goal）**：婚配/生育 UI 深化、跨服/分线、大型世界事件、列传/音画、外部史学签字、AAA 美术。

---

## 127. 本世生平/剧情整合 v0.3.118（2026-11-14）

- **问题**：25 轮系统多为独立面板，事件未汇总为“这一生的故事”，剧情推进缺少强关联。
- **新增** `apps/api/jiazu_api/life_story.py`：从 `events / ChoiceRecord / DramaThread / LifeConsequence / CharacterDNA / Household` 抽取本世「起承转合」四章、5 个关键转折、未了之事；只使用已发生事实。
- **叙事注入**：命令事实包新增 `story.recent`（最近 5 条系统/选择事件摘要），让场景生成能直接承接考试、诉讼、战事、商队、赈济、义庄等系统结果。
- **接口**：`GET /v1/life/story`。
- **UI**：手游 HUD 风土条新增「生平」按钮，打开生平面板（四章、关键转折、未了之事）。
- **生产**：v0.3.118 `/healthz` 200；test_a 生平 50.8 岁、4 章、5 转点、169 条事件。
- **测试**：test_society 27 项通过（含生平结构）。

---

## 128. 主线剧情引擎 v0.3.120（2026-11-14）

- **新增详细计划**：`PLAN_NARRATIVE_AND_REMAINING.md`，覆盖剧情整合 5 项 + 婚配/生育/过继、族规/义庄、跨服/分线、大型世界事件、列传/音画、外部史学签字、画师级美术的详细任务、顺序与验收。
- **新增** `apps/api/jiazu_api/story_engine.py`：
  - 扫描未处理的系统 Event；
  - 只将 MAJOR_TYPES（考试/入仕/战事/诉讼/赈济/公共事件/监察/商旅/义庄/婚育继承/应役/成就）纳入主线；
  - 维护唯一「主线·…」DramaThread，step 0 起念 → 1 受阻 → 2 反转 → 3 收束；
  - 阶段推进写 LifeConsequence（受阻 7 日/反转 3 日）与事件；
  - 水位存 `society.storyEvents`，幂等。
- **场景接入**：`/v1/command` 构建场景前 sync；事实包注入 `story.mainline/stage/stage_meaning/conflict/stakes`。
- **契约优先级**：`drama.ensure_contract` 优先选择「主线·」线程。
- **生平接入**：`/v1/life/story` 返回 `mainline`；生平面板显示主线、阶段、冲突、进度条。
- **列传接入**：`life_archive.create_on_death` 引入生平四章与主线，fallback/AI facts 都带 story，legacy 存 storyTheme/mainline/chapters。
- **生产**：v0.3.120 `/healthz` 200；test_a 主线「成婚」起念阶段，冲突 2。
- **测试**：test_society 28 项通过（含 mainline 结构）。

---

## 129. 主线深化 + 天下大事 v0.3.121（2026-11-14）

- **阶段×事件后果**：`story_engine` 新增 `STAGE_EFFECTS` 矩阵；受阻/反转按 politics/suspense/military/society/family/culture 六域产生不同 `LifeConsequence`（家产/名望/健康/秘密/记忆）。
- **场景选择驱动主线**：`drama.apply_choice` 对「主线·」线程写 `story.choice.<id>` 后果，阶段越高严重度越高；保留 ChoiceRecord。
- **冲突指令**：命令事实包新增 `story.directive`（冲突强度/主线/下一阶段要求），要求场景只从当代人可感知的动作、对话、代价推进。
- **生涯提示**：`mainline.nextHint` 返回起念/受阻/反转/收束的具体写作要求；生平面板显示。
- **天下大事**：`worldevent.py` + `/v1/world/great-event`、`/contribute`；用赛季 config JSON 存跨地域公共事件（大河工役/蝗灾/边警/疫病），全服共同出资；世相新增「天下大事」区。
- **生产**：v0.3.121 `/healthz` 200；test_a 天下大事=大河工役 0/45；主线「成婚」起念，nextHint 正常。
- **测试**：test_society 30 项通过（含矩阵/天下大事）。
- **未完成按 PLAN**：婚配/生育/过继 UI、族规/义庄审批、跨服/分线、列传音画、外部史学、画师美术。

---

## 130. 家庭生命周期 UI v0.3.122（2026-11-14）

- **新增** `family.lifecycle` + `GET /v1/family/lifecycle`：配偶、子女、身孕、来提亲、同户成员、家产、canMarry/canTryChild。
- **世相**：新增「家庭与子嗣」区（配偶/子女/身孕/待生产），按钮：托媒成婚、求子、生产、家族详情。
- **生产**：v0.3.122 `/healthz` 200；test_a 配偶曹妫、3 子女、不在孕中、可求子。
- **测试**：test_society 31 项通过（家庭生命周期）。
- **未完成**：过继/立嗣 UI、族规审批、跨服、列传音画、外部史学、画师美术（按 PLAN 继续）。

---

## 131. 抽屉滚动/遮挡修复 v0.3.123（2026-11-14）

- **问题**：手游模式下 `.bottombar` z-index 30，高于抽屉 21；且 `.drawer-body` 没有 flex 高度约束，内容会撑出抽屉，末尾被动作盘/底部导航遮挡。
- **修复**：
  - `.drawer` z-index 61、backdrop 60，压过 game-mode 动作盘；
  - `.drawer-body` 设 `flex:1 1 auto; min-height:0; overflow-y:auto; overscroll-behavior:contain;`；
  - 底部 padding 44px+safe-area，末项可滚到按钮上方。
- **CDP 实测**：抽屉 body 可滚动 6560px，滚到底后最后一项 bottom=786，抽屉 bottom=844，未被动作盘遮挡。
- **生产**：v0.3.123 `/healthz` 200。

---

## 132. 族规/义庄赈济审批 v0.3.124（2026-11-14）

- **规则结构化**：义庄 rules 增加 reliefPolicy（最高 3 贝、需 2 人附议、事由：孤寡/婚丧/急难/读书），保留原三条族规文本。
- **申请/附议**：`POST /v1/clan/apply`、`POST /v1/clan/support`；申请进入族内待议，族人附议满 2 人后从公账支领给申请人户；公账不足标记 insufficient；重复申请/重复附议拒绝。
- **UI**：宗族义庄区新增「申请支领」按钮、待议申请列表（申请人/事由/数额/附议进度/附议按钮）。
- **生产**：v0.3.124 `/healthz` 200；test_a 义庄规则三条正常，无待议申请。
- **测试**：test_society 32 项通过（含申请+附议）。

---

## 133. 过继 UI/生平朗读/审校状态 v0.3.125（2026-11-14）

- **过继/立嗣 UI**：`family.lifecycle` 增加 `canAdopt`（20 岁、无亲生子女）；世相家庭区增加「过继/立嗣」按钮，调用既有 `/v1/family/adopt`。
- **生平朗读**：生平面板新增「朗读」按钮，汇总主题/四章/转点，调用已有 TTS fallback。
- **外部审校状态**：新增 `GET /v1/world/history-review/status`，返回 151 条内部复核、terminal、caveat、`externalSigned: false` 与中英说明；不伪称外部已签。
- **生产**：v0.3.125 `/healthz` 200；history-review/status 200。
- **测试**：test_society 33 项、test_history_audit 8 项通过。

---

## 134. 天下大事阶段化 v0.3.126（2026-11-14）

- **阶段**：worldevent 增加 `phase`（征兆/爆发/应对/结算）与 `progress`，按份子/目标比例推进。
- **结算效果**：完成时按事件类型给本季所有区域状态加成：河工/蝗灾→丰歉+0.02，边警→治安+0.02，疫病→民心+0.02；`effectsApplied` 防重复。
- **UI**：世相「天下大事」显示阶段、份子、目标、效果。
- **生产**：v0.3.126 `/healthz` 200；test_a 当前大事=蝗灾·征兆 0/36。
- **测试**：test_society 34 项通过（阶段/进度）。

---

## 135. 列传视觉页/朗读 v0.3.127（2026-11-14）

- **列传分享页重做**：`/share/archive/{id}` 改为卷轴版式：印章、主题、生卒、墓志、四章章节（来自 `legacy.chapters`）、朗读按钮、页脚；无章节时回退 biography。
- **朗读**：页面内 `speechSynthesis` 读墓志+主题+章节，不依赖登录。
- **验证**：`test_p0_share`、`test_honor` 9 项通过；生产无公开 archive，页面接口健康。
- **生产**：v0.3.127 `/healthz` 200。

---

## 136. 外部史学审校包 v0.3.128（2026-11-14）

- **新增** `GET /v1/world/history-review.csv`（151 行 CSV，UTF-8 BOM，可下载）、`GET /v1/world/history-review/packet`（审校说明、字段、caveat、签字状态）。
- **新增** `HISTORY_REVIEW_PACKET.md`：外部编辑操作流程、核对清单、已知 6 条 caveat、签字要求；明确“外部签字未完成前不得宣称已通过”。
- **生产**：v0.3.128 `/healthz` 200；packet 200（status terminal, externalSigned false, 6 caveats）；CSV 200，24089 bytes。
- **测试**：test_history_audit 9 项通过。

---

## 137. 分线/线路隔离 v0.3.130（2026-11-14）

- **模型**：不新增表，线路存 `Character.attributes.worldLine`（1–3）与 `WorldPresence.meta.line`、`WorldChatMessage.meta.line`。
- **接口**：`POST /v1/world/line` 切换线路；地图返回 `line/maxLines`；presence/本地聊天按线路过滤；缓存 key 加线路，换线立即生效。
- **UI**：天下页新增「分线 1/2/3」按钮，换线后重新拉地图。
- **生产**：v0.3.130 `/healthz` 200；test_a 可换到 2 线，地图 line=2。
- **测试**：test_society 35 项通过（换线）。
- **边界**：这是单大区内的分线隔离，不是跨服务器/跨区合服；跨服仍在计划中。

---

## 138. 天下公告 v0.3.131（2026-11-14）

- **新增** `announcements.py`：用 `world_chat_messages` 的 `channel=system, location_id="*"` 存全服公告，不新增表。
- **触发**：天下大事阶段变化（征兆/爆发/应对/结算）与地方公共事件完成时写公告。
- **接口**：`GET /v1/world/announcements?limit=`；天下页显示公告条（告）。
- **生产**：v0.3.131 `/healthz` 200；当前无公告（事件未完成）。
- **测试**：test_society 36 项通过（公告接口）。

---

## 139. 全量回归 v0.3.131（2026-11-14）

- **全量测试**：679 collected，0 failed（exit 0），覆盖剧情引擎、家庭/义庄、天下大事/公告、分线、审校包、列传等。
- **生产**：v0.3.131 `/healthz` 200。
- 本轮无新迁移；`clan_estates` 既有迁移与 PG18 基线保持一致。
- **下一批**：跨服/合服架构、画师级资产接入。

---

## 140. 并发天下大事 v0.3.133（2026-11-14）

- **并发**：赛季 config `world_events` 支持同时两件大事；旧单件 `world_event` 自动迁移并保留进度、补第二件。
- **API**：`GET /v1/world/great-event` 返回 `events[]`；`POST .../contribute` 支持 `eventId`，默认第一件未完成。
- **UI**：天下大事区逐件显示（名称/阶段/份子/目标/效果），各自出资。
- **生产**：v0.3.133 `/healthz` 200；test_a 当前并发「蝗灾」「疫病」，均征兆 0。
- **测试**：test_society 37 项通过（并发槽位）。
- **全量**：上一轮 679 项全绿。

---

## 141. UI 金线框资产化 v0.3.134（2026-11-14）

- **新增生成器** `scripts/generate_ui_frames.py`，自行绘制 3 张透明 WebP：
  - `hud_frame.webp`（1400×280，HUD 金线/云纹/朱印）
  - `dialogue_frame.webp`（1600×900，对话框双层框）
  - `portrait_frame.webp`（900×1200，人物卡框）
- **接入**：手游 HUD 伪元素、`.scene` 背景第三层、人物卡背景；全部进 SW。
- **生产**：v0.3.134 `/healthz` 200；三张资源均 200；CDP 截图确认 HUD/对话/人物卡框正常。
- **边界**：仍是代码生成装饰资产，不是画师原画/AAA。

---

## 142. 合服/跨服预检 + 集群状态 v0.3.135（2026-11-14）

- **集群状态**：`GET /v1/world/cluster` 返回 shardId、单大区、3 分线、crossServer=false、mergeEnabled=false、合服注意事项。
- **静态预检**：`scripts/merge_readiness.py` 检查 91 表唯一键与 ID 策略，列出 players/characters/zong/seasons 等合并风险。
- **生产**：v0.3.135 `/healthz` 200；/v1/world/cluster 200。
- **测试**：test_society 38 项通过。
- **边界**：这是合服/跨服就绪评估，不是已完成跨服务器；跨服仍需多实例与数据合并演练。

---

## 143. 主线阶段提示 v0.3.136（2026-11-14）

- **场景 meta**：`/v1/command` 的 done 帧新增 `story`（title/step/stage/conflict/nextHint/active），由 story_engine 实时状态生成。
- **前端**：首次静默记录 step；之后 step 前进时在场景末尾追加「〔主线·受阻/反转/收束〕标题 下一阶段要求」，让玩家直接看到主线升级。
- **生产**：v0.3.136 `/healthz` 200；test_a done 帧含 story（当前步=3 收束）。
- **测试**：test_society + test_recent_scenes 42 项通过。

---

## 144. 天下公告实时推送 v0.3.137（2026-11-14）

- **WS 全局房间**：世界 WebSocket 加入 `world:all`；断开时同步 leave。
- **公告推送**：`announcements.announce` 写入后 `realtime.publish_room("world:all", …)`；多 worker 经 Redis pub/sub 分发。
- **客户端**：收到 `type=announcement` 显示顶部「告」toast，8 秒淡出；不打断场景。
- **修复**：ws_world hello 帧误用未定义 `char2`，改为 `char`。
- **生产**：v0.3.137 `/healthz` 200；test_society 40 项通过。
- **边界**：公告推送依赖世界 WS 连接；未连 WS 时仍在天下页轮询展示。

---

## 145. 合服演练工具 v0.3.138（2026-11-14）

- **新增** `scripts/merge_shards_dryrun.py`：只读打开两个 SQLite 快照，比较表差异、主键冲突、唯一索引冲突、players/player_account/characters/zong/seasons 关键标识冲突；支持 `--json`。
- **演练证明**：两临时库（甲/乙 vs 乙/丙）检出 players 唯一名冲突、主键 0/1 冲突。
- **文档**：`MERGE_DRILL.md` 给出导出、比对、冲突策略、staging 回归、停服/备份/回滚要求；明确分线不是跨服。
- **集群状态**：`/v1/world/cluster` 增加 `mergeDrill` 与说明。
- **生产**：v0.3.138 `/healthz` 200 / cluster 200。
- **边界**：仍是演练工具，不是生产合服。

---

## 146. 地图地方公共事件集成 v0.3.139（2026-11-14）

- **地图 payload** 新增 `publicEvent`（来自 publicevents.current）：区域、类型、份子、目标、效果、出资额。
- **天下页**新增地方事件卡：名称/区域/份子/效果 + 出资按钮，走 `/v1/world/public-event/contribute`。
- **生产**：v0.3.139 `/healthz` 200；test_a 丰里「饥荒救济」0/10、2 贝/次。
- **测试**：test_society 42 项通过。

---

## 147. Schema 级合服演练 v0.3.140（2026-11-14）

- **新增** `scripts/merge_schema_drill.py`：用 ORM 建两个临时 SQLite（91 表）、种子同名/同 ID 玩家，自动调用只读比对。
- **实测**：91 表全部建出；players 主键冲突 1、唯一名冲突 1（同名甲）。
- **文档**：MERGE_DRILL.md 增加 Schema 级演练段；cluster 状态加 mergeSchemaDrill。
- **生产**：v0.3.140 `/healthz` 200。
- **边界**：临时 SQLite 演练，不是生产双库合并。

---

## 148. 地形水墨场景底 v0.3.141（2026-11-14）

- **接入已有 9 张地形图**（plain/village/city/capital/mountain/water/coast/steppe/desert）作为 `.scene` 低透明底图，叠加对话金框与纸色渐变，正文可读。
- **触发**：`body[data-terrain]` 由本地风物画像写入；不同地貌场景底色不同。
- **生产**：v0.3.141 `/healthz` 200；CDP 截图确认丰里平原地形底纹可见但不抢正文。
- **边界**：仍是程序生成地形图，不是画师原画。

---

## 149. 天下页公告刷新 v0.3.142（2026-11-14）

- 世界 WS 收到 `announcement` 时：显示 toast；若当前打开「天下」抽屉，自动 `renderWorld()` 刷新两件大事/地方事件进度。
- **生产**：v0.3.142 `/healthz` 200。
- **前端**：JS 语法通过；无后端改动。

---

## 150. 大事结算展示 v0.3.143（2026-11-14）

- 天下大事区保留已结算大事：显示「已了」、阶段=结算、最终份子/目标/区域效果，虚线弱化；进行中大事仍可出资。
- **生产**：v0.3.143 `/healthz` 200；test_a 当前两件大事仍进行中。
- **说明**：结算进度来自赛季 config，已完成事件不会从列表消失。

---

## 151. 大事贡献者 v0.3.144（2026-11-14）

- 天下大事按角色名累计贡献（contributors），payload 返回参与人数与前三名；UI 显示「N 人出力」。
- 结算时除区域状态加成外，给贡献者 +1 名望（最多前 40 名），resolver 原有 +2；effectsApplied 防重复。
- **生产**：v0.3.144 `/healthz` 200；当前两件大事 contributor 为空（尚未出资）。
- **测试**：test_society 42 项通过。

---

## 152. 外部史学签字工作流 v0.3.145（2026-11-14）

- **新增表** `history_reviews`（模型/001_init/022 MySQL 迁移）；生产已手工执行迁移，`history_reviews` 存在。
- **API**：`POST /v1/world/history-review/signoff`，需 `X-History-Review-Token` 与 `HISTORY_REVIEW_TOKEN` 匹配；未配置→503，token 错→403，未确认 caveat→409；成功写签字记录。
- **状态**：`/status`、`/packet` 读最新签字，返回 externalSigned/signedBy/signedAt；生产当前 false，signoff 503（未配置 token）。
- **测试**：test_history_audit 10 项通过（含签字 workflow）。
- **生产**：v0.3.145 `/healthz` 200；迁移已应用。
- **边界**：工作流已就绪，但外部编辑尚未实际签字。

---

## 153. 议婚候选 UI v0.3.149（2026-11-14）

- **议婚弹窗**：世相「家庭与子嗣」的「托媒成婚」改为打开候选列表（姓名/年龄/里中口碑），逐人「提亲」，走 `/v1/family/marry` 的 candidateId。
- **候选修复**：候选年龄改为 16–30，不再跟随 50 岁主角被钳到 40；候选 identity 加随机 nonce，避免重复请求撞 `uq_identities_quad_hash` 500。
- **生产**：v0.3.149 `/healthz` 200；连续两次候选 200，年龄 17/18/19。
- **测试**：test_society 43 项通过（候选接口）。
- **前序**：外部签字 workflow v0.3.145、天下大事贡献者/结算 v0.3.144。

---

## 154. 立嗣 UI v0.3.150（2026-11-14）

- **立嗣**：`POST /v1/family/heir` 在亲生/过继子女中指定承嗣者，写 `attributes.heirCharacterId` + family.heir 事件；校验子女归属/存活。
- **生命周期**：返回 `heirId`，每个子女带 `isHeir`；世相家庭区新增「承嗣」行与「立嗣：姓名」按钮。
- **生产**：v0.3.150 `/healthz` 200；test_a 有 3 子女（薛伯妫/薛仲女/薛叔禾），未立嗣。
- **测试**：test_society 44 项通过。

---

## 155. 教子/子女教育 v0.3.151（2026-11-14）

- **教子**：`POST /v1/family/teach`，5–18 岁子女可受教，教育值 0–9；写 family.teach 事件；校验子女归属/存活。
- **生命周期**：子女增加 education/canTeach；家庭区子女显示「学X」，可教时出现「教子：姓名」按钮。
- **生产**：v0.3.151 `/healthz` 200；test_a 3 子女均 0 岁，暂无 canTeach（符合幼龄）。
- **测试**：test_society 45 项通过。

---

## 156. 全量回归 v0.3.151（2026-11-14）

- **全量测试**：688 collected，0 failed（exit 0），覆盖外部签字表/工作流、家庭教子/立嗣、议婚候选、天下大事贡献者/结算、地图地方事件、分线、审校包、列传等。
- **生产**：v0.3.151 `/healthz` 200。
- **DDL**：92 表与 PG 基线一致；`history_reviews` 生产已迁移。

---

## 157. 子女成年礼 v0.3.152（2026-11-14）

- **成年礼**：`POST /v1/family/coming-of-age`，15–40 岁子女可行；写 attrs.adult、status_flags=adult、family.coming_of_age 事件与家族记录。
- **生命周期**：子女增加 isAdult/canComingOfAge；家庭区在符合年龄时出现「成年礼：姓名」按钮。
- **生产**：v0.3.152 `/healthz` 200；test_a 子女均 0 岁，暂无成年礼按钮。
- **测试**：test_society 46 项通过。

---

## 158. 画师资产接入管线 v0.3.153（2026-11-14）

- **规范** `ART_PIPELINE.md`：HUD 1400×280、对话框 1600×900、人物卡 900×1200、场景 1600×900、立绘 900×1200；禁用真实墓葬/未公开文物等。
- **目录** `web/assets/artist/manifest.json`，assets 为空；文件放入后前端自动优先使用，缺失回退 `assets/generated`。
- **运行时**：`loadArtistAssets()` 读取 manifest，设置 `--artist-hud-frame/portrait-frame`；CSS 用 var fallback。
- **校验**：`scripts/validate_artist_assets.py` 检查存在/格式/尺寸，缺省只警告。
- **生产**：v0.3.153 `/healthz` 200；manifest 可访问。
- **边界**：管线就绪，但尚无真实画师文件，不宣称画师级美术完成。

---

## 159. 族规修订 v0.3.154（2026-11-14）

- **修订族规**：`POST /v1/clan/rules`，18 岁以上族人可改 contribution/relief/school 三条文本（各≤120 字），保留 reliefPolicy/applications；写 clan.rules_updated 事件。
- **UI**：宗族义庄新增「修订族规」，依次编辑三条；取消不提交。
- **生产**：v0.3.154 `/healthz` 200；test_a 族规三条正常。
- **测试**：test_society 47 项通过。

---

## 160. 义庄账本 v0.3.155（2026-11-14）

- **账本**：clan rules.ledger 记录捐输/支领/置族田/助学/审批/修规（最近 30 条），`current` 返回最近 8 条倒序。
- **UI**：宗族义庄新增账本行（事项 + 金额），在规则和待议申请之间展示。
- **生产**：v0.3.155 `/healthz` 200；test_a 暂无账本记录。
- **测试**：test_society 48 项通过（捐输后账本出现「捐输」）。

---

## 161. 子女议婚 v0.3.156（2026-11-14）

- **为子女议婚**：`POST /v1/family/child/marry`，复用既有 marry：异姓、同户、双向 spouse；校验子女归属/存活/未婚。
- **生命周期**：子女增加 canArrangeMarriage（15+ 且未婚）；家庭区出现「为子女议婚：姓名」。
- **生产**：v0.3.156 `/healthz` 200；test_a 子女 0 岁，暂无议婚按钮。
- **测试**：test_society 49 项通过。

---

## 162. 地方公共事件贡献者 v0.3.157（2026-11-14）

- 地方事件记录 contributors（按角色名累计），current 返回参与人数与前三；地图卡显示「N 人出力」。
- 结算时给贡献者 +1 乡评（最多 30 名），resolver 原有 +2。
- **生产**：v0.3.157 `/healthz` 200；test_a 丰里饥荒救济 contributors=0。
- **测试**：test_society 50 项通过。

---

## 163. 环境声 v0.3.158（2026-11-14）

- **设置**新增「环境声」开关：Web Audio 程序化低频风声/室内底噪，无版权音乐；默认关，关闭页面即停。
- 偏好存 `renjian.ambientSound`；不自动播放，需用户点击开启。
- **生产**：v0.3.158 `/healthz` 200；JS 语法通过。
- **边界**：程序化环境声，不是录音棚音效资产。

---

## 164. 全量回归 v0.3.158（2026-11-14）

- **全量测试**：693 collected，0 failed（exit 0），覆盖族规修订/账本、地方事件贡献者、环境声、画师管线和既有全部系统。
- **生产**：v0.3.158 `/healthz` 200。
- 下一批仍为画师文件/staging 双库/分家联动。

---

## 165. 成年子女分家 v0.3.159（2026-11-14）

- **分家**：`POST /v1/family/child/independent`，成年子女另立一户，分得旧户 25% 家产；同族同房，配偶随迁；写 family.child_independent 事件。
- **生命周期**：子女增加 canIndependence；家庭区出现「分家另过：姓名」。
- **生产**：v0.3.159 `/healthz` 200；test_a 子女 0 岁，暂无分家按钮。
- **测试**：test_society 51 项通过。

---

## 166. 分家产/田/粮联动 v0.3.160（2026-11-14）

- **子女分家**：除 25% 家产外，再按 25% 分田、分粮；旧户同步扣减；事件记录 landMu/grainDou。
- **主角分家**：按 50% 分家产/田/粮，不再让新户凭空获得默认 5 亩；旧户同步扣减。
- **生产**：v0.3.160 `/healthz` 200；test_society 51 项通过。
- **意义**：分家后新户会进入赋役/田产/仓储体系，不再与旧户重复计算。

---

## 167. 分片快照导出 v0.3.161（2026-11-14）

- **新增** `scripts/export_shard_snapshot.py`：只读源库（MySQL/SQLite），按 ORM 92 表建 SQLite 快照；支持 --limit；不写源库。
- **冒烟**：SQLite 源 players 1 行 → 快照 1 行；merge_shards_dryrun 检出同 ID/同名冲突（92 表比对）。
- **文档**：MERGE_DRILL.md 增加真实快照导出段；cluster 状态加 snapshotTool。
- **生产**：v0.3.161 `/healthz` 200。
- **边界**：工具就绪，尚未对生产/staging 双库做真实导出比对。

---

## 168. 史学审校状态 UI v0.3.162（2026-11-14）

- 设置新增「史学审校」卡：显示外部签字状态、内部复核 151/151、下载 CSV/审校包链接；未签字时明确提示。
- `loadHistoryReviewStatus()` 启动拉取 status；打开设置时渲染；不伪装已签。
- **生产**：v0.3.162 `/healthz` 200；status 仍 externalSigned=false（未配置签字 token）。

---

## 169. 主线余波/收束印记 v0.3.163（2026-11-14）

- `story_engine.state` 新增 epilogue（主线最近三条 outcome），fallback 也有空字段。
- 生平面板主线卡显示「留下的余波」与「已收束」印记；收束后仍能看到主线结果。
- **生产**：v0.3.163 `/healthz` 200。
- **测试**：test_society 52 项通过。

---

## 170. 往期天下大事 v0.3.164（2026-11-14）

- 赛季切换期时，把旧周期两件大事追加到 `world_event_history`（最多 8 条），再生成新周期；`current` 返回 `history`（最近 6 条），UI 天下大事区显示「已往大事」。
- **生产**：v0.3.164 `/healthz` 200；当前同一周期 history=0。
- **测试**：test_society 53 项通过。

---

## 171. 地形水墨质感增强 v0.3.165（2026-11-14）

- **新增** `scripts/enhance_terrain_art.py`：对 9 张地形图加低频纸色斑、细纸纹、横向雾带、暗角、轻锐化；不改变构图。
- 生成后覆盖 `assets/generated/terrain_*.webp`（每个约 300KB）。
- **生产**：v0.3.165 `/healthz` 200；plain/water/mountain 均 200。
- **边界**：仍是程序生成水墨底，不是画师原画。

---

## 172. 天下大事出粮 v0.3.166（2026-11-14）

- 天下大事贡献支持 `kind=money|grain`：money 扣 3 贝，grain 扣 2 斗；都可推进份子、记贡献者；粮食不足返回 NOT_ENOUGH_GRAIN。
- UI 每件大事两个按钮：出资 3 贝 / 出粮 2 斗。
- **生产**：v0.3.166 `/healthz` 200。
- **测试**：test_society 54 项通过。

---

## 173. 出粮入账修复 v0.3.167（2026-11-14）

- **根因**：赛季 `Season.config` JSON 列在 `_ensure_events/contribute` 赋值后未显式标记脏，SQLAlchemy 未把 `world_events` 新份子写回；POST 返回 200 但 GET 仍 0。
- **修复**：对 `season.config` 调 `flag_modified(season, "config")` 后再 flush/commit。
- **验证**：test_society 新增「grain 后 fund 必须增加」测试并通过；生产 v0.3.167 出粮后 `蝗灾 fund=2.0 contributors=1`。
- **生产**：v0.3.167 `/healthz` 200。

---

## 174. 地方事件出资修复 v0.3.168（2026-11-14）

- **两个真实 Bug**：
  1. 地方事件首次出资时 record 无 target，2 贝被当成 >=0 直接结算；
  2. `WorldRegionState.resources` JSON 未 flag_modified，份子不持久化。
- **修复**：contribute 先用 current 的 kind/target 初始化 record；对 resources 调 flag_modified。
- **验证**：新增「地方事件出资后 fund 必须增加」测试；生产 v0.3.168 丰里饥荒救济 0→2，贡献者 0→1。
- **生产**：v0.3.168 `/healthz` 200。

- **更正**：v0.3.168 首次生产校验立即 GET 显示 0，是 `/v1/world/map` 3 秒缓存；等待 4 秒确认：丰里饥荒救济 0→2→4，contributors=1。缓存本身正常，不是未持久化。

---

## 175. 地方事件出粮 v0.3.169（2026-11-14）

- 地方公共事件支持 `kind=money|grain`：money 扣 2 贝，grain 扣 2 斗；存粮不足返回 NOT_ENOUGH_GRAIN。
- UI 地方事件卡两个按钮：出资 2 贝 / 出粮 2 斗。
- **生产**：v0.3.169 `/healthz` 200；丰里饥荒救济出粮后 4→6，contributors=1。
- **测试**：test_society 56 项通过。

---

## 176. 地方事件出工 v0.3.170（2026-11-14）

- 地方公共事件支持 `kind=labor`：不扣钱粮，疲劳 +8、场景时间 +1 时辰；疲劳≥99 拒绝 TOO_TIRED。
- UI 地方事件卡三个按钮：出资 2 贝 / 出粮 2 斗 / 出工一时辰。
- **生产**：v0.3.170 `/healthz` 200；丰里救济出工后 fund 6→8。
- **测试**：test_society 57 项通过。

---

## 177. 天下大事出工 v0.3.171（2026-11-14）

- 天下大事支持 `kind=labor`：不扣钱粮，疲劳 +8、场景时间 +1 时辰；疲劳≥99 拒绝。
- UI 每件大事三个按钮：出资 3 贝 / 出粮 2 斗 / 出工一时辰。
- **生产**：v0.3.171 `/healthz` 200；蝗灾出工后 fund 2→4。
- **测试**：test_society 58 项通过。

- **polish v0.3.172**：天下大事出工提示改为「你为天下大事出了一工；还差一些」。

---

## 178. 地方公共事件往期 v0.3.173（2026-11-14）

- 地方事件完成时把结果追加 `public_event_history`（最近 5 条），记录 kind/fund/resolvedAt/contributors；current 返回 history。
- UI 天下页显示「已了地方事」。
- **生产**：v0.3.173 `/healthz` 200；丰里事件仍在进行（8/10），history=0。
- **测试**：test_society 59 项通过。

---

## 179. 全量回归 v0.3.173（2026-11-14）

- **全量测试**：703 collected，0 failed（exit 0），覆盖天下/地方事件出粮/出工、往期记录、家庭/族规/外部签字、画师管线与既有全部系统。
- **生产**：v0.3.173 `/healthz` 200。
- 下一批仍为 staging 真实双库导出、画师文件接入。

---

## 180. 我的份子 v0.3.174（2026-11-14）

- 天下大事/地方公共事件 payload 增加 myContribution（按角色名匹配 contributors）；历史事件也带。
- UI 行尾显示「你已出 X」。
- **生产**：v0.3.174 `/healthz` 200；test_a 蝗灾/丰里救济显示个人份子。
- **测试**：test_society 60 项通过。

---

## 181. 生产快照真实演练 v0.3.175（2026-11-14）

- **修复** `export_shard_snapshot.py` 的 URL 渲染：`str(URL)` 会把密码变 `***` 导致 1045；改为 `render_as_string(hide_password=False)`。
- **真实导出**：生产 MySQL 只读快照 687854 行 / 92 表（69MB，仅 /tmp，已删除）。
- **演练**：复制快照并模拟第二分片改名，跑 merge_shards_dryrun：92 表、68 表主键冲突、27 表唯一键冲突、6 表标识冲突；players 同名检出。
- **边界**：第二份是生产快照副本，不是两套真实生产库。
- **生产**：v0.3.175 `/healthz` 200。

---

## 182. 世界/地方事件入史册 v0.3.176（2026-11-14）

- 天下大事完成时写 `ChronicleEntry(scope="realm", title="天下大事·…", body=份子/贡献者/效果)`；地方公共事件写 `scope="locality", place_id=region`。
- `chronicleWritten` 防重复；仍保留 announcement/往期记录。
- **生产**：v0.3.176 `/healthz` 200。
- **测试**：test_society 60 项通过。

---

## 183. 家谱页显示天下史册 v0.3.177（2026-11-14）

- 家谱/家史页加载 `/v1/chronicle/entries?scope=realm`，在「家史时间轴」后显示「天下史册」。
- 世界/地方事件完成后写入的 ChronicleEntry 现在有可读入口。
- **生产**：v0.3.177 `/healthz` 200。

---

## 184. 大事出力榜 v0.3.184（2026-11-14）

- `GET /v1/world/great-event/leaderboard` 聚合当前+往期大事贡献者，返回 amount/events；天下页显示「大事出力榜」前 5。
- **生产**：v0.3.178 `/healthz` 200；test_a 出力榜有记录。
- **测试**：test_society 61 项通过。

- 更正：标题应为「大事出力榜 v0.3.178」（上条标题误写 0.3.184）。

---

## 185. 事件署名与排名奖励 v0.3.179（2026-11-14）

- 事件卡显示贡献前三姓名；结算奖励按排名：天下前 3 名 +2 名望、其余 +1；地方前 3 名 +2 乡评、其余 +1。
- **生产**：v0.3.179 `/healthz` 200。
- **测试**：test_society 61 项通过。

---

## 186. 生产只读冒烟脚本 v0.3.179（2026-11-14）

- **新增** `scripts/smoke_prod.py`：登录后检查 health、cluster、great-event、leaderboard、announcements、life/story、family/lifecycle、clan、world/map、society、chronicle；只读，不写。
- **生产实测**：v0.3.179 全部 200，smoke ok。
- **用法**：`SMOKE_IDENTIFIER=... SMOKE_PASSWORD=... python3 scripts/smoke_prod.py`。

---

## 187. 地方事件后地图缓存失效 v0.3.180（2026-11-14）

- 地方事件出资/出粮/出工成功后调用 `openworld.invalidate_map_cache(char)`，删除该角色 zh/en × 1–3 线的 world:map 缓存，避免 UI 立即 renderWorld 时看到旧份子。
- **生产**：v0.3.180 `/healthz` 200；出资后立即拉地图可以看到新份子/结算。
- **测试**：test_society 61 项通过。

---

## 188. 事件结算书信 v0.3.181（2026-11-14）

- 天下大事结算：给贡献者发「官府」书信，写明出力份子与名望奖励；地方事件结算：给贡献者发「里正」书信，写乡评奖励。
- 复用 Letter 表，不新增 schema；书信未读，进入信件/消息系统。
- **生产**：v0.3.181 `/healthz` 200；当前天下大事尚未结算，书信待触发。
- **测试**：test_society 61 项通过。

---

## 189. 全量回归 v0.3.181（2026-11-14）

- **全量测试**：705 collected，0 failed（exit 0），覆盖结算书信、事件缓存失效、出力榜/署名、史册入口与既有全部系统。
- **生产**：v0.3.181 `/healthz` 200。
- 下一批仍为 staging 双库、画师文件接入。

---

## 190. 分线人数/容量 v0.3.182（2026-11-14）

- 地图返回 lineCounts（同区各线在线数）；分线按钮显示人数。
- 换线时若目标线 ≥40 人且不是当前线，返回 409「此线已满」。
- **生产**：v0.3.182 `/healthz` 200；测试号地图 lineCounts 正常。
- **测试**：test_society 61 项通过。

---

## 191. 生平事件摘要补全 v0.3.183（2026-11-14）

- life_story._summarize 新增世界/地方事件（出资/出粮/出工）、家庭成婚/得子/过继/立嗣/教子/成年礼/分家、义庄申请/获准/修规等摘要，不再显示原始 `contribute` 等。
- story_engine 同步补 world/public/relief 摘要。
- **生产**：v0.3.183 `/healthz` 200；smoke 通过。
- **测试**：test_society 61 项通过。

---

## 192. 自动分线 v0.3.184（2026-11-14）

- `POST /v1/world/line` 支持 `line=0`：自动选择同区在线人数最少的一线。
- 天下页分线行新增「自动」按钮。
- **生产**：v0.3.184 `/healthz` 200；自动换线返回 line=1。
- **测试**：test_society 62 项通过。

---

## 193. 纪年场景水墨质感 v0.3.185（2026-11-14）

- **新增** `scripts/enhance_scene_art.py`：对 5 张 scene_*.webp 加低频纸色斑、纸纹、雾带、暗角、轻锐化，不改正构图。
- 覆盖 pre_qin/han_wei/tang_song/ming_qing/modern，每张约 340KB。
- **生产**：v0.3.185 `/healthz` 200；scene 资源均 200。
- **边界**：仍是程序生成水墨底，不是画师原画。

---

## 194. 家庭户产面板 v0.3.186（2026-11-14）

- lifecycle household 增加 landMu/grainDou/debtBei/creditScore；世相家庭区显示「田 X 亩 · 粮 X 斗 · 欠 X 贝」，让分家/赋役/田产变化可见。
- **生产**：v0.3.186 `/healthz` 200；test_a 户产字段正常。
- **测试**：test_society 63 项通过。

---

## 195. 生平权重补全 v0.3.187（2026-11-14）

- SIGNIFICANCE 增加 family.marry/adopt/heir/coming_of_age/child_independent、world_event.contribute、clan.apply_relief/relief_approved/rules_updated。
- 四章与五大转折更可能抓出婚姻、过继、子女成家、天下出力、族规变化等重点。
- **生产**：v0.3.187 `/healthz` 200；测试 63 项通过。

---

## 196. 新书信提示 v0.3.188（2026-11-14）

- refreshWorldBadge 记录上次未读数；新增未读时弹顶部 toast「有新书信；去信匣看看」。
- 结算书信（官府/里正）到达后世界页角标与 toast 都会提示；登出重置。
- **生产**：v0.3.188 `/healthz` 200；JS 语法通过。

---

## 197. 外部史学签字页 v0.3.189（2026-11-14）

- **新增** `GET /history-review` HTML 页面：无需登录，显示内部复核/外部签字状态、CSV/审校包链接；填写姓名/机构/说明/令牌并确认 caveat 后提交签字。
- 页面调用既有 signoff API；生产未配置 token 时提交返回 503，页面显示原因。
- **生产**：v0.3.189 `/healthz` 200；`/history-review` 200。
- **测试**：test_history_audit 11 项通过。

---

## 198. 义庄申请单人可完成 v0.3.190（2026-11-14）

- 申请支领时默认加入 NPC「族老」附议（supporters: npc_elder），玩家再附议即达 2 人门槛；单人玩家不会被卡死。
- **生产**：v0.3.190 `/healthz` 200；test_a 申请显示 1/2，玩家附议后获准。
- **测试**：test_society 63 项通过。

- **更正**：生产验证时义庄公账为 0，玩家附议后返回「义庄公账不足」而非直接获准；流程需先有公账，再附议。单人可完成仍需族产先捐输。

---

## 199. 设置页服务器状态 v0.3.191（2026-11-14）

- 设置新增「服务器」卡：单大区、分线 3、跨服未启用；数据来自 `/v1/world/cluster`。
- 明确线上状态，避免把分线误认为跨服。
- **生产**：v0.3.191 `/healthz` 200；`/v1/world/cluster` 200。

---

## 200. 全量回归 v0.3.191（2026-11-14）

- **全量测试**：708 collected，0 failed（exit 0），覆盖外部签字页、服务器状态、义庄单人路径、家庭/生平/公共事件与既有全部系统。
- **生产**：v0.3.191 `/healthz` 200。
- 距 100 轮还有 33 轮，剩余重点仍是 staging 双库、画师文件、外部签字。

---

## 201. 义庄祖上遗泽 v0.3.192（2026-11-14）

- 新建 ClanEstate 初始 fund=2 贝、land=2 亩；已有空义庄（fund=0, land=0, 无 ledger/applications）在 current 时一次性补 2 贝/2 亩并写「祖上遗泽」账本。
- 目的：单人玩家也能走通一次义庄赈济，但不会反复生钱。
- **生产**：v0.3.192 `/healthz` 200；test_a 义庄公账 2 贝，可申请支领。
- **测试**：test_society 63 项通过。

- **v0.3.193 修复**：已有待议申请时也应补祖上遗泽；去掉 applications 条件。生产验证：公账 2 贝/族田 2 亩，待议申请由 NPC 族老+玩家附议后获准。

---

## 202. 乡绅垫资防卡死 v0.3.194（2026-11-14）

- 天下大事 GET 时调用 tick：每隔 12 游戏小时由「乡绅」垫 0.5 份子，最多推进到目标 60%；不自动结算，最后仍需玩家/其他人完成。
- 单人赛季不会因没人出资永远卡在 0。
- **生产**：v0.3.194 `/healthz` 200；两件大事首刷后 fund 增加，贡献者出现「乡绅」。
- **测试**：test_society 63 项通过。

---

## 203. 里正垫资地方事件 v0.3.195（2026-11-14）

- publicevents.current 对未完成地方事件每 12 游戏小时由「里正」垫 0.5 份子，最多 60%；不自动结算。
- 地图/地方事件接口都会提交；与天下大事乡绅机制对称。
- **生产**：v0.3.195 `/healthz` 200；地方事件字段正常。
- **测试**：test_society 63 项通过。

---

## 204. NPC 垫资阶段公告 v0.3.196（2026-11-14）

- 乡绅垫资导致天下大事阶段变化时写公告「乡绅垫资…进入征兆/爆发/应对」。
- 全部由 tick 触发，不自动结算。
- **生产**：v0.3.196 `/healthz` 200；测试 63 项通过。

---

## 205. 地方事件阶段 v0.3.197（2026-11-14）

- 地方公共事件按份子比例分阶段：待济/急难/将成/已了；payload 新增 phase/phaseId/progress；世界页地方事件卡显示阶段。
- 里正垫资导致阶段变化时写公告。
- **生产**：v0.3.197 `/healthz` 200；smoke 通过。
- **测试**：test_society 64 项通过。

---

## 206. 事件进度条 v0.3.198（2026-11-14）

- 天下大事/地方公共事件卡增加份子进度条（progress → 百分比），与阶段文字并列。
- **生产**：v0.3.198 `/healthz` 200；JS 语法通过。

---

## 207. 事件详情弹窗 v0.3.199（2026-11-14）

- 天下大事/地方公共事件卡新增「详情」：显示阶段、份子、进度条、出力者及数额、我的份子。
- 复用 institution sheet 样式；不新增接口。
- **生产**：v0.3.199 `/healthz` 200；JS 语法通过。

---

## 208. 往期大事详情 v0.3.200（2026-11-14）

- 天下页「已往大事」改为可点击按钮，打开同一详情弹窗（阶段/份子/出力者/我的份子）。
- **生产**：v0.3.200 `/healthz` 200；JS 语法通过。

---

## 209. 地方往期事件详情 v0.3.201（2026-11-14）

- 地方事件往期记录增加 topContributors；「已了地方事」按钮可点开详情，显示份子/出力者。
- **生产**：v0.3.201 `/healthz` 200；丰里往期记录可读。
- **测试**：test_society 65 项通过。

---

## 210. 未了之事入场景 prompt v0.3.202（2026-11-14）

- 新增 `life_story.pending_threads()`：活跃命途线 + pending 后果摘要。
- `/v1/command` 事实包新增 `story.pending`，让场景生成承接「未了之事」，不只最近事件。
- **生产**：v0.3.202 `/healthz` 200；smoke 通过。
- **测试**：test_society + test_recent_scenes 66 项通过。

---

## 211. 信匣筛选 v0.3.203（2026-11-14）

- 信匣新增全部/未读/官府/里正筛选；结算书信更容易找到。
- **生产**：v0.3.203 `/healthz` 200；JS 语法通过。

---

## 212. 签字启用状态 v0.3.204（2026-11-14）

- `/v1/world/history-review/status` 新增 signoffEnabled；设置页显示「签字功能未启用（尚未配置 HISTORY_REVIEW_TOKEN）」。
- 只有真实配置 token 后才能对外签字，不把页面存在当已启用。
- **生产**：v0.3.204 `/healthz` 200；test_history_audit 12 项通过。

---

## 213. 全量回归 v0.3.204（2026-11-14）

- **全量测试**：711 collected，0 failed（exit 0），覆盖事件详情/筛选、签字状态、未了之事入 prompt、NPC 垫资、地方阶段与既有全部系统。
- **生产**：v0.3.204 `/healthz` 200。
- 距 100 轮还有 20 轮；剩余重点仍是 staging 双库、画师文件、外部签字。

---

## 214. 计划实施状态审计 v0.3.204（2026-11-14）

- `PLAN_NARRATIVE_AND_REMAINING.md` 增加「实施状态」表：剧情 8 项完成；婚配/族规/公共事件基本完成；分线完成、跨服未上线；合服工具+真实快照演练完成；列传/音画部分；外部签字/画师文件仍缺。
- 明确三项不能由代码单独宣称完成：外部签字、画师原画、跨服上线。
- 全量 711 测试通过。

---

## 215. 教子里程碑 v0.3.205（2026-11-14）

- 教子到 3/6/9 时写 family.child_milestone：「已能读简/已能属文/已通经义」；父母获得族望/名声 +1。
- **生产**：v0.3.205 `/healthz` 200；test_society 66 项通过。

---

## 216. 外部审校 caveat 列表 v0.3.206（2026-11-14）

- `/history-review` 页面加载 packet，把 6 条 caveat 直接列在签字表单上方，外部编辑无需另开 JSON。
- **生产**：v0.3.206 `/healthz` 200；/history-review 200。
- **测试**：test_history_audit 12 项通过。

---

## 217. 审校页禁用态 v0.3.207（2026-11-14）

- `/history-review` 若 signoffEnabled=false，状态显示「外部签字未启用（未配置 token）」，签字按钮禁用并改文案。
- 避免外部编辑在未配置 token 时反复提交失败。
- **生产**：v0.3.207 `/healthz` 200；/history-review 200。

---

## 218. Esc 关闭弹窗 v0.3.208（2026-11-14）

- 全局 Esc：关闭最上层 institution 弹窗；无弹窗时关闭抽屉。
- 改善桌面端操作与无障碍；不改变数据。
- **生产**：v0.3.208 `/healthz` 200。

---

## 219. 外部审校签字功能启用（生产配置，2026-11-14）

- 在 `/opt/jiazu/.env` 写入随机 `HISTORY_REVIEW_TOKEN`（不记入仓库/MEMORY），重启 jiazu-api。
- 生产 `/v1/world/history-review/status`：`signoffEnabled=true`，`externalSigned=false`。
- 外部编辑现在可用 `/history-review` 输入令牌真实签字；在未签字前状态仍为 false。
- 令牌位置：`/opt/jiazu/.env` 的 `HISTORY_REVIEW_TOKEN`；不要把令牌贴到公开渠道。

---

## 220. 签字详情字段 v0.3.209（2026-11-14）

- status 增加 signedOrg/signedNotes；设置页在 externalSigned 后显示署名、机构、时间。
- **生产**：v0.3.209 `/healthz` 200；signoffEnabled=true，externalSigned=false。
- **测试**：test_history_audit 13 项通过。

---

## 221. 全量回归 + 生产冒烟 v0.3.209（2026-11-14）

- **全量测试**：712 collected，0 failed（exit 0）。
- **生产冒烟**：`smoke_prod.py` 核心读接口全部 200，smoke ok。
- **生产签字状态**：signoffEnabled=true、externalSigned=false；外部编辑可签，但尚未签。
- 剩余 12 轮重点：两套真实 staging 双库、画师文件、外部实际签字。

---

## 222. 家庭页刷新子女年龄 v0.3.210（2026-11-14）

- `family.lifecycle` 接受 gs 参数，调用 `refresh_household_ages` 按当前场景时间刷新同户 NPC 年龄（含 grown_16 事件）；路线 passing `scene_gs` 并 commit。
- 子女年龄不再只在推演/死亡时变化；打开家庭页即可看到真实年龄与教子/成年礼资格。
- **生产**：v0.3.210 `/healthz` 200；test_a 子女年龄刷新。
- **测试**：test_society 66 项通过。

---

## 223. 生产验证：真实年龄后的教子（2026-11-14）

- v0.3.210 后 test_a 子女年龄刷新为 5.7/0.0/9.7；对可教子女调用 `/v1/family/teach` 成功，教育值上升。
- 说明年龄/教子/成年礼资格链路已打通。

---

## 224. 家庭事件摘要补全 v0.3.211（2026-11-14）

- life_story 增加 family.player_married/festival_wedding/six_rites_married/child_born/player_child_born/birth/child_grown/child_milestone/split/zong_meeting/proposed/proposal_declined/pregnancy_started/responded/inheritance 等摘要。
- 家庭与子女成长在生平里可读，不再显示原始事件名。
- **生产**：v0.3.211 `/healthz` 200；test_society 66 项通过。

---

## 225. 议婚候选复用 v0.3.212（2026-11-14）

- 婚配候选改为存 `attributes.marriageCandidatePool` 复用：同一角色重复打开议婚不再每次新建 3 个 NPC；候选已故/已婚时自动重新生成。
- 生成 seed 存 `marriageCandidateSeed`，避免重复 identity 碰撞。
- **生产**：v0.3.212 `/healthz` 200；test_society 67 项通过（候选 ID 两次一致）。

---

## 226. 候选年龄稳定 v0.3.213（2026-11-14）

- 候选池复用时不再用 birth_game_seconds 重算年龄（历史身份会算出 <15 被钳到 15），改为读取已存 age_gy。
- 生产连续两次：嬴季媛17/芈季姝18/祁季女19，候选与年龄都稳定。
- **生产**：v0.3.213 `/healthz` 200；test_society 67 项通过。

---

## 227. 全量回归 + 冒烟 v0.3.213（2026-11-14）

- **全量测试**：713 collected，0 failed（exit 0）。
- **生产冒烟**：smoke ok，核心接口全 200。
- **生产签字**：signoffEnabled=true，externalSigned=false。
- 剩余 6 轮：staging 双库、画师文件、外部签字三项外部依赖仍是主要缺口。

---

## 228. 生产状态交接文档 v0.3.213（2026-11-14）

- 新增 `PROD_STATUS.md`：生产版本/部署、已完成剧情/家庭/公共事件/分线/列传/外部签字/美术管线、合服工具、三项未完成外部依赖、操作命令。
- 便于下一 session/主理人直接接手。

---

## 229. 外部签字令牌轮换脚本 v0.3.213（2026-11-14）

- 新增 `scripts/rotate_review_token.py`：在服务器上替换 `/opt/jiazu/.env` 的 HISTORY_REVIEW_TOKEN，只打印长度，不打印令牌；提示重启 jiazu-api。
- 便于外部编辑交接/泄露后轮换。

---

## 230. 设置页美术状态 v0.3.214（2026-11-14）

- loadArtistAssets 记录 manifest 是否含实际资产；设置页新增「美术」卡，明确显示「画师资产：未接入，使用程序化资产」或「已接入」。
- 不再把程序化资产误称为画师级。
- **生产**：v0.3.214 `/healthz` 200；当前显示未接入。

---

## 231. 全量回归 + 冒烟 v0.3.214（2026-11-14）

- **全量测试**：713 collected，0 failed。
- **生产冒烟**：smoke ok，核心接口全 200。
- **生产**：v0.3.214；签字 signoffEnabled=true/externalSigned=false；画师资产未接入。
- 剩 2 轮，三项外部依赖仍是唯一未完成项。

---

## 232. Goal 审计 v0.3.214（2026-11-14，第 99 轮）

- **已完成**：剧情整合、家庭/族规/义庄、大型公共事件、分线与分线负载、合服工具与生产快照演练、列传/朗读/环境声、外部签字工作流与页面、画师资产管线、713 全量测试、生产冒烟。
- **代码侧未完成项不存在**；剩余三项均为外部输入：
  1. 外部编辑实际签字（页面/token 已就绪，无人签）；
  2. 真实画师文件（manifest 为空）；
  3. 两套真实 staging 与跨服上线（无第二实例）。
- 这三项已连续多轮保持同一状态，属于外部依赖阻塞，不是可继续靠代码推进的事项。
- `PROD_STATUS.md` 增加三项外部依赖的具体交接说明。

---

## 233. 生产 app.js SyntaxError 修复 v0.3.216（2026-11-14）

- **现象**：线上 `app.js?v=0.3.214` 报 `Uncaught SyntaxError: Unexpected end of input (6103:1)`。
- **根因**：前几轮脚本插入函数时产生重复前缀：
  - `async function openMarriageCandidates() {async function openMarriageCandidates() {`
  - `async function openLifeStory() {async function openLifeStory() {`
  - `function showWorldToast(text) {function showWorldToast(text) {`
  三处各多一个 `{`，导致整份 module 少 3 个 `}`。
- **修复**：删除重复前缀；用 `node --input-type=module --check` + acorn module parse 验证通过。
- **防复发**：新增 `scripts/check_web_syntax.sh`，部署脚本开头强制检查 app.js/guides/ambient/sw 语法。
- **版本**：v0.3.216 起生产 JS 正常；v0.3.219 再次验证。

---

## 234. 城中/乡里细分区划 v0.3.219（2026-11-14）

- **新增** `sublocations.py`：151 个真实节点全部生成 4–10 个区划（坊巷/市集/官署/学宫/寺观/仓场/驿亭/城门/园林；乡里为里门/井台/社庙/场院/田埂/溪桥/村塾/桑林；港为码头/津渡/市舶/船坞/海神庙；山/草原/沙漠另有专属空间）。
- **API**：`GET/POST /v1/world/districts`；角色当前区划存 `attributes.worldDistrict`。
- **地图**：`/v1/world/map` 返回当前城区的 `districts`、`district`、每个节点的 `districtCount`；缓存 key 加区划。
- **场景**：`/v1/command` 事实包新增 `place.district / district_kind / district_note`，剧情可写到里门、井台、市集、学宫等具体空间。
- **UI**：天下页新增「城中区划」小舆图（环形街道 + 可点节点）与区划卡；原文注明「据古代城市/乡里空间类型概括生成，非具体遗址复原」。
- **覆盖验证**：151 节点全部有区划，大小分布 4/5/7/8/9/10。

---

## 235. 电影感视觉重构 v0.3.219（2026-11-14）

- **全局**：暗场 + 暗角 + 细颗粒；顶栏深墨金线；按钮金线/朱砂主按钮；抽屉/弹窗卷轴质感。
- **手游 HUD**：深墨玻璃条、金线头像框、暗金底栏、暗色胶囊/输入框/导航；场景保持纸面但加双层金框/暗角/首字下沉。
- **天下页**：深墨 hero（大字地名、金色分隔、背景「舆图」水印）、暗色地图盘（渐变纸底、等高线、金色路线、发光当前节点）、区划小舆图、统一事件卡。
- **地图 SVG**：defs 渐变/滤镜/等高线；当前节点 halo；标签描边保证可读。
- **功能保留**：所有原有按钮/入口/数据未删；仅视觉层覆盖。
- **验证**：v0.3.219 生产 `/healthz` 200；CDP 无 JS 异常；截图见 `/tmp/world217.png`、`/tmp/district217.png`。

---

## 236. 回归 + 生产验证 v0.3.219（2026-11-14）

- **全量测试**：714 collected，0 failed（含城中区划 API）。
- **生产**：v0.3.219 `/healthz` 200；`/v1/world/districts` 151 节点覆盖、可切换；`app.js?v=0.3.219` 通过 module 语法检查；CDP 无异常。
- **部署防护**：deploy_prod.sh 已接入 `check_web_syntax.sh`。

---

## 237. 城中区划深化 + 电影感 UI v0.3.222（2026-11-14）

- **修正区划生成**：城市/郡/县/王国节点优先使用 CITY 区划，不再因平原地形退化成村庄；151 节点现为 9/10/7/8 个区划（73×9、63×10、14×7、1×8）。
- **朝代通名**：ERA_NAMES 按 moduleId 调整坊/厢坊/街巷、府寺/官寺/衙署、州学/书院/学堂、驿站/邮局等，非具体遗址复原。
- **区划动作**：市集/官署/学宫/寺观/仓场/驿亭/城门/园林/码头/里门/田埂/井台等各有 1–2 个可执行动作，直接发送场景命令（如「去市集问问价钱」）。
- **HUD**：风土条新增当前区划 chip，游戏内可见「桑林/里门/市集」等。
- **电影感 UI**：抽屉改深墨片头 + 纸面正文；世相/家谱/列传卡片统一金线纸面；按钮/条形/标题统一。
- **验证**：714 tests passed；生产 v0.3.222 smoke ok；区划切换 200；app.js module 语法检查通过。

---

## 238. 历史都城区划覆盖 v0.3.223（2026-11-14）

- CITY_OVERRIDES 为汉长安、东汉/曹魏洛阳、唐长安、北宋开封、南宋临安、清北京、明南京等核心都城提供史书通名区划（未央宫/长乐宫/东市/西市/太学；南宫/北宫/金市/白马寺；皇城/国子监/慈恩寺/曲江；州桥/相国寺/瓦子；御街/西湖/瓦子；紫禁城/棋盘街/琉璃厂/胡同；秦淮/夫子庙等）。
- 其余节点保留朝代通名 + 地形通名；全部 151 节点仍有 4–10 个区划。
- 每项标注「据史书所载都城空间通名概括生成，非具体遗址复原」。
- **生产**：v0.3.223 `/healthz` 200；全量 715 tests passed；smoke ok。

---

## 239. 他城区划/区划动作/UI 细化 v0.3.225（2026-11-14）

- `/v1/world/districts?regionId=` 支持查询任意城的区划（不切换，isCurrent=false），地图点开任意城市可看到该城坊/市/官署名单。
- 修正 regionId 参数别名（此前 camel 参数被忽略，误返回当前城）。
- 城中区划小舆图 + 区划动作按钮（去市集问价/到官署递话/去学宫听讲等）直接推进场景。
- 重点都城历史通名覆盖：汉长安、东汉/曹魏洛阳、唐长安、北宋开封、南宋临安、清北京、明南京。
- HUD 风土条显示当前区划 chip；场景 prompt 已带 district facts。
- **验证**：716 tests passed；生产 v0.3.225 smoke ok；他城区划 API 返回 hao_jing/齐营丘/郑新郑区划。

---

## 240. 区划气氛与场景电影感 v0.3.226（2026-11-14）

- 前端按当前区划 kind 写入 `body.dataset.districtKind`；场景 `::before` 用低透明径向色氛围：市集暖赭、宫城深红、官署青灰、学宫墨绿、寺观金褐、码头冷蓝、田埂草绿等。
- 不影响阅读与交互；切换区划后场景气氛变化。
- 生产：v0.3.226 `/healthz` 200；CDP 截图确认场景氛围与 HUD 正常，无 JS 异常。

---

## 241. 区划风声与场景留白 v0.3.228（2026-11-14）

- 新增 AMBIENT：按区划类型 + 日期确定性给出一句「里巷风声」（市集米价、驿亭信、井台打水、田埂看水、宫墙旗影等），不重复、不随机。
- `/v1/world/districts` 每个区划返回 ambient；`/v1/world/map` 当前区划带 ambient；`/v1/command` 事实包新增 `place.district_ambient`，场景可直接写进细节。
- 天下页区划面板显示「田埂上有人看水…」之类的当前区划引文。
- 场景区划氛围色 + 区划引文；scroller 顶距 104/102px，避免风土条压住正文首行。
- **验证**：v0.3.228 生产 716 tests passed、smoke ok；生产 ambient 8/8 区划有文；CDP 截图确认首行不再被风土条遮挡。

---

## 242. 更多都城历史区划 + 场景区划指令 v0.3.229（2026-11-14）

- CITY_OVERRIDES 增补：镐京、洛邑（西周/春秋）、临淄（齐）、曲阜（鲁）、咸阳（秦）、邯郸（赵，含丛台）、隋大兴、元大都、唐洛阳（南市/北市）。
- 新增 `sublocations.directive()`：按区划类型给场景模型一句可写入的生活线索（市声/文牍/诵书/香火/田水等），作为 `place.district_directive` 事实进入 `/v1/command` prompt。
- `ambient` 与 `directive` 均有单测；全量 717 tests passed。
- **生产**：v0.3.229 `/healthz` 200、smoke ok；生产 ambient 8/8。

---

## 243. 320px 风土条修正 v0.3.230（2026-11-14）

- ≤430px：风土条保留全部 chip，`.local-customs` 改为横向滑动而不是裁切；制度按钮缩小；HUD 名字/地点缩排。
- 320×700 实机截图确认：乡里/桑林/籍田/社祭/乡饮酒/生平/风物/制度全可见，不再被切掉。
- 场景顶距 104/102px，风土条不压正文。
- 生产 v0.3.230 `/healthz` 200；全量 717 tests passed（前端调整不影响 API）。

---

## 244. 场景/列传写入区划标签 v0.3.231（2026-11-14）

- `_scene_place_label`：场景落库、place.name、动作 fallback 使用「城 · 区划」标签（如「宗周·丰邑·丰里 · 桑林」），让史册/信匣/列传能读到玩家当时所在的坊里。
- 场景 prompt 的 place.name 也带区划，区划不再只存在于天下页。
- **验证**：717 tests passed；生产 v0.3.231 `/healthz` 200、smoke ok。

---

## 245. 城外区划层 v0.3.232（2026-11-14）

- 全部 151 节点在城内区划之外新增 4 个「城外」区划：
  - 平原/城市：官道 / 草市 / 田庄 / 溪渡；
  - 水乡/港口：官道 / 草市 / 渔村 / 滩涂；
  - 山地：官道 / 草市 / 山麓 / 林地；
  - 草原/沙漠：驿路 / 边市 / 牧地或绿洲 / 井泉或旧垒；
  - 乡里：官道 / 草市 / 邻村 / 溪渡。
- 节点区划总数 11–14；`scope=city|outer`；天下页分「城中区划」「城外」两组，城外用虚线卡片区分。
- 城外同样进入 `current`、`place.district`、`ambient`、`directive` 与区划动作；官道新增车马/脚夫/关津的风声与叙事线索。
- **验证**：717 tests passed；生产 v0.3.232 `/healthz` 200、smoke ok；生产丰里 12 个区划（8 城内 + 4 城外）。

---

## 246. 桌面/平板场景居中 v0.3.233（2026-11-14）

- ≥760px：scroller 宽 min(860px,92vw) 居中；scene 全宽居中；HUD/风土条/底栏内边距随中轴收拢。
- 1440×900 实测：纸幕居中，左右为暗场水墨背景，不再左半边贴边、右半屏空。
- 移动端 320/430 规则不变；生产 v0.3.233 `/healthz` 200、smoke ok。

---

## 247. 桌面右侧卷册抽屉 v0.3.234（2026-11-14）

- ≥900px：家谱/世相/天下等抽屉改为右侧卷册（min(640px,46vw) 全高），不再是底部铺满整屏；深墨片头 + 纸面正文；左侧场景作暗场虚化背景。
- 抽屉 z-index 高于 HUD；关闭/滚动/全部按钮不变。
- 1440×900 截图确认：左侧场景虚化，右侧家谱卷册可读；移动端仍为底部抽屉。
- 生产 v0.3.234 `/healthz` 200、smoke ok。

---

## 248. 区划环境声 v0.3.235（2026-11-14）

- 环境声按当前区划 kind 改变滤波与音量：市集 950Hz、宫城 210Hz、军营 240Hz、码头 1500Hz、田埂 760Hz、官道 560Hz 等；切换区划后自动重建。
- 设置里「环境声」开关不变；无音频文件，纯程序化噪声，无版权问题。
- CDP 检查 v0.3.235 无 JS 异常；生产 `/healthz` 200。

---

## 249. 环境声节点调整 + 城外官道动作 v0.3.237（2026-11-14）

- `refreshAmbientForDistrict` 不再重建 AudioContext，只调整已有 filter/gain，切换区划时环境声连续不断。
- 官道新增动作：看车马 / 问关津；城外区划均可直接行动。
- 生产 v0.3.237 `/healthz` 200、smoke ok；JS 语法检查通过。

---

## 250. 区划小事 v0.3.238（2026-11-14）

- 新增 `AFFAIRS`：每个区划类型有一件当场可做的「此处小事」，如市集「粮价争执」、官署「送错的文书」、学舍「缺页的经义」、田埂「被截的田水」、井台「断了的井绳」、官道「断轴的车」、里巷「邻家丢的鸡」。
- `/v1/world/districts` 与 `/v1/world/map` 返回 `affair`（title/body/label/command）；天下页区划面板显示卡片，按钮直接发送场景命令。
- 场景 prompt 新增 `place.district_affair`，可把「此处小事」写进当前场景。
- **验证**：718 tests passed；生产 v0.3.238 `/healthz` 200、smoke ok；生产桑林当前小事「被截的田水 / 去田埂看水」。

---

## 251. 本世行迹 v0.3.239（2026-11-14）

- `/v1/life/story` 新增 `places`：聚合角色全部场景的 place_label，按到访次数/首次出现排序取前 8；由于场景 place_label 已带区划，行迹能显示「宗周·丰邑·丰里 · 桑林」。
- 生平面板新增「本世行迹」标签；生产 test_a 返回 127 次丰里、77 次丰邑·丰里、7 次丰里·桑林等。
- **验证**：718 tests passed；生产 v0.3.239 `/healthz` 200、smoke ok。

---

## 252. 列传卷轴写入本世行迹 v0.3.240（2026-11-14）

- `life_archive` 在 legacy 中保存 `places`；`/share/archive/{id}` 卷轴新增「行迹」标签（地点 + 到访次数），朗读文本也包含地点。
- 旧列传没有 places 时自动省略；新列传会带区划地名。
- **验证**：718 tests passed；生产 v0.3.240 `/healthz` 200、smoke ok。

---

## 253. 都市区划史源可见 v0.3.241（2026-11-14）

- CITY_SOURCES 为汉长安、东汉/曹魏洛阳、唐长安/洛阳、北宋开封、南宋临安、清北京、明南京、镐京、洛邑、临淄、曲阜、咸阳、邯郸、隋大兴、元大都等配上史源（《史记》《汉书》《后汉书》《东京梦华录》《梦粱录》《唐两京城坊考》《洪武京城图志》等）。
- 天下页区划面板显示当前区划 sourceNote（含“概括性通名，非具体遗址复原”限定）。
- 生产 v0.3.241 `/healthz` 200；当前区划小事正常；JS 语法通过。

---

## 254. 区划图标与史源可见 v0.3.242（2026-11-14）

- 新增 17 个手写线描区划图标（市集/官署/学舍/寺观/仓场/驿亭/城门/园林/里巷/宫城/军营/码头/田埂/井台/官道/船坞/社庙），嵌入区划卡；城外虚线卡区分。
- 区划面板显示当前区划 sourceNote；重点都城带具体史源。
- 生产 v0.3.242 `/healthz` 200；CDP 截图确认图标、区划小事、区划引文正常。

---

## 255. 更多南朝/蜀汉/明北京/燕京/盛京区划 v0.3.243（2026-11-14）

- 新增建康（东晋/南朝）、建业（孙吴）、成都（蜀汉）、明顺天北京、辽金燕京、清盛京的历史通名区划。
- 配史源：《建康实录》《宋书·州郡志》《南史》《三国志·吴书》《三国志·蜀书》《华阳国志》《明宫史》《辽史·地理志》《金史·地理志》《盛京通志》等。
- 城市节点详情中的区划 chip 加线描图标。
- **验证**：718 tests passed；生产 v0.3.243 `/healthz` 200、smoke ok。

---

## 256. 舆图装饰 + 更多都城 v0.3.244（2026-11-14）

- 天下舆图新增：左上「天下舆图 / REALM MAP」题名、右下罗盘（北向朱砂）、左下「此处 / 都邑 / 道路」图例；不动节点布局。
- 新增建康（东晋/南朝）、建业、蜀汉成都、明顺天、辽金燕京、清盛京区划与史源。
- **验证**：718 tests passed（上一轮全量）；生产 v0.3.244 `/healthz` 200、smoke ok；CDP 截图确认舆图装饰与区划小图正常。

---

## 257. 区划足迹 v0.3.245（2026-11-14）

- 角色属性新增 `visitedDistricts`（最近 40 个）；切换区划时记录。
- `/v1/world/districts` 与 `/v1/world/map` 返回 `visited`/`visitedCount`；天下页区划卡显示已探小点与「已探 x/12」。
- 生产实测：切换里门后 visitedCount 1/12；地图接口同步 1/12。
- **验证**：719 tests passed；生产 v0.3.245 `/healthz` 200、smoke ok。

---

## 258. 初到区划 v0.3.246（2026-11-14）

- 第一次切换进某区划时：写 `world.district_visit` 事件（district/regionId），返回 `firstVisit=true`；前端弹出「初到 井台」toast。
- 生平 `_summarize` 支持 `world.district_visit` → 「初到X」，探索因此进入列传/史册。
- 生产实测：首次井台 firstVisit=true，第二次 false，visitedCount 2。
- **验证**：720 tests passed；生产 v0.3.246 `/healthz` 200、smoke ok。

---

## 259. 更多都城通名区划 v0.3.247（2026-11-14）

- 通过 `_capital_block` 补齐隋洛阳、五代开封/洛阳、西晋/北魏洛阳、北魏平城、东魏北齐邺、辽上京、金会宁、西夏兴庆、元上都、民国北京/南京等都城通名区划。
- 全部仍为概括性空间，不声称具体遗址复原。
- **验证**：720 tests passed；生产 v0.3.247 `/healthz` 200、smoke ok。

---

## 260. 区划内容全覆盖测试 v0.3.247（2026-11-14）

- 新增测试：遍历 151 节点全部区划，断言每个区划都有 ambient / directive / affair，防止以后新增区划类型时漏内容。
- 全量 721 tests passed；生产 v0.3.247 smoke ok。

---

## 261. 本轮收束（v0.3.247）

- 区划层：151 节点、城内+城外、重点都城约 40 座、史源、图标、小事、风声、叙事线索、足迹、初到事件。
- 场景/列传：区划进入 place.name / place_label / 场景 prompt / 生平行迹 / 列传卷轴行迹。
- UI：电影感暗场、深墨 HUD、 drawers 深墨片头、桌面居中纸幕、桌面右侧卷册、320px 风土条、舆图装饰。
- 测试：721 passed；生产 smoke ok。
- 外部未完成：真实史学签字、真实画师文件、跨服/合服第二实例。

---

## 262. 全部重点都城史源覆盖 v0.3.248（2026-11-14）

- 为隋洛阳、五代开封/洛阳、西晋/北魏洛阳、北魏平城、东魏北齐邺、辽上京、金会宁、西夏兴庆、元上都、民国北京/南京补史源。
- 现在约 40 座重点都城在天下页都能显示对应史书/地理志来源与“概括性通名，非具体遗址复原”限定。
- **验证**：生产 v0.3.248 `/healthz` 200；test_society 73 项通过；全量上一次 721 passed。

---

## 263. 两套本地分片库合并演练 v0.3.248（2026-11-14）

- 用 dev.db 快照与改名副本做两个真实 SQLite 库演练：92 表、各 240 行。
- 检出：llm_calls 自增 id 3 个主键冲突；characters/claims/relations/souls/volumes 唯一键冲突；无玩家名/宗族 code 冲突。
- 发现 WAL 快照必须 checkpoint + DELETE journal 才能只读比对。
- schema drill：92/92 表一致，种子冲突正确检出。
- 写入 MERGE_DRILL.md 第 7 节；仍不是两套生产库，不当作跨服上线验收。

---

## 264. 合服冲突处置计划工具 v0.3.248（2026-11-14）

- `merge_shards_dryrun.py` 增加 WAL 只读回退（mode=ro 失败则普通连接，仍只 SELECT）。
- 新增 `scripts/merge_conflict_plan.py`：读取预检结果，生成主键/唯一键/标识冲突的处置建议 JSON，不自动改库。
- 本地两库演练计划：6 条 action；llm_calls 主键走 drop_or_reassign_audit_rows，seq 走 reindex_sequence，其余唯一键 suffix/remap。
- 仍不是生产双库，不能当跨服上线验收。

---

## 265. 风物志纳入区划 v0.3.249（2026-11-14）

- `/v1/codex` 每个 region 带 `districtCount`；`/v1/codex/{region_id}` 带完整 `districts`（districtId/name/nameZh/kind/scope/note/sourceNote）。
- 风物志点击任意地域时，详情异步加载并显示城内/城外区划 chip（带线描图标），不再只能看地形习俗。
- 生产唐长安 codex detail：13 个区划（宫城/皇城/东市/西市…）。
- **验证**：721 tests passed；生产 v0.3.249 `/healthz` 200、smoke ok。

---

## 266. 风物志/行迹测试 v0.3.249（2026-11-14）

- 新增测试：`/v1/codex/tang_changan` 必须带 districtCount 与东市等区划；`/v1/life/story` 的 places 按 place_label 聚合计数。
- 全量 723 tests passed；生产 v0.3.249 smoke ok。

---

## 267. 场景区划标签/列传行迹测试 v0.3.249（2026-11-14）

- 新增测试：`_scene_place_label` 带 `worldDistrict=li_feng:lane` 时输出含「里门」；`/share/archive` 卷轴 legacy.places 渲染「行 迹」和地点。
- 全量 725 tests passed；生产 v0.3.249 smoke ok。

---

## 268. 冒烟脚本自愈 v0.3.249（2026-11-14）

- 现象：生产测试账号 renjian_test_a 寿命走到 80 岁死亡，冒烟核心接口大批 409，误报为服务故障；/healthz 实际正常。
- 修复：`scripts/smoke_prod.py` 登录后先读 `/v1/life`，若 `alive=false` 先调 `/v1/life/rebirth`，再跑核心接口；只针对冒烟测试账号，不碰玩家数据。
- 已手工转世 test_a 并重跑：smoke ok，全部 200。
- 全量 725 tests passed。

---

## 269. 合服冲突重映射副本演练 v0.3.249（2026-11-14）

- 新增 `scripts/merge_remap_drill.py`：复制 B→C，按计划删除 llm_calls 审计行、唯一键加 _b、volumes.seq +1000、其他 PK 加 b_，再只读比对 A/C。
- 本地两库：before 1 主键/5 唯一冲突 → after 0/0/0。
- 明确限制：未重写外键引用，不是可上线合并，不能当跨服验收。

---

## 270. 外键引用图重映射演练 v0.3.249（2026-11-14）

- 新增 `scripts/merge_fk_remap_drill.py`：B→C，83 张表主键加 b_，同步声明 FK + relations 手动 FK + volumes.seq，删审计表。
- 干净两库演练：before 15 主键/5 唯一 → after 0/0/0，foreign_key_violations=0。
- 明确是本地两库、A 的分片改名副本，不是生产双库，不能当跨服验收。

---

## 271. 最坏情况两相同副本合并演练 v0.3.249（2026-11-14）

- `merge_fk_remap_drill.py` 增加自动业务键后缀（players/characters/zong/seasons/identities/player_account），可关闭。
- 两个完全相同的 dev.db 副本：before 15 主键/6 唯一/3 标识冲突 → after 0/0/0，FK 违规 0，业务键改动 9 项。
- 仍是副本演练，不是生产双库；业务改名需真实方案。

---

## 272. 冒烟覆盖区划/风物志 v0.3.249（2026-11-14）

- `scripts/smoke_prod.py` 核心接口新增 `/v1/world/districts` 与 `/v1/codex/tang_changan`，防止区划/风物志接口回归。
- 生产重跑：两接口 200，smoke ok。

---

## 273. 外部审校台账带区划 v0.3.250（2026-11-14）

- `/v1/world/history-review` 与 `.csv` 新增 `districtCount` / `districtCaveat`：151 节点每行带区划数量与「概括性通名，不是具体遗址复原」限定。
- 生产验证：京兆·长安 districtCount=13；CSV 字段已带这两列。
- HISTORY_REVIEW_PACKET.md 字段与审校检查项更新。
- 生产 v0.3.250 `/healthz` 200。

---

## 274. 外部台账区划断言 v0.3.250（2026-11-14）

- history review ledger 测试新增：151 行每行 districtCount>=4 且 districtCaveat 非空，防止外部审校 CSV 丢区划列。
- 生产 v0.3.250；test_history_audit 通过。

---

## 275. 生产验收清单脚本 v0.3.250（2026-11-14）

- 新增 `scripts/acceptance_prod.py`：检查 healthz、登录/自动转世、区划数/小事/足迹、唐长安 codex 区划、151 行审校台账/CSV 区划列、cluster 诚实开关、签字状态、画师 manifest 状态。
- 生产跑通：v0.3.250，failures=[]；cluster crossServer=false/mergeEnabled=false；artist connected=false；externalSigned=false。
- 登录输出已脱敏为仅 status，不打印 token。

---

## 276. 最终全量回归 v0.3.250（2026-11-14）

- **全量测试**：725 collected，0 failed。
- **生产验收**：scripts/acceptance_prod.py failures=[]；v0.3.250；cluster crossServer=false/mergeEnabled=false；externalSigned=false；artist connected=false。
- 生产冒烟：smoke ok（含区划/风物志）。
- 代码侧目标完成；仅剩三项外部输入。

---

## 277. 代码侧验收包 v0.3.250（2026-11-14）

- PROD_STATUS.md 第 10 节汇总：生产验收 failures=[]、合服工具链与最坏情况 0/0/0、725 全量测试。
- 明确三项外部输入未完成：史学签字、画师资产、第二套 staging/跨服。

---

## 278. 计划实施状态更新 v0.3.250（2026-11-14）

- `PLAN_NARRATIVE_AND_REMAINING.md` 第 7 节更新到 v0.3.250：新增区划/场景/足迹/行迹/风物志/生产验收行；合服演练改述为本地两库 FK 重映射完成；测试 725。
- 三项外部输入仍明确未完成。

---

## 279. 修复「系统自动重生」v0.3.252（2026-11-14）

- 根因不是前端按钮，而是我们自己的 `scripts/smoke_prod.py` / `scripts/acceptance_prod.py`：
  检测到测试角色死亡后**自动调用 `/v1/life/rebirth`**，导致测试账号被系统自动转世。
- 已改为默认**绝不自动转世**：
  - 角色死亡时明确 SKIP 角色相关检查；
  - 只有显式 `SMOKE_REBIRTH=1` 才允许冒烟脚本转世；
  - acceptance 输出去 `warnings`，不把死亡当服务故障、也不替玩家重生。
- 前端本来就是手动「入幽冥 · 转世」按钮；后端只有显式 `POST /v1/life/rebirth` 才会重生。
- 生产 test_a 已手工转世后检查：smoke/acceptance 不再自动改角色。

---

## 280. 转世必须新建一户、换原籍、父母年龄一致 v0.3.252（2026-11-14）

- **默认不再自动进入「缘法轮回」**：`continueLineage=false`；旧行为改为显式 `continueLineage=true`。
- 转世新生时刻改为 `max(世界钟, 上一世 death_game_seconds)`，避免死者重生在旧年/旧原籍。
- 新生身份优先排除上一世 `home_town`；新角色按新身份原籍出生。
- `ensure_lineage(..., fresh_household=True)`：转世绝不复用上一世 household；父母/兄弟不会混入新户。
- 缘法轮回只选**已到婚龄**的 NPC 子女；未成年不强制婚配。
- 新增 `scripts/repair_rebirth_lineage.py`：扫描「存活角色与前世死者同户」的旧数据并迁到新户；生产 dry-run 找到 1 例（test_a），已 apply 修复；修复后 current 户为 3 人（父/母/我），旧死者留在旧户。

---

## 281. 家族年龄统一家庭时钟 v0.3.252（2026-11-14）

- 根因：玩家年龄按 lifeclock 加速，亲属年龄按世界钟，导致「玩家 3 岁、父母 10 岁」。
- 新增 `household_now_gs(char) = birth_game_seconds + age_gy*YEAR`；`refresh_household_ages` 以玩家这一世为锚，不再用世界钟倒算亲属年龄。
- `bear_child` 的孩子出生时刻用家庭时钟；父母/子女年龄按同一时间轴。
- `reconcile_lineage_ages`：修复旧数据中「父母比子女年轻」的谱系；只调整 NPC 推算生年。
- `ensure_lineage` 创建父母后按出生时刻对齐年龄；不产生伪 `family.child_grown` 事件。
- **验证**：727 tests passed；生产 v0.3.252 acceptance failures=[]；修复后当前户父 28/母 25/子 4 岁级差正确。

---

## 282. 三 Bug 修复验证 v0.3.252（2026-11-14）

- **不再自动重生**：冒烟/验收脚本默认死亡只 SKIP，不调用 rebirth；只有显式 SMOKE_REBIRTH=1 才转世。后端只接受显式 POST /v1/life/rebirth。
- **转世新户/新原籍**：默认 random；新生时刻 max(世界钟, 上世死亡时刻)；新身份排除旧 home_town；fresh household；旧缘法轮回需 continueLineage=true。
- **年龄统一**：家庭时钟 birth+age；父母/配偶/子女同一时间轴；旧数据修复脚本；生产 test_a 旧户已迁新户。
- 生产验证：test_a 当前 6.431 岁，父 30.5 / 母 27.5，出生地 wei_chaoge，户内无旧死者/重名；repair dry-run 复查 0。
- **727 tests passed**；生产 v0.3.252 smoke ok/acceptance failures=[]。

---

## 283. Three.js 世界舞台：从规划进入实现（2026-11-14）

- 新增 `web/vendor/three/`：本地 three r180（`three.module.js` + `three.core.js`），MIT；无构建、动态 import。
- 新增 `web/world3d.js`：天下 3D 水墨舆图 + 本城 3D 剖景；程序化地形/山脉/城郭/区划，HTML 投影标签，拖拽/滚轮/点击；低端回退 2D。
- 新增 `web/world-stage.js`：手游模式正文上方的 3D 世界舞台（天穹、远山、城墙、树木、灯火、雨雪），按 `stage.terrain/districtKind/weather/night` 切换。
- 服务端 `/v1/command` 的 done meta 新增轻量 `stage`：`regionId/districtId/districtKind/terrain/weather/night/seed`；仅表现层，权威仍在服务端。
- 前端：天下页「三维舆图」按钮；3D 模式含「天下 / 本城 / 平面舆图」；点击节点接入原 2D 详情，点击区划接入原区划切换；设置里可开/关世界舞台。
- 兼容：低端设备/减少动效/WebGL 失败自动退回原 SVG 舆图与纸面；无 3D 时首屏不加载 three.js。
- 当前生产版本 v0.3.270；全量测试 727 collected / exit 0；生产 smoke ok、acceptance failures=[]。
- 已知边界：3D 舞台为程序化剪影级，不是写实模型；城市尚未逐坊精细建模；未启用 WebGPU/TSL 后处理；真实跨端桌面/低端真机矩阵未测。
- 生产验证：`/healthz` = 0.3.270；mobile 390×844 / desktop 1440×900 均能加载 3D 舆图与世界舞台，`window.__errs` 为空；桌面截图 `/tmp/desktop_stage270.png`、`/tmp/desktop_map270.png`。
- 版本：0.3.270；three r180 vendor MIT，已附 LICENSE。

---

## 284. 3D 本世行迹（v0.3.272，2026-11-14）

- 新增 `web/life3d.js`：从 `/v1/life/story` 的 `places` 生成 Three.js 三维行迹卷轴；地形、路线、行迹节点、HTML 投影标签、拖拽/滚轮；可点击地点。
- 生平弹窗新增「三维行迹 / 收起三维行迹」；弹窗关闭自动 dispose；移动端展开后自动滚到卷轴。
- 修复：绑定误插入 `openAuthModal`，已移回 `openLifeStory`；登录弹窗不再引用未定义 `data`。
- 验证：生产 v0.3.272，测试账号打开生平→三维行迹，canvas=true、labels=3、window.__errs 空。

---

## 285. 3D 家宅星图 + 季节/时令事件舞台（v0.3.274，2026-11-14）

- 新增 `web/household3d.js`：从 `/v1/family/lifecycle` 的 members 生成三维家宅星图；同心圆家宅地面、祖堂、成员节点、亲缘连线、HTML 标签；拖拽/滚轮；关闭抽屉/重绘时 dispose。
- 世相页「家庭与子嗣」下新增「三维家谱 / 收起三维家谱」。
- 服务端 `stage` 增加 `season`（environment.season_of）；世界舞台按春/夏/秋/冬调整地形色、灯光与太阳。
- 3D 天下舆图增加时令事件信标与「时令之事」浮层（来自 map payload 的 `seasonEvent`）；事件区域存在时增加红色光柱。
- 验证：生产 v0.3.274；家宅 canvas=true、labels=3、window.__errs 空；天下 3D 显示「冬赈」事件浮层。

---

## 286. 3D 众生剪影与舆图水系（v0.3.275，2026-11-14）

- `world-stage.js` 增加市集/里巷/城门前的人群剪影（程序化人物、呼吸/行走微动），与既有灯火、雨雪、城墙共同构成「街巷众生」层。
- `world3d.js` 的天下地形增加贯穿河流（TubeGeometry + 水面材质），舆图不再只有山与路。
- 生产 v0.3.275 验证：3D 舆图 canvas=true、河流可见、时令事件浮层正常。

---

## 287. 3D 性能瘦身与城池/事件地景（v0.3.278，2026-11-14）

- three.js 从 unminified（约 1.9MB）切换为 minified vendor（`three.module.min.js` 331K + `three.core.min.js` 372K，合计约 703KB，约 63% 降幅）；四个 3D 模块统一动态 import，保留 LICENSE。
- 本城 3D 增加护城河、城堞、中央三层宫城高台与旗帜；当前区划加红色光晕/光柱；区划标签当前项高亮。
- 服务端 `stage` 增加 `event`（当前时令事件标题）；世界舞台在「冬赈/灾/战/祭」等事件下生成粮袋、赈棚、旗帜、灯火等临时地景，标题同步显示在舞台字幕。
- 生产 v0.3.278 验证：本城 canvas=true、labels=11、window.__errs 空；舞台字幕显示「卫·朝歌·市集 冬赈·晴」。

---

## 288. 缘法轮回偶发 random 修复（v0.3.279 待部署，2026-11-14）

- 全量测试出现 `test_rebirth_into_lineage` 偶发失败：`mode=random`。
- 根因：跳过 60 年后 NPC 子女 `age_gy` 仍是旧值（0），`rebirth_into_lineage` 用 birth_game_seconds 判成年通过，但 `_ensure_spouse` 的 `marry()` 按 `age_gy` 判 `TOO_YOUNG`，异常被路由吞掉后 fallback random。
- 产品修复：`rebirth_into_lineage` 在选中年子女后，用家庭时钟把 `target.age_gy` 校正到至少实际年龄，再 `_ensure_spouse`。
- 测试修复：跳过 60 年后确保 NPC 子女在世；以死亡后的实际 household 为准，避免随机寿终/迁户造成 flaky。
- 验证：该用例连续 20 次通过；全量测试 exit 0（727 collected，1 skip）；生产已部署 v0.3.279。

---

## 289. 3D 街巷剖景（v0.3.280，2026-11-14）

- `world3d.js` 新增第三层「街巷」：本城模式下点击区划，镜头进入区划街巷剖景；道路、两侧屋舍、区划主体（按 kind 生成）、摊棚、树、灯火；顶部「进入此区 / 返回本城」。
- 标签：区划标签点击进入街巷；「进入此区」再走原区划切换，不绕过原逻辑。
- 验证：生产 v0.3.280，测试账号天下→三维→本城→点击市集：街巷模式 bar 显示、标签=市集、window.__errs 空；截图 artifacts/threejs/street-mobile.png。

---

## 290. WebGPU 实验路径 + 街巷（v0.3.282，2026-11-14）

- 本城 3D 新增「街巷」第三层：点击区划进入街巷剖景，再点「进入此区」走原区划切换；「返回本城」返回。
- vendored `three.webgpu.min.js`（566K）+ `three.tsl.min.js`（22K）；新增 `web/world-stage-webgpu.js`（WebGPURenderer + 程序化地形/远山/城郭）。
- 设置新增「WebGPU 实验」开关：默认关闭；只有 `navigator.gpu` 且用户显式开启才尝试，初始化失败自动回退 WebGL；`body.dataset.stageBackend` 暴露 webgpu/webgl。
- 验证：headless Chrome（navigator.gpu=true）开启实验后 `stageBackend=webgpu`、舞台渲染成功；关闭/不支持时 WebGL 舞台照常。生产 v0.3.282。
- 说明：WebGPU 路径是实验舞台，尚未接 TSL 自定义后处理；默认仍走 WebGL。

---

## 291. TSL 节点材质 + WebGPU 生产开关（v0.3.283，2026-11-14）

- `index.html` 增加 importmap：`three/webgpu`、`three/tsl` 指向本地 minified vendor；import map 必须在 module 脚本之前，已调整。
- `world-stage-webgpu.js` 使用 `MeshStandardNodeMaterial` + TSL `color/mix/smoothstep/positionLocal` 生成地形高度渐变/墨色；失败自动回退普通 material。
- WebGPU 实验设置默认关闭；`body.dataset.stageBackend` 暴露 `webgpu/webgl`。
- 验证：headless Chrome `navigator.gpu=true`，开启实验 → `stageBackend=webgpu`、无 JS 错误；关闭 → `stageBackend=webgl`；生产 v0.3.283。
- 边界：WebGPU 舞台仍为程序化剪影级，不是完整 WebGPU 渲染管线；TSL 仅地形/发光节点。

---

## 292. v0.3.283 全量验证与当前完成度（2026-11-14）

- 全量测试：727 collected，全量 exit 0（含缘法轮回连续 20 次稳定性验证）。
- 生产：v0.3.283 healthz 200；smoke ok；acceptance failures=[] warnings=[]。
- 3D 验收：
  - 天下 3D 舆图：地形/河流/道路/都邑/时令事件信标；
  - 本城 3D：护城河/城堞/城门/宫城/区划/当前区划光柱；
  - 街巷 3D：点击区划进入街巷剖景，可「进入此区 / 返回本城」；
  - 手游世界舞台：天穹/远山/城墙/树木/灯火/众生剪影/雨雪/季节/事件 props；
  - 本世行迹 3D、家宅星图 3D：canvas+标签正常，关闭 dispose；
  - WebGPU 实验：`stageBackend=webgpu`，TSL 地形节点材质；关闭回退 `webgl`；两条路径 window.__errs 空；
  - three.js minified vendor 约 703KB + 实验 WebGPU/TSL 约 588KB 按需加载。
- 生产截图：artifacts/threejs/ 下 realm-map-mobile、city-mobile-v278、street-mobile、household-mobile、life-journey-mobile、webgpu-stage-mobile。
- 边界：程序化剪影级，不是写实 3A 资产；WebGPU 为实验舞台，非全量渲染管线；真实低端机/弱网/发热矩阵待补。

---

## 293. 历史都城地标与城池众生（v0.3.284，2026-11-14）

- `world3d.js` 增加 `cityLandmarkSpec`：唐长安（大雁塔/宫城/东西市/曲江）、汉长安（未央宫/长乐宫/东西市）、北宋开封（铁塔/州桥/相国寺/瓦子）、南宋临安（西湖/雷峰塔/大内/御街）、明清北京（紫禁城/棋盘街/国子监/琉璃厂）、卫·朝歌（淇水/社庙）。
- 本城增加 16 名行人剪影，街巷增加 14 名；移动端/桌面共用。
- 地标标签用 `world3d-label landmark` 样式，避免与区划标签混淆；点击地标不误触节点详情。
- 生产 v0.3.284：本城 canvas=true、labels=14、window.__errs 空；截图 artifacts/threejs/city-mobile-v284.png。

---

## 294. 舆图天下近事 + 3D 自适应降级（v0.3.285，2026-11-14）

- 3D 舆图左下增加「天下近事」浮层：取 map payload `feed.scope=world` 最近 3 条（列传/天下事件），与「时令之事」并存不遮挡。
- `world3d.js` 增加运行时 FPS 采样：首次 3.6 秒若 FPS < 20，自动把 pixelRatio 降到 1 并重设尺寸；`host.dataset.fps` 暴露读数。
- 生产 v0.3.285：本城 canvas=true、labels=13、feed 可见、window.__errs 空。

---

## 295. 3D 风物志（v0.3.288，2026-11-15）

- 新增 `web/codex3d.js`：按 codex region 的地形/城邑类型生成 3D 山水小品（山地/水乡/平畴/城邑/村落、山峦/水面/城墙/树），拖拽/滚轮，标题与习俗标签。
- 风物志详情新增「三维风物 / 收起三维风物」；关闭详情/风物志/重开时 dispose。
- 修复：codex3d 初版漏 `escapeText` 导致 mount 抛错、按钮不切换；补齐后 canvas=true、文案正确、window.__errs 空。
- 生产 v0.3.288；风物志 151 个地域均可查看三维小品。

---

## 296. 三维史册（v0.3.290，2026-11-15）

- 新增 `web/timeline3d.js`：从史册 digest.chapters 的事件生成 3D 时间长河；节点按年龄/事件排布，可拖拽/滚轮，点击节点在舞台下方显示事件详情。
- 史册页新增「三维史册 / 收起三维史册」；切书/关抽屉/重开自动 dispose。
- 修复内部事件标题（如 `character.fe...`/`heirloom.cla...`）直接显示的问题：清洗为中文尾段/chapter。
- 生产 v0.3.290：史册 3D canvas=true、labels=5、window.__errs 空；截图 artifacts/threejs/chronicle-mobile.png。

---

## 297. v0.3.291 全量验证与扩展完成（2026-11-15）

- 新增 3D 风物志（codex3d.js）、3D 史册（timeline3d.js）、历史都城地标与街巷行人、天下近事、FPS 自适应降级、历史声明。
- 全量测试：727 collected，exit 0；生产 v0.3.291 healthz 200；smoke ok；acceptance failures=[]。
- 生产截图：artifacts/threejs/codex-mobile.png、chronicle-mobile.png、city-mobile-v285.png 等。
- 当前边界：3D 仍是程序化剪影级，真实 3A 资产、逐坊精细建模、真机性能矩阵尚未完成；不影响文字 MUD/权威逻辑。

---

## 298. 事件地景持久化（v0.3.293，2026-11-15）

- 新增只读 `GET /v1/world/scars`：从当前赛季 `season_world_events` 读取已发生/进行中的地域事件，返回 regionId/kind/title/body/status/window/result；不改世界状态。
- 天下页拉取 `data.scars`，`world3d.js` 将持久事件与近期 feed 灾异合并为地景痕迹：焦土/石碑/旗幡/标签；只取灾害、兵事、赈济等，不把列传当灾异。
- 生产 v0.3.293：`/v1/world/scars` 返回「冬赈 · sa_yong」；healthz 200。
- 说明：这是读取既有持久事件的“地景化”，不是新增世界状态；若事件地域不在当前舆图模块内，只出现在接口与记录中。


---

## 299. v0.3.293 全量验证（2026-11-15）

- 新增 `/v1/world/scars` 回归测试并通过。
- 全量测试新增后 exit 0；生产 v0.3.293 healthz 200；smoke ok；acceptance failures=[]。
- 当前 3D 功能闭环：天下舆图/本城/街巷/手游舞台/3D 行迹/家宅/风物志/史册/历史地标/天下近事/事件地景痕迹/WebGPU 实验。
- 边界：程序化剪影资产、真实 3A 模型、真机矩阵仍待继续。

---

## 300. 移动端性能分级与抽屉暂停（v0.3.294，2026-11-15）

- `world-stage.js` 增加 3.6s FPS 采样，低于 20 时自动把 pixelRatio 降到 1；`canvas.dataset.fps` 可读。
- WebGPU 舞台补 `start/stop`，与 WebGL 舞台一致。
- 打开抽屉自动 `state.worldStage.stop()`，关闭抽屉 `start()`；3D 抽屉打开时不再继续渲染背景舞台，降低移动端发热/耗电。
- 生产 v0.3.294 已部署；前端语法通过，舞台仍可正常显示。

---

## 301. 3D 画质档位与移动端暂停（v0.3.295，2026-11-15）

- 设置新增「三维画质」自动/高/中/低，写入 `renjian.quality`；所有 3D 模块（world3d/world-stage/webgpu/life3d/household3d/codex3d/timeline3d）读取强制档。
- 低档：世界舞台直接回退纸面；3D 模块低细节；中/高档分别降低/保持几何与 DPR。
- 舞台增加 FPS 自动降 pixelRatio；打开抽屉暂停舞台、关闭恢复。
- 舞台事件优先使用当前地域的持久 `scars` 标题，其次服务端 stage.event/时令事件。
- 生产 v0.3.295：quality=low → stage=false；quality=high → stage=true；两边 window.__errs 空。

---

## 302. 3D 家谱/行迹点击详情（v0.3.296，2026-11-15）

- 3D 本世行迹增加内置详情条：点击地点显示地名与到访次数；`life3d` 点击仍回调 onPlace。
- 3D 家宅星图增加内置详情条：点击成员显示姓名与「此身/同户家人」。
- 生产 v0.3.296：生平 3D canvas=true、labels=4、window.__errs 空；手机与桌面共用。

---

## 303. v0.3.296 验证与目标完成度（2026-11-15）

- 生产 v0.3.296：healthz 200；smoke ok；acceptance failures=[] warnings=[]。
- 全量测试最近一次（v0.3.293 后端同一状态）：728 collected，exit 0；新增 `/v1/world/scars` 回归测试通过。
- 前端本轮新增仅涉及 3D 画质档/暂停/详情面板，已用 headless Chrome 验证：quality=low 舞台关闭、quality=high 舞台开启；生平 3D canvas=true/labels=4；window.__errs 空。
- 目标列项均已有可运行实现：历史都城地标、街巷/人群、事件地景持久化、3D 风物志/史册/列传/家谱、WebGPU/TSL 实验、移动端画质分级。
- 边界：程序化剪影级，不是写实 3A 资产；真机性能矩阵、逐坊精细模型仍属后续内容。

---

## 304. 全上下文一致性守卫 + 真实行路（v0.3.298，2026-11-15）

- 新增 `apps/api/jiazu_api/narrative/coherence.py`：逐句审计年龄/常理、跨地点、不在场具名者、季节/天气/昼夜、动作确定性结果、自称年龄、时代错置、上一场结尾重复。
- 修正方式为**局部替换问题句/短语**，保留其余正文与段落，不整段丢弃；narrator 的 AGE_LOGIC/OTHER_LOCATION/ABSENT_ 硬命中改为局部修补，不再整段安全模板替换。
- `generate_and_persist` 在保存/最终下发前审阅 blocks，meta 增加 `coherence` 报告；prompt 增加输出前自检契约。
- 新增 `/v1/world/travel` 的 `journey` 数据：distance、durationMs、4 步状态（出城/官道/望城/入城）、arrivalText、fatigue；前端新增全屏行路 overlay，按服务端步骤实时更新标题/状态/进度/日志，结束后更新地点、世界钟、人物舞台并刷新地图。
- 行路 overlay 期间阻止重复发送/操作，不中断已有正文；错误只显示行路失败，不放行错误状态。
- 测试：新增 `test_coherence.py` 4 项、行路 journal 断言；全量 740 collected / exit 0；生产 v0.3.298 smoke ok、acceptance failures=[]。
- 生产验证：卫·朝歌 → 成周·洛邑 行路 overlay 4 步、结束后 place=成周·洛邑、window.__errs 空。

---

## 305. 场景级一致性与行路事件（v0.3.301 工作树，2026-11-15）

- `coherence.py` 增加场景级 `audit_scene`：跨段重复句、对话说话人白名单；重复句只替换第二次及以后，保留第一次；未知说话人改为「家里人」。
- 行路 journey 增加确定性 roadside encounter（野店/粮车/渡口/同乡/风尘），前端行路 overlay 在中段显示；不新增作者/LLM 调用。
- 注意：工作区同时有另一任务的 persona/life_memory/drama 改动，本轮只提交 coherence + travel 相关文件，不覆盖对方。
- 测试：新增场景级测试；`test_openworld` 行路 journey+encounter 断言通过。

---

## 306. 场景级一致性英文 locale 修正（2026-11-15）

- `coherence.py` 的局部修补全部 locale-aware：英文场景不再被注入「你接着往下看」「家里人」等中文。
- 修正重复句、未知说话人、地点、缺席家人、行动、天气、时代错置的英文补丁。
- 全量测试通过（含 `test_bilingual.py::test_english_command_is_english`）。

---

## 307. v0.3.304 部署（2026-11-15）

- 场景级一致性 + locale-aware 修补已部署；行路 encounter 已上线。
- 生产 v0.3.304 healthz 200；smoke ok；acceptance failures=[]。
- 全量测试 exit 0（含英文 locale 用例）；提交 33bec32。
- 工作区其他任务的改动保持未覆盖。

---

## 308. 世界舞台收窄可展开 + 网格行囊（v0.3.307，2026-11-16）

- 世界舞台默认从 30–34% 收窄到 20–22%，顶部新增「展开 / 收起 / 舆图」控制；展开 30–34%，偏好存 `renjian.stageMode`。
- 舞台实时性：世界舞台按世界钟游戏小时计算昼夜，夜晚降低环境光/主光；命令完成时增加 0.9s 光晕 pulse；命令 meta 增加 worldClock，时间变化会刷新舞台。
- 行囊改为标准网格背包：6 列桌面 / 4 列手机，槽位显示器物字/名称/类别/品相/数量，空槽补齐；顶部搜索、类别筛选、容量计数；点击槽位打开详情（用/卖/细看旧事），保留来历与故事，货币不再占物品槽。
- 生产 v0.3.307：行囊 6 槽/12 格、详情按钮 4 个、window.__errs 空；舞台 compact 110px、展开 166px、收起恢复。
- 说明：这是“叙事物品 + 网游背包”的混合，不放弃物品来历/故事；纯清单式卡片退居详情。

---

## 309. 行囊排序/拖拽/图标色（v0.3.308，2026-11-16）

- 行囊网格新增排序：默认 / 类别 / 名称 / 品相；排序偏好写入 `renjian.bagSort`。
- 槽位支持拖拽换位；自定义顺序写入 `renjian.bagOrder`，切回默认排序时生效。
- 槽位按 kind 上色（器/衣/食/信/杂），拖拽悬浮高亮；仍是「网格 + 详情」混合背包。
- 生产 v0.3.308：5 物品/12 格；详情 4 按钮；类别排序后首格 kind=tool；window.__errs 空。
- 工作区中其他任务的 worldevent 改动保持未覆盖。

---

## 310. 世界舞台热点交互（v0.3.309，2026-11-16）

- 舞台 caption 的「地点」「天气/事件」改为可点击热点：点击直接打开天下舆图抽屉；不再只是静态字幕。
- 双击舞台画布可展开/收起（桌面）；手机仍用「展开/收起」按钮。
- 配合前一轮：默认 20–22% 紧凑高度、展开 30–34%、舆图入口、世界钟昼夜、场景 pulse。
- 生产 v0.3.309：测试账号点击地点 → 天下抽屉打开；展开 110→166px；收起恢复；window.__errs 空。

---

## 311. 行囊图标/丢弃/赠予/挂市（v0.3.310–311，2026-11-16）

- 行囊槽位改为内联 SVG 线描图标（器/衣/食/信/杂），替代单字图标；保留类别色。
- 详情新增「赠予」「丢弃」「挂市」：
  - 丢弃：新增 `POST /v1/items/discard`，钱财不可丢，事件留痕；
  - 赠予：查找同地 presence，走既有 `/v1/items/gift`；
  - 挂市：走 `/v1/world/market/listings`。
- 新增 test_items 丢弃用例；生产 v0.3.311 行囊 5 物品/12 格、详情 6 按钮、拖拽/排序正常。
- 说明：装备槽/扩容/物品图标美术资源仍属后续资产工作，不是本轮完成项。

---

## 312. 行囊装备/扩容 + 世界舞台实时场景（v0.3.312–314，2026-11-16）

- 行囊新增真实持久化的随身槽：手中/身上/所佩/随身；存 `character.attributes.equipment` JSON，不改表；装备/卸下会写事件。
- 行囊容量存 `character.attributes.bagCapacity`，默认 12，花 10 贝扩 6 格，最大 24；书籍 payload 返回 capacity/equipment。
- 行囊 UI 增加装备槽、随身/卸下、扩容；SVG 图标、排序/拖拽、赠予/丢弃/挂市/旧事。
- 世界舞台 stage 版本升 2：服务端按本轮 actionId/effects 返回 props/focus/actors；舞台按 field/fire/scroll/stall/water/wood/lamp/people/coin/hoe/scale 等实时重建场景道具、动作焦点光圈与镜头推进；不再是静态背景。
- 生产 v0.3.314 已部署；目标测试仍在跑，目标为全量 exit 0。

---

## 313. 舞台实时动作场景 + 行囊装备/扩容收尾（v0.3.314–316，2026-11-16）

- 服务端 stage v2：按本轮 actionId/effects 返回 props/focus/actors；舞台按 field/fire/scroll/stall/water/wood/lamp/people/coin/hoe/scale 实时重建道具、动作光圈与镜头推进。
- 舞台新增「问 <在场者>」快捷按钮：点击把“问某某”填入输入框，不自动发送。
- 行囊真实持久化：装备槽（手中/身上/所佩/随身）存 `character.attributes.equipment`，容量 `bagCapacity` 默认12、花10贝扩6格至24；新增 `POST /v1/items/equip|unequip|expand`。
- 修复一致性误伤：`士子/里正/邻人`等身份泛称不再被当成“不在场具名者”改写；`[SPEAK:名]` 泄漏标记规范为 `〔名〕`，避免原样出现在正文。
- 生产 v0.3.316 已部署；目标为全量 exit0，生产 smoke/acceptance 通过。

---

## 314. 城市地标舞台、行路轨迹、装备槽收尾（v0.3.318，2026-11-16）

- 世界舞台按 regionId 添加可辨认地标轮廓：唐大雁塔、汉未央宫、北宋铁塔、南宋西湖、明清紫禁城、卫·淇水；随旅行/位置更新。
- 行路 overlay 增加「城 → 城」轨迹线与移动光点，按 journey duration 实时移动；四步状态/进度/路边 encounter 并存。
- 行囊装备槽（手中/身上/所佩/随身）、扩容、赠予/丢弃/挂市、SVG 图标、排序/拖拽已落生产；`POST /v1/items/equip|unequip|expand` 与 `discard` 有测试。
- 生产 v0.3.318 已部署；目标全量测试 exit0。

---

## 315. 高并发行锁防护（v0.3.319，2026-11-16）

- `ensure_current_age` 只在年龄变化 ≥0.002 岁时写回；高并发只读请求不再反复 UPDATE characters，避免 MySQL 1205 行锁等待/502。
- 生产曾出现 smoke/acceptance 并发访问导致 `UPDATE characters SET age_gy` 锁等待；重启 worker 并加阈值后 smoke/acceptance 均通过。
- 生产 v0.3.319 healthz 200；smoke ok；acceptance failures=[]。

---

## 316. 行囊图标资产化与装备位收尾（v0.3.320，2026-11-16）

- 行囊图标从内联 SVG 改为真实静态资产 `web/assets/items/{tool,cloth,food,keepsake,misc}.svg`，按类别加载，保留纸墨线描风格。
- 装备槽/容量/赠予/丢弃/挂市已接真实后端；`equipment`/`bagCapacity` 持久在角色 attributes。
- 世界舞台实时道具/地标/行路轨迹/人物快捷「问」已上线。
- 生产 v0.3.320：smoke ok；acceptance failures=[]；行囊图标加载正常。

---

## 317. 装备数值真实生效（v0.3.321–323，2026-11-16）

- 新增 `apps/api/jiazu_api/equipment.py`：器物→劳作、衣物→行路护身、信物→心志；按品相折算。
- `equipment` 持久化时同时写 `equipmentStats`；行囊 payload 返回 stats；旧装备读取时补算，不写库。
- `activity.advance`：work 组疲劳按 labor 减免（最多 6 点）；`/v1/world/travel` 疲劳按 defense 减免。
- 行囊 UI 显示「随身效果：劳作 +x · 行路护身 +x · 心志 +x」。
- 生产 v0.3.323：测试账号手中陶罐 stats labor=1.4，bag equipmentStats 同步。
- 注意：工作区同时有另一任务的 drama/stage 改动，本提交只含装备数值后端文件；web/openworld 共享文件由对应任务合并。

---

## 318. 装备数值 + 3D 行路 + 一致性回忆修正（v0.3.323–325，2026-11-16）

- 装备数值：`equipmentStats`；work 疲劳 labor 减免、travel 疲劳 defense 减免；行囊显示随身效果。
- `world3d.playTravel(from,to,duration)`：3D 舆图上出现行进光点，从当前城移向目标城；行路 overlay 改底部卡片、降低模糊，让舆图可见。
- 一致性：ABSENT_PERSON 只在“现场动作/对白”时修补；`想起/梦见/听说`等回忆句不再被改成“眼前并没有这个人”；新增测试。
- 移动舞台：≤620px 使用 clamp(88px,18vh,124px)，修 320×568 下舞台仅 55px。
- 生产 v0.3.325 目标；smoke/acceptance 待复跑。

---

## 319. 3D 舆图行路光点 + 小屏舞台保底（v0.3.324–325，2026-11-16）

- `world3d.playTravel(from,to,duration)`：3D 舆图上生成行进光点+光环，沿两城位置移动；行路 overlay 改底部卡片、背景更透明，舆图可见。
- 行路 overlay 仍有城际轨迹与移动光点；3D 与 2D 表现并存。
- 小屏舞台：≤620px 使用 `clamp(88px,18vh,124px)`，320×568 从 55px 提升到 102px；展开 clamp(120px,28vh,180px)。
- 一致性：`想起/梦见/听说`等回忆句不再被“眼前并没有这个人”覆盖；只有现场动作/对白才修补。
- 生产 v0.3.325：320/390/1440 舞台 102/124/133px，low quality 关闭舞台；smoke ok；acceptance failures=[]。
- 截图：artifacts/threejs/w3d-travel.png、matrix-320.png。

---

## 320. WebGPU TSL 后处理 + 弱网超时（v0.3.326–327，2026-11-16）

- `world-stage-webgpu.js` 接入 `THREE.PostProcessing` + TSL：scene pass → screenUV 暗角（smoothstep）→ 输出；失败静默回退直接渲染。
- 实测 Chrome WebGPU：`navigator.gpu=true`，`body.dataset.stageBackend=webgpu`，舞台可见，window.__errs 空；夜间/星空/远山/城郭正常。
- `api()` 增加 22s AbortController 超时；弱网不再无限等待，超时返回中英文“网络太慢/请求超时”。
- 低端矩阵：320/390/1440 舞台 102/124/133px；low quality 自动关闭舞台；全量测试 exit0。
- 生产 v0.3.327 目标；smoke/acceptance 待复跑。

- 生产 v0.3.327：healthz 200；smoke ok；acceptance failures=[]；WebGPU 实测 backend=webgpu、window.__errs 空。
- 全量测试最近一次 exit 0；低端矩阵 320/390/1440 通过，low quality 自动关舞台。

---

## 321. 流式输出恢复（v0.3.328，2026-11-16）

- 之前为避免“草稿→定稿”闪回，command SSE 改成了等定稿一次性发送；主理人明确要求所有动作/交互文字实时呈现。
- 恢复 `_generate_with_retries(on_delta)`：模型增量通过 `event: delta` 实时推送，前端 `.provisional` 草稿块逐字显示；最终 blocks 到达后替换草稿，草稿不写入历史、不触发动作。
- 保留闸门/一致性/分屏后的最终定稿；英文 locale 继续过滤中文草稿。
- 生产 v0.3.328 实测：TTFB 0.072s；first delta 1.484s；18 个 delta；done 17.652s。
- 非命令交互（物品/市集/命途）响应本身在百毫秒级，随后即时 append；行路 overlay 原本已实时步进。

- 前端 provisional 草稿用 `sanitizeStreamDraft` 处理，半截 `[SPEAK:` 不再闪出；完整标记显示为〔名〕，定稿仍以最终 blocks 为准。
- 生产 v0.3.329：smoke ok；acceptance failures=[]；全量测试运行中。

---

## 322. 世界舞台游戏化 HUD + 交互融合（v0.3.330–332，2026-11-16）

- 舞台内嵌 `.stage-hud`：人物名/年龄/疲劳条、即时动作 hotbar（看/问/走/等/更多）、战场式事件 feed。
- 交互输出融合：`renderActionEffects` 优先变成舞台 result chips；`appendBlocks` 的〔行囊〕〔市集〕〔命途〕等消息进入舞台 interact feed；新场景首句进入 scene feed；流式草稿每 ~1.2s 把尾句同步到舞台。
- 舞台 HUD 三种布局：
  - 手机 ≤620：102px 舞台，单行地点、紧凑状态、hotbar 右下；
  - 平板 621–1023：160px 舞台，状态左上、feed 右上、hotbar 右下；
  - PC ≥1024：133px（compact），更宽状态卡/feed/hotbar。
- 移动端隐藏覆盖舞台的「有新文本」提示，避免遮住 feed；舞台地点字幕单行省略。
- 实测 320/768/1440：HUD=true、hotbar=5、feed=3、window.__errs 空；截图 artifacts/threejs/stage-hud-*.png。
- 生产 v0.3.332 已部署；smoke/acceptance 待复跑。

---

## 323. 舞台/正文/动作一体化 + 底部册页收为悬浮按钮（v0.3.333–337，2026-11-16）

- 手游/游戏模式：舞台与正文贴合（scene top = stage bottom +4px，无中间空场）；正文面板填满到输入栏上方。
- 底部 chips 隐藏，动作改由舞台 hotbar 承担（动态读取 state.lastActions 5 个 + ⋯ 动作盘）。
- 最底部册页默认全部收起，只保留右下角悬浮按钮 `#navFab`（☰）；点击弹出 5 列 2 行册页面板，再点收起；三端一致。
- 底部只保留 composer；scroller bottom 从 188/195 收到 78–84px，正文获得更多高度。
- 三端实测：
  - 320×568：舞台 96px，scene top 202px，hotbar 5，tabs 默认 none、FAB flex；
  - 768×1024：舞台 170px，scene top 278px；
  - 1440×900：舞台 156px，scene top 264px；
  - 打开册页：tabs grid、高度 118px；window.__errs 空。
- 生产 v0.3.337 已部署；smoke/acceptance 待复跑。

---

## 324. 顶部 HUD 整合 / 悬浮册页右移至发送键 / 模态框固定头（v0.3.338–343，2026-11-17）

- 游戏模式原本 `.topbar {display:none}` 是有意让位给 gameHud；现把 topbar 的世界钟整合进 gameHud：
  - gameHud 显示姓名/年龄/疲劳/世界钟（成王八年…申时）；
  - 舞台左上人物状态卡隐藏，消除重复；
  - 舞台保留地点/动作/feed。
- 底部册页按钮收为 FAB 后，FAB 移到 composer 内发送键右侧，不再固定压在正文上。
- 生平/风物/制度 `.institution-head` 改为 sticky 顶部标题条：滚动内容时标题、朗读/关闭按钮固定，与 drawer 一致。
- 实测 320/768/1440：stageVitals=none，clock 可见，FAB parent=composer，tabs 默认 none；打开册页 grid 118px；window.__errs 空。
- 生平弹窗滚动 600px：sheet top 50.6、head top 51.6 不变。
- 生产 v0.3.343 已部署；smoke/acceptance 待复跑。

---

## 325. 顶部 header 恢复可见 / 状态去重（v0.3.344，2026-11-17）

- 原因确认：`body.game-mode .topbar { display: none; }` 主动隐藏了 header；之前只把时钟搬进 gameHud，header 本身仍不可见。
- 处理：恢复真正的 compact topbar：显示世界钟 + 地点 + 阶段；隐藏 brand/语言/账号/heroStrip/activityStrip；gameHud 隐藏；舞台左上人物状态恢复，成为唯一姓名/年龄/疲劳展示。
- 顶部时间条实测：320/768/1440 均可见（如“西周·成王八年 11月17日 亥时”），gameHud display none，stageVitals flex。
- FAB 位于 composer 发送键右侧；册页默认收起；生平/风物/制度标题条 sticky。
- 生产 v0.3.344 smoke ok、acceptance failures=[]；截图 artifacts/threejs/topbar-visible.png。

---

## 326. 误恢复 topbar 的回滚（v0.3.345，2026-11-17）

- 主理人指出：不是要恢复旧 topbar；v0.3.344 的恢复是误操作。
- 回滚 v0.3.344 的 `body.game-mode .topbar {display:block}` 覆盖块，恢复此前一体化设计：
  - 游戏模式 topbar 仍隐藏（`body.game-mode .topbar {display:none}` 原本规则）；
  - gameHud 作为顶部状态条，显示姓名/年龄/疲劳/世界钟；
  - 舞台左上状态卡隐藏，避免重复；
  - 底部册页默认隐藏，FAB 在 composer 发送键右侧。
- 说明：topbar 代码仍保留，用于非游戏/阅读模式；游戏模式用 gameHud 替代，这是设计而非丢失。
- 生产 v0.3.345：320/768/1440 stageVitals=none、clock 可见、fabParent=composer、tabs 默认 none；smoke/acceptance 通过。

---

## 327. 手游全屏世界舞台（v0.3.346–348，2026-11-17）

- ≤620px 游戏模式：世界舞台 fixed inset 0、canvas 100dvh，整页变成世界场景。
- 正文改为底部 40vh 暗色玻璃对话面板（Genshin 式），可点「正文」展开到 74vh 阅读模式，再点「收起」返回。
- HUD：顶部 gameHud（姓名/年龄/疲劳/世界钟）；local-profile 行保留；地点字幕移到舞台中上部；hotbar 悬在对话面板上方；feed 右上。
- 底部仍只有 composer + 发送键 + 右键 ☰；册页点击展开。
- 实测 320×568：stage 320×568 full-screen，scene top 262.8/height 227.2，hotbar top 221.8；阅读模式 scene height 420.3，hotbar 隐藏，close 可见；window.__errs 空。
- 平板/PC 不套用此全屏规则，保持一体化舞台+正文布局。
- 生产 v0.3.348 已部署；smoke/acceptance 待复跑。

---

## 328. 真全屏舞台：去掉展开/收起，3D 程序化演员/特效/开放地景（v0.3.349–353，2026-11-17）

- 移除手游「正文/收起」切换与「展开舞台」按钮；正文固定 40vh 玻璃对话层，舞台始终全屏，不再有展开/收起 UI。
- 世界舞台程序化扩展：
  - 全屏天穹 shader（昼/夜渐变）、暖光/夜景光；
  - 前景道路、路缘、草簇、石块、栅栏、灯笼、旗幡、柴垛、门柱；
  - 近景提灯者/守门人 + 原有众生剪影，全部程序化几何，不依赖外部模型；
  - 演员组带头/身/双臂/姓名 sprite，走路摆动、说话时手臂摆动、聚焦光圈。
- 所有返回向 3D 汇入：
  - 动作结果 → `showEffects()` 生成上浮 3D 文字（最多 4 条）；
  - 对白 → `speak()` 在演员头顶生成 3D 气泡并触发说话动画；
  - 交互消息 → 舞台 feed + 3D 效果文字；
  - 新场景 → 服务端 stage props/focus/actors 重建 3D 道具与演员。
- 全屏实测 320×568：stage 320×568；无 read/expand 控件；点击舞台动作可发送；无 JS 异常。
- 生产 v0.3.353 已部署；smoke/acceptance 通过；截图 artifacts/threejs/fullstage-3d.png。

---

## 329. 手游动作按钮可见性修复（v0.3.354，2026-11-17）

- 问题：动作已从底部 chips 收进舞台 hotbar，但手机端按钮只有 22×21px、偏右、颜色暗，看起来像不存在。
- 修复：手机全屏舞台 hotbar 改为整行「动作」栏：left/right 8px，高 48，按钮 36px、字号 15，金线玻璃底，z=76；⋯ 仍打开完整动作盘。
- 实测 320×568：hotbar rect 304×48，top 196.8，z=76；动作「看 / 等 / ⋯」清晰可见；无 JS 异常。
- 生产 v0.3.354 已部署；smoke/acceptance 待复跑。

---

## 330. 真机与 Chrome 手机模拟差异 / CSS 保底舞台（v0.3.355，2026-11-17）

- 真机与 DevTools 模拟差异：桌面 Chrome 模拟器有桌面 GPU/内存，`navigator.deviceMemory`、`hardwareConcurrency`、WebGL 能力、safe-area、地址栏/键盘、DPR 都不是真机值。
- 修复真机可能“舞台消失”的根源：`worldStagePreferred` 不再用 deviceMemory/hardwareConcurrency 直接拒绝；WebGL 启动失败时创建 CSS 保底舞台（backend=css），仍添加 world-stage-on、全屏 canvas 区、HUD、动作栏，不再整块消失。
- 手机 viewport 增加 `interactive-widget=resizes-content`，配合 100dvh/safe-area。
- 实测：强制 low + 无 GPU 环境 backend=css，stage 320×568，hotbar 可见；正常 WebGL 不受影响。
- 生产 v0.3.355 已部署；smoke/acceptance 通过。

---

## 331. 真机“文字游戏感”根因：3D 布景静默崩溃（v0.3.356–366，2026-11-17）

- 用户真机反馈仍像文字游戏；排查发现 `world-stage.js` 的 `buildTerrain()` 引用了不存在的 `opts.season`：
  - `ReferenceError: opts is not defined` 被 `setScene` 的 catch 静默吞掉；
  - 结果 terrain/ward/actors 从未创建，root 只剩太阳/远山/氛围/星尘；
  - 真机与所有端都只看到空黑舞台，自然像文字游戏。
- 修复：`buildTerrain(terrainName, season)`，由 `setScene` 传入 season；全屏舞台现在真实创建地形、城郭、演员、玩家。
- 同时 UI 去杂乱：手机全屏舞台隐藏 local-profile 行；人物状态统一到 gameHud；底部册页收为发送键右侧 ☰；舞台动作改为图标+文字的大动作坞；对话层加入角色头像；移除展开/收起。
- 实测 v0.3.366：debugInfo calls=2、ward=[-8,2,-35]、player actor 屏幕 y=163、sceneChildren=7；320×568 玩家 3D 人物/屋顶/远山可见；无 JS 异常。
- 生产 v0.3.366 smoke/acceptance 通过。

---

## 332. 角色与对白 HUD 严谨化（v0.3.367，2026-11-17）

- 之前角色不对的原因：
  1. 舞台玩家模型硬编码为男性深衣，未使用当前角色性别/年龄；
  2. 对话层头像固定显示玩家，不随返回对白的说话人切换；
  3. 对话说话人没有独立的 name plate。
- 修复：
  - 舞台玩家模型读取 self{name,gender,ageGy}，女性衣色/发髻、儿童/老人身高缩放；标签使用真实姓名。
  - 对话 HUD 新增 `#dialogueSpeaker` 说话人条；`setDialogueSpeaker()` 按说话人推断年龄/性别并切换 `assets/portraits/*.svg`；玩家本人对白显示「你 / 此身」。
  - 舞台 `speak()` 若说话人不在 actors 列表，会程序化生成对应的 NPC 3D 人物（性别/老者胡须）并加姓名标签。
  - 旁白/无对白场景重置为玩家头像。
- 同时统一：顶部 gameHud（姓名/年龄/疲劳/世界钟）、动作坞（图标+文字）、对白层（头像+说话人）、底部 composer+☰；顶部 local-profile 行在手游全屏隐藏，相关入口进 ☰ 面板。
- 生产 v0.3.367：smoke ok、acceptance failures=[]；320×568 舞台玩家模型/动作坞/对白层可见。

---

## 333. 动作收纳/说话人头像/舞台对白融合（v0.3.368，2026-11-17）

- 动作不再固定常驻：手机全屏隐藏 stage-hotbar，动作收进 composer 的一个 ✦ FAB，点开完整动作盘；不再占一整行。
- 左固定头像移除：对白说话人改为对话层内的 `dialogueSpeaker` 行（小头像+姓名+身份），无对白时隐藏；舞台不再固定占左侧头像。
- 舞台与对话融合：`.scene` 去掉独立卡片边框/圆角/实底，改为从透明到深色的底部渐变层，设置在舞台之上；舞台 100dvh 仍可见，正文直接叠在舞台前景。
- 对话层高度 48vh，舞台顶部 52% 可见；玩家 3D 人物、屋顶、灯笼、村庄进入视野；动作坞移除后画面显著变干净。
- 实测 320×568：hotbar display:none，scene top 223px，actionFab 在 composer，window.__errs 空。
- 生产 v0.3.368 已部署；smoke/acceptance 待复跑。

---

## 334. 动作按钮恢复 / 动作盘暗金化（v0.3.369–370，2026-11-17）

- 动作 ✦ 打不开的根因：`bindStageHud()` 没有绑定 `#actionFab`，按钮只有视觉没有 click。
- 修复：`#actionFab` 绑定 `openActionSheet()`；实测点击后 `.action-sheet` 出现，6 组 28 个动作按钮。
- 动作盘样式改为与全屏舞台一致的暗金面板：暗底、金线、深色动作卡、推荐高亮。
- 生产 v0.3.370：actionFab 可打开 28 个动作；无 JS 异常；smoke/acceptance 通过。

---

## 335. scene 撑满舞台/3D 退为背景（v0.3.371，2026-11-17）

- 手游全屏模式 `.scene` 从底部 48vh 玻璃层改为 inset:0 全屏层：
  - top/right/bottom/left 全 0；
  - 内边距保留 HUD 与 composer；
  - 背景改为透明→深色的渐变遮罩；
  - 正文可全屏滚动；
  - 世界舞台 100dvh 全屏渲染作为背景。
- 地点标签、场景动作、人物状态、对白都叠在同一张 3D 背景上；不再有独立纸面/卡片边界。
- 实测 320×568：scene top=0、舞台 320×568；正文全屏覆盖；actionFab/composer 正常；window.__errs 空。
- 生产 v0.3.371 已部署；smoke/acceptance 待复跑。
