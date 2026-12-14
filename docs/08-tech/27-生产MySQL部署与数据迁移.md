# 27 · 生产 MySQL 部署与数据迁移

> 当前生产数据库已从 PostgreSQL 18 Docker 切换为**本机 MySQL 5.7.44**。
> PostgreSQL 数据未删除，保留为回滚备份；应用当前只连接 MySQL。

---

## 27.1 生产连接

```text
MySQL      5.7.44
Database   jiazu
Charset    utf8mb4 / utf8mb4_unicode_ci
App URL    mysql+aiomysql://jiazu:<password>@127.0.0.1:3306/jiazu?charset=utf8mb4
Driver     aiomysql 0.2.0（PyMySQL）
```

- `.env` 已切换 `DATABASE_URL`，`DB_AUTO_CREATE=0`；
- 原 `.env` 保存为 `.env.pg-backup`；
- PostgreSQL 容器 `jiazu-pg` 仍保留，端口 `55432`，用于回滚/核对。

---

## 27.2 为什么不能直接复用 PG 的 DDL

MySQL 5.7 与 PostgreSQL 的差异：

| 项 | 处理 |
|---|---|
| JSONB | 改为 MySQL `JSON`；SQLAlchemy `JSON` 类型自动序列化 |
| TIMESTAMPTZ | 改为 `DATETIME`；应用统一按 UTC 处理 naive 值 |
| partial unique index（`claims` 活认领） | MySQL 不支持；改为 generated column + unique |
| `pg_advisory_xact_lock` | 改为 `GET_LOCK('jiazu_seed',30)` 串行化多 worker seed |
| `FOR UPDATE SKIP LOCKED` | MySQL 5.7 不支持；身份认领改为普通 `FOR UPDATE` |
| `pool_pre_ping` | aiomysql 与该参数组合会报 ping 参数错误；MySQL 连接池关闭 pre-ping |

### claims 唯一性

```sql
live_identity_id VARCHAR(32)
  GENERATED ALWAYS AS (
    CASE WHEN state IN ('reserved','active') THEN identity_id ELSE NULL END
  ) STORED;
CREATE UNIQUE INDEX uq_claims_live_mysql ON claims(live_identity_id);
```

先补一个普通 `identity_id` 索引，再删除 `create_all` 生成的全唯一索引
`uq_claims_identity_live`（否则密封后的历史 claim 会冲突，且外键依赖该索引）。

脚本：`scripts/mysql_post_schema.sql`。

---

## 27.3 建库与初始化

```sql
CREATE DATABASE jiazu CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'jiazu'@'127.0.0.1' IDENTIFIED BY '<password>';
GRANT ALL PRIVILEGES ON jiazu.* TO 'jiazu'@'127.0.0.1';
```

首次启动：

```text
DB_AUTO_CREATE=1
```

`init_db()` 会 `create_all` 并补 generated column/唯一索引；
多 worker 由 `GET_LOCK` 串行化 seed。建表/种子完成后：

```text
DB_AUTO_CREATE=0
```

---

## 27.4 数据迁移

已执行一次 PostgreSQL → MySQL ETL：

```bash
PG_URL='postgresql+psycopg://...' \
MY_URL='mysql+pymysql://...?charset=utf8mb4' \
/opt/jiazu/venv/bin/python scripts/migrate_pg_to_mysql.py
```

- 清空 MySQL 目标表（应用停服时执行）；
- 按 metadata 依赖顺序复制 27 张表；
- 关闭/恢复外键检查；
- 时区统一转为 UTC naive；
- 事务批量 400 行。

本次迁移量：

```text
identities 37,163
characters 1,291
claims 428
scenes 145
events 596
personas 906
memories 600
total 45,815 rows
```

迁移后新增测试角色会使计数略增；生产数据已保留。

---

## 27.5 生产验证

```text
GET /healthz                         200
GET /v1/life (旧角色)               200；age 20.27 / 出生130 / 世界150
GET /v1/books/family                 200；父45.3 / 母42.3 / 我20.3
GET /v1/world                        200
POST /v1/incarnate                   201
GET /v1/persona /actions /family     200
POST /v1/command (actionId=look)     200，SSE done
日志                                  api started env=prod db=mysql
```

数据、场景、人设、动作盘、历史事件与聊天社交接口均可用。

---

## 27.6 回滚

1. 停 `jiazu-api`；
2. `cp /opt/jiazu/.env.pg-backup /opt/jiazu/.env`；
3. `DB_AUTO_CREATE=0`；
4. 启动 PostgreSQL 容器（若已停）并启动应用；
5. 数据以 PG 为准。

MySQL 数据保留在 `jiazu` 库，PG 数据保留在 `jiazu-pg` 容器，二者都不自动删除。

---

## 27.7 已知边界

- MySQL 5.7 无 partial index/JSONB/并行查询；当前数据量下可用，30k 在线目标仍需压测；
- 没有 MySQL 事务级 advisory lock，seed 用命名锁，身份认领用 `FOR UPDATE`；
- 备份尚未配置自动 cron，建议补每日 `mysqldump --single-transaction`；
- 生产仍保留 PG 作为短期回滚，不代表双写。
