-- 宗族/社团：社、邑社、乡约、行会、同乡会
CREATE TABLE IF NOT EXISTS `world_associations` (
  `id` VARCHAR(32) NOT NULL, `season_id` VARCHAR(32) NULL, `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  `region_id` VARCHAR(32) NOT NULL DEFAULT 'li_feng', `name` VARCHAR(64) NOT NULL DEFAULT '里社',
  `kind` VARCHAR(24) NOT NULL DEFAULT 'she', `purpose` VARCHAR(160) NOT NULL DEFAULT '互助与公事',
  `leader_character_id` VARCHAR(32) NOT NULL, `max_members` INT NOT NULL DEFAULT 30,
  `treasury_bei` DOUBLE NOT NULL DEFAULT 0, `treasury_grain` DOUBLE NOT NULL DEFAULT 0,
  `state` VARCHAR(16) NOT NULL DEFAULT 'open', `created_at` DATETIME NOT NULL, `updated_at` DATETIME NOT NULL,
  `meta` JSON NOT NULL, PRIMARY KEY (`id`), KEY `ix_world_associations_place` (`module_id`,`region_id`,`state`),
  KEY `ix_world_associations_leader` (`leader_character_id`,`state`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `world_association_members` (
  `id` VARCHAR(32) NOT NULL, `association_id` VARCHAR(32) NOT NULL, `character_id` VARCHAR(32) NOT NULL,
  `role` VARCHAR(16) NOT NULL DEFAULT 'member', `contribution_bei` DOUBLE NOT NULL DEFAULT 0,
  `state` VARCHAR(16) NOT NULL DEFAULT 'active', `joined_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `uq_world_assoc_member_character` (`character_id`),
  KEY `ix_world_assoc_members_assoc` (`association_id`,`state`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `world_association_posts` (
  `id` VARCHAR(32) NOT NULL, `association_id` VARCHAR(32) NOT NULL, `character_id` VARCHAR(32) NULL,
  `author_name` VARCHAR(64) NOT NULL DEFAULT '', `text` VARCHAR(500) NOT NULL DEFAULT '',
  `created_at` DATETIME NOT NULL, PRIMARY KEY (`id`),
  KEY `ix_world_assoc_posts_assoc` (`association_id`,`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
