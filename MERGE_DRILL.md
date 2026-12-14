# 合服/跨服数据合并演练说明

## 1. 当前状态

```text
单大区
3 分线
crossServer = false
mergeEnabled = false
```

分线不是跨服。跨服/合服仍需要多实例、数据合并演练和回滚方案。

## 2. 已提供的工具

```text
GET /v1/world/cluster
scripts/merge_readiness.py       # 静态检查 91 表唯一键
scripts/merge_shards_dryrun.py   # 两库只读比对（SQLite 演练）
scripts/merge_schema_drill.py    # 建两个 92 表临时库 + 种子冲突 + 自动比对
scripts/export_shard_snapshot.py # 只读源库导出 SQLite 快照
```

## 3. Schema 级演练（无需第二套生产库）

```bash
PYTHONPATH=apps/api:packages/kernel .venv/bin/python scripts/merge_schema_drill.py
```

已实测：

```text
91 表全部建出
players 主键冲突 1
players 唯一名冲突 1（同名甲）
```

## 4. 真实快照导出（staging/只读副本）

```bash
DATABASE_URL='mysql+aiomysql://...' \
  python3 scripts/export_shard_snapshot.py --out /tmp/shard_a.db
```

- 只读源库；
- 按 ORM 92 表建 SQLite 快照；
- 不写生产。

已用 SQLite 源做冒烟：players 1 行 → 快照 1 行，比对检出同 ID/同名冲突。

2026-11-14 生产快照实跑：

```text
生产 MySQL 只读导出 → /tmp/prod_snap.db
687854 行 / 92 表
复制一份并模拟第二分片改名
比对：92 表，68 表主键冲突，27 表唯一键冲突，6 表标识冲突
```

说明：第二份是生产快照的改名副本，用于验证工具链；不是两套真实生产库合并。

## 5. 合并演练流程

1. 从两个待合并库各导出一份临时 SQLite 快照；
2. 跑：

```bash
python3 scripts/merge_shards_dryrun.py a.db b.db --json > merge_report.json
```

3. 重点看：
   - `pkCollisions`：主键冲突；
   - `uniqueCollisions`：唯一键冲突；
   - `keyCollisions`：玩家名/账号/宗族 code/赛季 index 冲突；
4. 对冲突逐项给出策略：
   - 随机 ID：重生成；
   - 玩家名：加后缀或改名券；
   - 宗族 code：加服前缀；
   - 赛季 index：按新序号重排；
5. 在 staging 做一次**全量导入 + 回归测试**；
6. 生产合并必须有停服窗口、备份、回滚脚本。

## 6. 不能做的事

- 不能在未演练的情况下直接合并生产库；
- 不能把“单大区分线”说成“跨服已完成”；
- 不能让两库同时写同一角色。

## 7. 2026-11-14 两套本地分片库演练

在没有第二套生产实例的前提下，额外做了一次**两个真实 SQLite 库**的演练：

```text
A：dev.db 快照（240 行，92 表）
B：A 的副本，全部主键加 b_ 前缀，玩家名/宗族 code/赛季 code/identity hash 做分片改名
```

命令：

```bash
# WAL 快照先 checkpoint，否则只读打开会失败
python3 - <<'PY'
import sqlite3
for p in ["/tmp/merge_local_a.db", "/tmp/merge_local_b.db"]:
    c = sqlite3.connect(p)
    c.execute("pragma wal_checkpoint(TRUNCATE)")
    c.execute("pragma journal_mode=DELETE")
    c.commit()
PY
python3 scripts/merge_shards_dryrun.py /tmp/merge_local_a.db /tmp/merge_local_b.db --json
```

结果：

```text
92 表，A/B 各 240 行
tablesOnlyA = []
tablesOnlyB = []
pkCollisions = 3（全部在 llm_calls 自增 id）
uniqueCollisions = characters / claims / relations / souls / volumes
keyCollisions = 无
```

### 发现

1. **自增审计表 `llm_calls` 的 id 会天然冲突**；合并前必须决定：
   - 丢弃/重编号 LLM 审计记录；
   - 或改成全局 ID。
2. **唯一键冲突不只在玩家名**：`characters`、`claims`、`relations`、`souls`、`volumes` 都有分片内唯一约束；合服脚本必须先列出并生成改名/重映射规则。
3. **WAL 快照不能直接只读打开**：导出后先 checkpoint 并转 DELETE journal，否则 `merge_shards_dryrun.py` 会报 unable to open database file。
4. 这次仍是**本地两库**，不是两套生产 MySQL；只证明工具链与冲突类型，不能当作跨服上线验收。

### 冲突处置计划工具

新增只读工具：

```bash
python3 scripts/merge_conflict_plan.py a.db b.db --out /tmp/merge_plan.json
```

它会读取预检结果并输出建议：

