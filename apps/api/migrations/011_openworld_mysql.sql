-- 开放世界层：在线存在/本地聊天/同行/区域状态
CREATE TABLE IF NOT EXISTS `world_presence` (
  `id` VARCHAR(32) NOT NULL, `character_id` VARCHAR(32) NOT NULL, `player_id` VARCHAR(32) NOT NULL,
  `location_id` VARCHAR(32) NOT NULL DEFAULT 'li_feng', `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  `activity` VARCHAR(32) NOT NULL DEFAULT '行路', `online` TINYINT(1) NOT NULL DEFAULT 1,
  `party_id` VARCHAR(32) NULL, `last_seen_at` DATETIME NOT NULL, `entered_at` DATETIME NOT NULL,
  `meta` JSON NOT NULL, PRIMARY KEY (`id`), UNIQUE KEY `uq_world_presence_character` (`character_id`),
  KEY `ix_world_presence_region` (`location_id`,`online`,`last_seen_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `world_chat_messages` (
  `id` VARCHAR(32) NOT NULL, `channel` VARCHAR(16) NOT NULL DEFAULT 'local',
  `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou', `location_id` VARCHAR(32) NOT NULL DEFAULT 'li_feng',
  `party_id` VARCHAR(32) NULL, `character_id` VARCHAR(32) NULL, `speaker_name` VARCHAR(64) NOT NULL DEFAULT '',
  `text` VARCHAR(500) NOT NULL DEFAULT '', `game_seconds` BIGINT NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL, `meta` JSON NOT NULL,
  PRIMARY KEY (`id`), KEY `ix_world_chat_room` (`channel`,`module_id`,`location_id`,`created_at`),
  KEY `ix_world_chat_party` (`party_id`,`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `parties` (
  `id` VARCHAR(32) NOT NULL, `season_id` VARCHAR(32) NULL, `leader_character_id` VARCHAR(32) NOT NULL,
  `name` VARCHAR(64) NOT NULL DEFAULT '同行', `purpose` VARCHAR(160) NOT NULL DEFAULT '结伴行路',
  `location_id` VARCHAR(32) NOT NULL DEFAULT 'li_feng', `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  `max_members` INT NOT NULL DEFAULT 8, `state` VARCHAR(16) NOT NULL DEFAULT 'open',
  `created_at` DATETIME NOT NULL, `updated_at` DATETIME NOT NULL, `meta` JSON NOT NULL,
  PRIMARY KEY (`id`), KEY `ix_parties_location` (`module_id`,`location_id`,`state`),
  KEY `ix_parties_leader` (`leader_character_id`,`state`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `party_members` (
  `id` VARCHAR(32) NOT NULL, `party_id` VARCHAR(32) NOT NULL, `character_id` VARCHAR(32) NOT NULL,
  `role` VARCHAR(16) NOT NULL DEFAULT 'member', `state` VARCHAR(16) NOT NULL DEFAULT 'active',
  `joined_at` DATETIME NOT NULL, PRIMARY KEY (`id`), UNIQUE KEY `uq_party_member_character` (`character_id`),
  KEY `ix_party_members_party` (`party_id`,`state`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `world_region_states` (
  `id` VARCHAR(32) NOT NULL, `season_id` VARCHAR(32) NULL, `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  `region_id` VARCHAR(32) NOT NULL DEFAULT 'li_feng', `era_tag` VARCHAR(16) NOT NULL DEFAULT 'pre_qin',
  `prosperity` DOUBLE NOT NULL DEFAULT 0.5, `security` DOUBLE NOT NULL DEFAULT 0.5, `mood` DOUBLE NOT NULL DEFAULT 0.5,
  `population` INT NOT NULL DEFAULT 0, `resources` JSON NOT NULL, `updated_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `uq_region_state_season` (`season_id`,`region_id`),
  KEY `ix_region_states_module` (`module_id`,`region_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `world_discoveries` (
  `id` VARCHAR(32) NOT NULL, `character_id` VARCHAR(32) NOT NULL,
  `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou', `region_id` VARCHAR(32) NOT NULL,
  `discovered_at` DATETIME NOT NULL, PRIMARY KEY (`id`),
  UNIQUE KEY `uq_world_discovery` (`character_id`,`region_id`),
  KEY `ix_world_discoveries_character` (`character_id`,`module_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
