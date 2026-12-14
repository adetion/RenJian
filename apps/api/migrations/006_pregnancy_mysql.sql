-- MySQL 5.7 迁移：怀孕状态（不引入长孕期计时；生产时世界时间自动推进）
CREATE TABLE IF NOT EXISTS `pregnancies` (
  `id` VARCHAR(32) NOT NULL,
  `household_id` VARCHAR(32) NOT NULL,
  `mother_character_id` VARCHAR(32) NOT NULL,
  `father_character_id` VARCHAR(32) NOT NULL,
  `initiated_by_character_id` VARCHAR(32) NOT NULL,
  `state` VARCHAR(16) NOT NULL DEFAULT 'pregnant',
  `conceived_game_seconds` BIGINT NOT NULL DEFAULT 0,
  `birth_game_seconds` BIGINT NULL,
  `child_character_id` VARCHAR(32) NULL,
  `meta` JSON NOT NULL,
  `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_pregnancies_household` (`household_id`, `state`),
  KEY `ix_pregnancies_mother` (`mother_character_id`, `state`),
  CONSTRAINT `fk_preg_household` FOREIGN KEY (`household_id`) REFERENCES `households` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_preg_mother` FOREIGN KEY (`mother_character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_preg_father` FOREIGN KEY (`father_character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_preg_init` FOREIGN KEY (`initiated_by_character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
