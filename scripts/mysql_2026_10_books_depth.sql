-- 四册深度：行囊物品的品相、来历、故事
ALTER TABLE items
  ADD COLUMN `condition` double NOT NULL DEFAULT 1,
  ADD COLUMN provenance varchar(128) NOT NULL DEFAULT 'starter',
  ADD COLUMN story text NULL,
  ADD COLUMN meta json NULL;

UPDATE items SET provenance = CASE kind
    WHEN 'cloth' THEN '降生时家中置办'
    WHEN 'tool' THEN '家常器物'
    WHEN 'money' THEN '家中最后一点现钱'
    WHEN 'keepsake' THEN '没有价钱的旧物'
    ELSE '降生时家中置办' END,
  story = CASE kind
    WHEN 'cloth' THEN '降生时家中给的旧衣，针脚里还带着母亲手上的温度。'
    WHEN 'tool' THEN '家常器物，边缘已有磕碰；在这个时代，工具就是活路。'
    WHEN 'money' THEN '几枚贝，是家里能拿出的全部现钱；花一枚就少一枚。'
    WHEN 'keepsake' THEN '没有价钱的旧物；它记着你从哪里来。'
    ELSE '一件随身旧物。' END
WHERE source='starter' AND (provenance='starter' OR story IS NULL OR story='');
