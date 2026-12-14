-- MySQL 5.7 生产迁移：一命一史 / 因果账本
-- 仅新增表，不修改、不清理任何现有数据。

CREATE TABLE IF NOT EXISTS `seasons` (
  `id` VARCHAR(32) NOT NULL,
  `index` INT NOT NULL,
  `code` VARCHAR(48) NOT NULL,
  `title_zh` VARCHAR(96) NOT NULL DEFAULT '',
  `title_en` VARCHAR(128) NOT NULL DEFAULT '',
  `era_tag` VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
  `start_game_year` INT NOT NULL DEFAULT 0,
  `end_game_year` INT NOT NULL DEFAULT 0,
  `start_real_ts` DATETIME NOT NULL,
  `end_real_ts` DATETIME NOT NULL,
  `state` VARCHAR(16) NOT NULL DEFAULT 'active',
  `config` JSON NOT NULL,
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_seasons_index` (`index`),
  UNIQUE KEY `uq_seasons_code` (`code`),
  KEY `ix_seasons_state` (`state`, `index`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `season_characters` (
  `id` VARCHAR(32) NOT NULL,
  `season_id` VARCHAR(32) NOT NULL,
  `character_id` VARCHAR(32) NOT NULL,
  `player_id` VARCHAR(32) NOT NULL,
  `soul_id` VARCHAR(32) NULL,
  `mode` VARCHAR(16) NOT NULL DEFAULT 'season',
  `one_life` TINYINT(1) NOT NULL DEFAULT 1,
  `ended_at` DATETIME NULL,
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_season_character` (`character_id`),
  KEY `ix_season_player` (`season_id`, `player_id`),
  CONSTRAINT `fk_sc_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_sc_character` FOREIGN KEY (`character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_sc_player` FOREIGN KEY (`player_id`) REFERENCES `players` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `life_consequences` (
  `id` VARCHAR(32) NOT NULL,
  `character_id` VARCHAR(32) NOT NULL,
  `season_id` VARCHAR(32) NULL,
  `source_kind` VARCHAR(32) NOT NULL DEFAULT 'action',
  `source_id` VARCHAR(64) NULL,
  `code` VARCHAR(48) NOT NULL DEFAULT 'life.mark',
  `domain` VARCHAR(24) NOT NULL DEFAULT 'inner',
  `summary_zh` VARCHAR(320) NOT NULL DEFAULT '',
  `summary_en` VARCHAR(360) NOT NULL DEFAULT '',
  `severity` DOUBLE NOT NULL DEFAULT 0.1,
  `status` VARCHAR(16) NOT NULL DEFAULT 'pending',
  `due_game_seconds` BIGINT NULL,
  `resolved_game_seconds` BIGINT NULL,
  `effects` JSON NOT NULL,
  `parent_id` VARCHAR(32) NULL,
  `meta` JSON NOT NULL,
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_consequence_character_status` (`character_id`, `status`, `due_game_seconds`),
  KEY `ix_consequence_due` (`status`, `due_game_seconds`),
  CONSTRAINT `fk_lc_character` FOREIGN KEY (`character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_lc_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `life_archives` (
  `id` VARCHAR(32) NOT NULL,
  `character_id` VARCHAR(32) NOT NULL,
  `player_id` VARCHAR(32) NULL,
  `season_id` VARCHAR(32) NULL,
  `soul_id` VARCHAR(32) NULL,
  `name_zh` VARCHAR(64) NOT NULL DEFAULT '',
  `name_en` VARCHAR(64) NOT NULL DEFAULT '',
  `birth_gy` INT NOT NULL DEFAULT 0,
  `death_gy` INT NOT NULL DEFAULT 0,
  `death_cause` VARCHAR(32) NOT NULL DEFAULT '',
  `title_zh` VARCHAR(120) NOT NULL DEFAULT '',
  `title_en` VARCHAR(140) NOT NULL DEFAULT '',
  `epitaph_zh` TEXT NOT NULL,
  `epitaph_en` TEXT NOT NULL,
  `biography_zh` TEXT NOT NULL,
  `biography_en` TEXT NOT NULL,
  `key_events` JSON NOT NULL,
  `family` JSON NOT NULL,
  `legacy` JSON NOT NULL,
  `visibility` VARCHAR(16) NOT NULL DEFAULT 'public',
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_life_archive_character` (`character_id`),
  KEY `ix_life_archive_season` (`season_id`, `created_at`),
  KEY `ix_life_archive_name` (`name_zh`),
  CONSTRAINT `fk_la_character` FOREIGN KEY (`character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_la_player` FOREIGN KEY (`player_id`) REFERENCES `players` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_la_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `life_marks` (
  `id` VARCHAR(32) NOT NULL,
  `character_id` VARCHAR(32) NOT NULL,
  `consequence_id` VARCHAR(32) NULL,
  `kind` VARCHAR(32) NOT NULL DEFAULT 'mark',
  `title` VARCHAR(120) NOT NULL DEFAULT '',
  `text` TEXT NOT NULL,
  `game_seconds` BIGINT NOT NULL DEFAULT 0,
  `meta` JSON NOT NULL,
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_life_marks_character` (`character_id`, `game_seconds`),
  CONSTRAINT `fk_lm_character` FOREIGN KEY (`character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
