-- MySQL 5.7 迁移：礼制仪式参与者/工作流各方
CREATE TABLE IF NOT EXISTS `ritual_participants` (
  `id` VARCHAR(32) NOT NULL,
  `ritual_id` VARCHAR(32) NOT NULL,
  `character_id` VARCHAR(32) NULL,
  `role` VARCHAR(24) NOT NULL,
  `name` VARCHAR(64) NOT NULL DEFAULT '',
  `required` TINYINT(1) NOT NULL DEFAULT 1,
  `state` VARCHAR(16) NOT NULL DEFAULT 'auto',
  `invited_game_seconds` BIGINT NOT NULL DEFAULT 0,
  `responded_game_seconds` BIGINT NULL,
  `meta` JSON NOT NULL,
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_ritual_participants_char` (`character_id`, `state`),
  KEY `ix_ritual_participants_ritual` (`ritual_id`),
  CONSTRAINT `fk_rp_ritual` FOREIGN KEY (`ritual_id`) REFERENCES `ritual_instances` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_rp_character` FOREIGN KEY (`character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