```text
characters  unique identity_id  → suffix_or_remap_second_shard_value
claims      unique identity_id  → suffix_or_remap_second_shard_value
llm_calls   primary_key         → drop_or_reassign_audit_rows
relations   unique from/to       → suffix_or_remap_second_shard_value
souls       unique player_id    → suffix_or_remap_second_shard_value
volumes     unique seq          → reindex_sequence
```

工具只给计划，不自动改数据。

### WAL 兼容

`merge_shards_dryrun.py` 现在遇到 WAL 只读打不开时会回退普通连接（仍只执行 SELECT），避免必须手工 checkpoint 才能比对；生产导出仍建议先 checkpoint。

### schema 演练

```bash
.venv/bin/python scripts/merge_schema_drill.py
```

结果：

```text
表结构一致：92/92
种子冲突：players 1 主键、2 唯一、1 名称冲突
```

工具链能正确检出冲突。

## 8. 2026-11-14 冲突重映射副本演练

新增：

```bash
python3 scripts/merge_remap_drill.py a.db b.db --out-c /tmp/shard_c.db
```

流程：

1. 只读预检 A vs B；
2. 生成冲突计划；
3. 复制 B → C；
4. 只改 C：
   - `llm_calls` 审计行删除；
   - 唯一键加 `_b` 后缀；
   - `volumes.seq` 重编号 +1000；
   - 其他主键加 `b_` 前缀；
5. 再只读比对 A vs C。

本地两库结果：

```text
before:
  tablesWithPkCollision = 1
  tablesWithUniqueCollision = 5
  tablesWithKeyCollision = 0

after:
  tablesWithPkCollision = 0
  tablesWithUniqueCollision = 0
  tablesWithKeyCollision = 0
```

说明：

- 这是**冲突消除演练**，不是可上线合并；
- 脚本没有重写外键引用，正式合并必须做引用图重映射与完整性校验；
- 不能因为“0 冲突”就当作跨服验收。

## 9. 2026-11-14 外键引用图重映射演练

新增：

```bash
python3 scripts/merge_fk_remap_drill.py a.db b.db --out-c /tmp/shard_c.db
```

这次 B 不是简单副本改名，而是：

```text
A：dev.db
B：dev.db 副本 + 玩家名/角色名/宗族 code/赛季 code/index/账号字段/identity hash 分片改名
   主键仍与 A 重叠（模拟真实分片 ID 冲突）
```

脚本对 B → C 执行：

1. 除审计表外，83 张有 `id` 的表主键统一加 `b_` 前缀；
2. 按 `PRAGMA foreign_key_list` 同步所有声明外键；
3. 手动同步 SQLite 未声明 FK 的 `relations.from/to_character_id`；
4. 删除 `llm_calls / analytics_events`；
5. `volumes.seq` 重编号 +1000；
6. 跑 `PRAGMA foreign_key_check`，再与 A 只读比对。

结果：

```text
before:
  tablesWithPkCollision = 15
  tablesWithUniqueCollision = 5
  tablesWithKeyCollision = 0
after:
  tablesWithPkCollision = 0
  tablesWithUniqueCollision = 0
  tablesWithKeyCollision = 0
foreign_key_violations = 0
```

### 仍需注意

- 这是**本地两库**，不是两套生产 MySQL；
- B 是 A 的分片改名副本，不是独立运营的第二分片；
- 正式合服还要处理：玩家名显示、宗族 code/赛季 index 的业务语义、审计数据去留、停服窗口、回滚；
- 还不能把“0 冲突”当作跨服上线验收。

## 10. 2026-11-14 最坏情况：两个相同副本也能清零

`merge_fk_remap_drill.py` 现在支持自动业务键后缀：

```bash
python3 scripts/merge_fk_remap_drill.py a.db b.db --out-c /tmp/shard_c.db
```

默认会先对 B 的：

```text
players.name
characters.name
zong.code
seasons.code / index
identities.quad_hash
player_account.username/email/phone
```

加 `-B` 后缀（`--suffix ""` 可关闭），再做主键前缀、FK 同步、审计表清理、volumes.seq 重编号。

用两个**完全相同的 dev.db 副本**做最坏情况：

```text
before:
  tablesWithPkCollision = 15
  tablesWithUniqueCollision = 6
  tablesWithKeyCollision = 3
after:
  tablesWithPkCollision = 0
  tablesWithUniqueCollision = 0
  tablesWithKeyCollision = 0
foreign_key_violations = 0
business_changes = 9
```

说明：

- 这是最坏情况（两个相同库），能清零说明重映射链路覆盖了主要冲突类型；
- B 仍是 A 的副本，不是独立运营分片；
- 玩家名/宗族 code/赛季 index 加后缀只是技术演练，真实业务需要改名券/服前缀/重排方案；
- 仍不是生产双库，不能当跨服验收。
