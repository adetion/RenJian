-- 地方委托后续链
ALTER TABLE `world_tasks`
  ADD COLUMN `chain_key` VARCHAR(64) NULL,
  ADD COLUMN `chain_step` INT NOT NULL DEFAULT 0,
  ADD COLUMN `parent_task_id` VARCHAR(32) NULL,
  ADD KEY `ix_world_tasks_chain` (`chain_key`, `chain_step`);
