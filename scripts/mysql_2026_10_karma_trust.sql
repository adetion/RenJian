CREATE TABLE IF NOT EXISTS karma_threads (
  id varchar(32) PRIMARY KEY,
  soul_id varchar(32) NOT NULL,
  from_character_id varchar(32) NOT NULL,
  to_character_id varchar(32),
  to_identity_id varchar(32),
  kind varchar(16) NOT NULL DEFAULT 'tie',
  summary text NOT NULL,
  state varchar(16) NOT NULL DEFAULT 'open',
  weight double NOT NULL DEFAULT 0.5,
  created_game_seconds bigint NOT NULL DEFAULT 0,
  settled_game_seconds bigint,
  meta json,
  created_at datetime(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  KEY ix_karma_soul (soul_id, state)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 仅首次执行；生产已执行
ALTER TABLE households
  ADD COLUMN steward_character_id varchar(32) NULL,
  ADD COLUMN trust_policy json NULL,
  ADD COLUMN steward_last_gs bigint NOT NULL DEFAULT 0;
