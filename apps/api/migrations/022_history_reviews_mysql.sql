-- 外部史学审校签字记录（生产 MySQL 手动执行）
CREATE TABLE IF NOT EXISTS history_reviews (
  id VARCHAR(32) PRIMARY KEY,
  reviewer_name VARCHAR(80) NOT NULL DEFAULT '',
  reviewer_org VARCHAR(120) NOT NULL DEFAULT '',
  scope VARCHAR(32) NOT NULL DEFAULT 'openworld_151',
  status VARCHAR(16) NOT NULL DEFAULT 'signed',
  notes TEXT NOT NULL,
  caveats_ack TINYINT(1) NOT NULL DEFAULT 0,
  signed_at DATETIME(6) NOT NULL,
  created_at DATETIME(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_history_reviews_signed ON history_reviews (status, signed_at);
