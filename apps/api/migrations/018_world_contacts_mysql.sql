-- 故交簿
CREATE TABLE IF NOT EXISTS `world_contacts` (
  `id` VARCHAR(32) NOT NULL, `character_id` VARCHAR(32) NOT NULL, `target_character_id` VARCHAR(32) NOT NULL,
  `note` VARCHAR(120) NOT NULL DEFAULT '', `created_at` DATETIME NOT NULL,
  PRIMARY KEY (`id`), UNIQUE KEY `uq_world_contact_pair` (`character_id`,`target_character_id`),
  KEY `ix_world_contacts_owner` (`character_id`,`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
