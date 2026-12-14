-- 玩家市帖：同地挂物、成交移物、贝入卖家户
CREATE TABLE IF NOT EXISTS `world_trade_listings` (
  `id` VARCHAR(32) NOT NULL, `module_id` VARCHAR(32) NOT NULL DEFAULT 'western_zhou',
  `region_id` VARCHAR(32) NOT NULL DEFAULT 'li_feng', `seller_character_id` VARCHAR(32) NOT NULL,
  `buyer_character_id` VARCHAR(32) NULL, `item_id` VARCHAR(32) NOT NULL, `item_name` VARCHAR(80) NOT NULL DEFAULT '',
  `price_bei` DOUBLE NOT NULL DEFAULT 1, `state` VARCHAR(16) NOT NULL DEFAULT 'open',
  `created_at` DATETIME NOT NULL, `sold_at` DATETIME NULL, `meta` JSON NOT NULL,
  PRIMARY KEY (`id`), KEY `ix_world_trade_place` (`module_id`,`region_id`,`state`,`created_at`),
  KEY `ix_world_trade_seller` (`seller_character_id`,`state`),
  KEY `ix_world_trade_item` (`item_id`,`state`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
