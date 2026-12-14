-- MySQL 5.7 迁移：信件成为同世异地异步留言通道
-- 仅新增列/索引，不改动既有信件内容。
ALTER TABLE `letters`
  ADD COLUMN `from_location_id` VARCHAR(32) NULL,
  ADD COLUMN `from_transit` TINYINT(1) NOT NULL DEFAULT 0,
  ADD COLUMN `replied_to` VARCHAR(32) NULL,
  ADD COLUMN `read_at` DATETIME NULL;

ALTER TABLE `letters`
  ADD INDEX `ix_letters_from_to` (`from_character_id`, `to_character_id`, `game_seconds`);
