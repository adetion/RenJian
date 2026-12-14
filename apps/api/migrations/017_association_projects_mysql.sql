-- 社中公事：社员共同出资的地方公共工程
CREATE TABLE IF NOT EXISTS `world_association_projects` (
  `id` VARCHAR(32) NOT NULL, `association_id` VARCHAR(32) NOT NULL,
  `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou', `region_id` VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  `kind` VARCHAR(24) NOT NULL DEFAULT 'road', `title` VARCHAR(120) NOT NULL DEFAULT '', `body` TEXT NOT NULL,
  `target_bei` DOUBLE NOT NULL DEFAULT 5, `contributed_bei` DOUBLE NOT NULL DEFAULT 0,
  `status` VARCHAR(16) NOT NULL DEFAULT 'open', `created_by_character_id` VARCHAR(32) NULL,
  `created_at` DATETIME NOT NULL, `completed_at` DATETIME NULL, `meta` JSON NOT NULL,
  PRIMARY KEY (`id`), KEY `ix_world_assoc_projects_assoc` (`association_id`,`status`,`created_at`),
  KEY `ix_world_assoc_projects_place` (`module_id`,`region_id`,`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
