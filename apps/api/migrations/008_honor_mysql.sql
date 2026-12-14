-- MySQL 5.7 迁移：功业刻辞 / 乡贤记述（只增不改、定性、无排名、无分数）
CREATE TABLE IF NOT EXISTS `honor_records` (
  `id` VARCHAR(32) NOT NULL,
  `character_id` VARCHAR(32) NOT NULL,
  `identity_id` VARCHAR(32) NULL,
  `scope` VARCHAR(16) NOT NULL DEFAULT 'personal',
  `code` VARCHAR(48) NOT NULL DEFAULT '',
  `title` VARCHAR(48) NOT NULL DEFAULT '',
  `text` TEXT NOT NULL,
  `place_id` VARCHAR(32) NULL,
  `source_kind` VARCHAR(24) NOT NULL DEFAULT '',
  `source_id` VARCHAR(64) NOT NULL DEFAULT '',
  `cost` TEXT NOT NULL,
  `witness` VARCHAR(80) NOT NULL DEFAULT '',
  `consequence_ref` VARCHAR(64) NULL,
  `game_seconds` BIGINT NOT NULL DEFAULT 0,
  `era_tag` VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_honor_source` (`character_id`, `source_kind`, `source_id`, `code`),
  KEY `ix_honor_char` (`character_id`, `game_seconds`),
  KEY `ix_honor_place` (`place_id`, `scope`),
  CONSTRAINT `fk_honor_character` FOREIGN KEY (`character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
