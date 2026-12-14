-- 1) 天下大事表（生产已建库需补）
CREATE TABLE IF NOT EXISTS world_events (
    id             VARCHAR(32) PRIMARY KEY,
    game_year      INTEGER NOT NULL,
    end_game_year  INTEGER NOT NULL DEFAULT 0,
    kind           VARCHAR(24) NOT NULL DEFAULT 'event',
    scope          VARCHAR(24) NOT NULL DEFAULT 'all',
    title_zh       VARCHAR(96) NOT NULL DEFAULT '',
    title_en       VARCHAR(96) NOT NULL DEFAULT '',
    summary_zh     TEXT NOT NULL DEFAULT '',
    summary_en     TEXT NOT NULL DEFAULT '',
    severity       DOUBLE PRECISION NOT NULL DEFAULT 0.3,
    effects        JSONB NOT NULL DEFAULT '{}'::jsonb,
    source_ref     VARCHAR(160),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_world_events_year ON world_events (game_year);

-- 2) 玩家出生年重定：保留当前年龄，让「年龄 = 世界年 − 出生年」
WITH base AS (
  SELECT base_game_seconds AS gs FROM world_state WHERE id='world'
)
UPDATE characters c
SET birth_game_seconds = GREATEST(0, b.gs - (c.age_gy * 31556952)::bigint),
    birth_gy = GREATEST(0, ((b.gs - (c.age_gy * 31556952)::bigint) / 31556952))::integer
FROM base b
WHERE c.is_npc = false AND c.player_id IS NOT NULL AND c.life_state IN ('alive','dying');

-- 3) 玩家父母随子女生年重定（避免家谱出现不相称的老人）
WITH parent_child AS (
  SELECT le.parent_identity_id,
         MIN(c.birth_game_seconds) AS child_birth,
         MAX(CASE WHEN le.role='father' THEN 1 ELSE 0 END) AS father
  FROM lineage_edges le
  JOIN characters c ON c.identity_id = le.child_identity_id
  WHERE c.is_npc = false AND c.player_id IS NOT NULL
  GROUP BY le.parent_identity_id
), calc AS (
  SELECT parent_identity_id,
         GREATEST(0, child_birth - CASE WHEN father=1 THEN 25 ELSE 22 END * 31556952) AS new_birth
  FROM parent_child
)
UPDATE characters p
SET birth_game_seconds = calc.new_birth,
    birth_gy = (calc.new_birth / 31556952)::integer,
    age_gy = ROUND(GREATEST(0, (((SELECT base_game_seconds FROM world_state WHERE id='world') - calc.new_birth)::double precision / 31556952.0))::numeric, 2)::double precision
FROM calc
WHERE p.identity_id = calc.parent_identity_id AND p.is_npc = true;
