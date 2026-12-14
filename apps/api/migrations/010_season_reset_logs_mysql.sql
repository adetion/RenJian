-- P0：赛季重置审计/回滚日志
CREATE TABLE IF NOT EXISTS `season_reset_logs` (
  `id` VARCHAR(32) NOT NULL,
  `status` VARCHAR(16) NOT NULL DEFAULT 'applied',
  `archive_season_id` VARCHAR(32) NULL,
  `new_season_id` VARCHAR(32) NULL,
  `previous` JSON NOT NULL,
  `created_at` DATETIME NOT NULL,
  `rolled_back_at` DATETIME NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
