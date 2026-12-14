-- 90 天赛季 20 窗口世界事件
CREATE TABLE IF NOT EXISTS `season_world_events` (
  `id` VARCHAR(32) NOT NULL, `season_id` VARCHAR(32) NOT NULL, `window_index` INT NOT NULL DEFAULT 1,
  `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou', `region_id` VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  `kind` VARCHAR(24) NOT NULL DEFAULT 'spring_plough', `title` VARCHAR(120) NOT NULL DEFAULT '',
  `body` TEXT NOT NULL, `choices` JSON NOT NULL, `status` VARCHAR(16) NOT NULL DEFAULT 'open',
  `contributions` JSON NOT NULL, `result` TEXT NOT NULL, `starts_at` DATETIME NOT NULL, `ends_at` DATETIME NOT NULL,
  `resolved_at` DATETIME NULL, `created_at` DATETIME NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `uq_season_world_event_window` (`season_id`,`window_index`),
  KEY `ix_season_world_event_status` (`season_id`,`status`,`ends_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
