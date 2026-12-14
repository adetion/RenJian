-- 修复历史 NPC 父母出生年：以「第一个孩子出生年」倒推，
-- 而不是让它们停在纪元 0 年（世界钟到 150 年时就会变成 150 岁）。
WITH parent_child AS (
  SELECT
    le.parent_identity_id,
    MIN(c.birth_gy) AS child_birth,
    MAX(CASE WHEN le.role = 'father' THEN 1 ELSE 0 END) AS is_father
  FROM lineage_edges le
  JOIN characters c ON c.identity_id = le.child_identity_id
  WHERE c.birth_gy > 0
  GROUP BY le.parent_identity_id
), calc AS (
  SELECT
    parent_identity_id,
    GREATEST(0, child_birth - CASE WHEN is_father = 1 THEN 25 ELSE 22 END) AS new_birth_gy
  FROM parent_child
)
UPDATE characters ch
SET birth_gy = calc.new_birth_gy,
    birth_game_seconds = calc.new_birth_gy::bigint * 31556952,
    age_gy = ROUND((
      GREATEST(0, ((SELECT base_game_seconds FROM world_state WHERE id = 'world') - calc.new_birth_gy::bigint * 31556952)::double precision / 31556952.0)
    )::numeric, 2)::double precision
FROM calc
WHERE ch.identity_id = calc.parent_identity_id
  AND ch.is_npc = true
  AND (ch.birth_game_seconds = 0 OR ch.age_gy > 80);
