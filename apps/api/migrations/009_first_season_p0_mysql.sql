-- P0：第一赛季 20 窗口 / 角色与个人卷绑定 season_id
ALTER TABLE `characters`
  ADD COLUMN `season_id` VARCHAR(32) NULL,
  ADD INDEX `ix_characters_season` (`season_id`);

ALTER TABLE `life_volumes`
  ADD COLUMN `season_id` VARCHAR(32) NULL,
  ADD INDEX `ix_life_volumes_season` (`season_id`);

CREATE TABLE IF NOT EXISTS `season_windows` (
  `id` VARCHAR(32) NOT NULL,
  `season_id` VARCHAR(32) NOT NULL,
  `window_index` INT NOT NULL,
  `start_real_ts` DATETIME NOT NULL,
  `end_real_ts` DATETIME NOT NULL,
  `start_game_year` INT NOT NULL DEFAULT 0,
  `end_game_year` INT NOT NULL DEFAULT 0,
  `state` VARCHAR(16) NOT NULL DEFAULT 'pending',
  `meta` JSON NOT NULL,
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_season_window` (`season_id`, `window_index`),
  KEY `ix_season_windows_state` (`season_id`, `state`),
  CONSTRAINT `fk_sw_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
