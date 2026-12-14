-- MySQL 5.7: 不支持 partial unique index。
-- create_all 会先建出 uq_claims_identity_live(identity_id) 全唯一索引；
-- 它会阻止同一身份在 sealed 后再新建 claim。删掉它，改用 generated column。
ALTER TABLE claims ADD INDEX ix_claims_identity (identity_id);
ALTER TABLE claims DROP INDEX uq_claims_identity_live;
-- 由应用启动时自动添加：
-- live_identity_id generated column + uq_claims_live_mysql。
