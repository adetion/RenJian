-- 恢复人生加速/离线时间：为所有存活真人角色重设锚点，避免上线瞬间跳岁。
UPDATE characters
SET life_anchor_age_gy = age_gy,
    life_anchor_real_ts = UTC_TIMESTAMP()
WHERE is_npc = 0
  AND player_id IS NOT NULL
  AND life_state IN ('alive', 'dying');
