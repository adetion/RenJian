-- 定向市帖：只向同地指定玩家求售
ALTER TABLE `world_trade_listings`
  ADD COLUMN `target_character_id` VARCHAR(32) NULL AFTER `buyer_character_id`,
  ADD KEY `ix_world_trade_target` (`target_character_id`, `state`);
