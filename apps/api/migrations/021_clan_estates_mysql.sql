CREATE TABLE IF NOT EXISTS clan_estates (
  id VARCHAR(32) NOT NULL,
  zong_id VARCHAR(32) NOT NULL,
  name_zh VARCHAR(64) NOT NULL DEFAULT '义庄',
  land_mu DOUBLE NOT NULL DEFAULT 0,
  fund_bei DOUBLE NOT NULL DEFAULT 0,
  rules JSON NULL,
  created_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_clan_estate_zong (zong_id),
  CONSTRAINT fk_clan_estate_zong FOREIGN KEY (zong_id) REFERENCES zong(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
