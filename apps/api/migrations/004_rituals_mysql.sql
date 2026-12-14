-- MySQL 5.7 迁移：礼制仪式实例
CREATE TABLE IF NOT EXISTS `ritual_instances` (
  `id` VARCHAR(32) NOT NULL,
  `host_character_id` VARCHAR(32) NOT NULL,
  `subject_character_id` VARCHAR(32) NOT NULL,
  `ritual_key` VARCHAR(48) NOT NULL,
  `kind` VARCHAR(16) NOT NULL DEFAULT 'growth',
  `title_zh` VARCHAR(96) NOT NULL DEFAULT '',
  `title_en` VARCHAR(120) NOT NULL DEFAULT '',
  `state` VARCHAR(16) NOT NULL DEFAULT 'in_progress',
  `step_index` INT NOT NULL DEFAULT 0,
  `steps_completed` JSON NOT NULL,
  `due_game_seconds` BIGINT NULL,
  `started_game_seconds` BIGINT NOT NULL DEFAULT 0,
  `completed_game_seconds` BIGINT NULL,
  `meta` JSON NOT NULL,
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_rituals_subject` (`subject_character_id`, `ritual_key`),
  KEY `ix_rituals_host` (`host_character_id`, `state`),
  CONSTRAINT `fk_ri_host` FOREIGN KEY (`host_character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ri_subject` FOREIGN KEY (`subject_character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
