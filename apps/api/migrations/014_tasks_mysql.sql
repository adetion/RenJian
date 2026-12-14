-- 地方委托：力役、邮驿、义仓、商旅、水利、社祭
CREATE TABLE IF NOT EXISTS `world_tasks` (
  `id` VARCHAR(32) NOT NULL, `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  `region_id` VARCHAR(32) NOT NULL DEFAULT 'li_feng', `kind` VARCHAR(24) NOT NULL DEFAULT 'corvee',
  `title` VARCHAR(120) NOT NULL DEFAULT '', `body` TEXT NOT NULL, `target_region_id` VARCHAR(32) NULL,
  `objectives` JSON NOT NULL, `reward_bei` DOUBLE NOT NULL DEFAULT 0, `reward_grain` DOUBLE NOT NULL DEFAULT 0,
  `status` VARCHAR(16) NOT NULL DEFAULT 'open', `claimed_by_character_id` VARCHAR(32) NULL,
  `created_at` DATETIME NOT NULL, `expires_at` DATETIME NULL, `completed_at` DATETIME NULL, `meta` JSON NOT NULL,
  PRIMARY KEY (`id`), KEY `ix_world_tasks_place` (`module_id`,`region_id`,`status`,`created_at`),
  KEY `ix_world_tasks_claimer` (`claimed_by_character_id`,`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
