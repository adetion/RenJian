-- 同行邀请
CREATE TABLE IF NOT EXISTS `party_invites` (
  `id` VARCHAR(32) NOT NULL, `party_id` VARCHAR(32) NOT NULL,
  `inviter_character_id` VARCHAR(32) NOT NULL, `invitee_character_id` VARCHAR(32) NOT NULL,
  `status` VARCHAR(16) NOT NULL DEFAULT 'pending', `created_at` DATETIME NOT NULL,
  `responded_at` DATETIME NULL, `meta` JSON NOT NULL, PRIMARY KEY (`id`),
  KEY `ix_party_invites_invitee` (`invitee_character_id`,`status`,`created_at`),
  KEY `ix_party_invites_party` (`party_id`,`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
