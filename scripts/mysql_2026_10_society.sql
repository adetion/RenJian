-- 一次性执行：农桑/金融家户字段
ALTER TABLE households
  ADD COLUMN land_mu double NOT NULL DEFAULT 5,
  ADD COLUMN grain_dou double NOT NULL DEFAULT 10,
  ADD COLUMN debt_bei double NOT NULL DEFAULT 0,
  ADD COLUMN credit_score double NOT NULL DEFAULT 0.5,
  ADD COLUMN finance json NULL;
