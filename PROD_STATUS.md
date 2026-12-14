# 《人间》当前生产状态与交接（v0.3.374）

> 2026-11-17 · 生产 https://renjian.wop.cc  
> 详细历史见 `MEMORY.md`；剩余计划见 `PLAN_NARRATIVE_AND_REMAINING.md`。

## 1. 当前基线

```text
生产版本：v0.3.374
后端：FastAPI + SQLAlchemy 2 + MySQL 5.7（生产）
部署：Gunicorn 3 × UvicornWorker，/opt/jiazu/app
测试：752 测试函数（564 API + 188 kernel），0 failed
生产冒烟：scripts/smoke_prod.py → smoke ok
```

## 2. 已完成的核心层

### 剧情

- `story_engine.py`：系统事件 → 主线四阶段（起念/受阻/反转/收束）；
- 阶段 × 六域不同后果；
- 场景选择驱动主线并写 `story.choice`；
- 场景 prompt 注入 `story.recent / story.pending / story.stage / story.conflict / story.directive`；
- `/v1/life/story` 四章、五转点、未了、主线余波；
- 死亡列传使用四章 + 主线。

### 家庭/宗族

- 议婚候选池、成婚、生育；
- 教子（3/6/9 里程碑）、成年礼、立嗣、过继、子女议婚、子女分家；
- 家庭页按当前时间刷新 NPC 年龄；
- 族规修订、义庄申请+附议、账本、祖上遗泽、NPC 族老。

### 大型公共事件

- 两件并发天下大事；
- 地方公共事件；
- 阶段 + 进度条 + 详情；
- 出资/出粮/出工；
- 乡绅/里正垫资到 60%；
- 贡献者署名、排名奖励、结算书信、往期、史册、出力榜。

### 开放世界/分线

- 单大区 1–3 分线；
- 在线人数、容量 40、自动选线；
- 世界大事公告 WebSocket + toast；
- 地图地方事件缓存失效。

### 列传/音画

- `/share/archive/{id}` 卷轴页、四章、朗读；
- 生平面板朗读；
- 设置环境声（程序化，无版权音乐）。

### 外部史学

- CSV / packet；
- `/history-review` 签字页；
- `POST /v1/world/history-review/signoff` + `history_reviews` 表；
- 生产 `signoffEnabled=true`，`externalSigned=false`。

### 美术管线

- `ART_PIPELINE.md`；
- `web/assets/artist/manifest.json`；
- `scripts/validate_artist_assets.py`；
- 有画师文件则优先，否则回退程序化资产。

## 3. 合服/跨服

```text
crossServer = false
mergeEnabled = false
shardCount = 1
lineMax = 3
```

工具：

```text
scripts/merge_readiness.py
scripts/merge_schema_drill.py
scripts/export_shard_snapshot.py
scripts/merge_shards_dryrun.py
```

已用生产 MySQL 只读快照（92 表 / 687,854 行）跑过演练；**不是**两套真实 staging 合并。

## 4. 明确未完成

```text
1. 外部独立史学编辑实际签字（token 已配置，无人签）
2. 真正画师级原画/音效资产（manifest 为空）
3. 跨服务器/合服上线（无第二套实例、无双库 staging 演练、无停服/回滚演练）
```

以上三项必须外部输入，代码不能单独宣称完成。

## 5. 生产操作

```bash
DEPLOY_KEY=/tmp/jiazu_deploy_key ./scripts/deploy_prod.sh
SMOKE_IDENTIFIER=... SMOKE_PASSWORD=... .venv/bin/python scripts/smoke_prod.py
```

外部签字令牌：

```text
/opt/jiazu/.env → HISTORY_REVIEW_TOKEN
```

不要把令牌贴到公开渠道。

## 6. 本地验证

```bash
.venv/bin/python -m pytest -q
.venv/bin/python scripts/check_pg_ddl.py
```

## 7. 最后三项外部依赖（代码侧已就绪）

### 7.1 外部史学签字

```text
页面：https://renjian.wop.cc/history-review
令牌：/opt/jiazu/.env → HISTORY_REVIEW_TOKEN
API：POST /v1/world/history-review/signoff
```

需要：一位真实外部史学编辑完成逐条审阅、确认 caveat、提交签字。  
签字前 `externalSigned=false`。

### 7.2 画师级美术

```text
规范：ART_PIPELINE.md
清单：web/assets/artist/manifest.json
校验：scripts/validate_artist_assets.py
```

需要：画师/授权文件放入 `web/assets/artist/`，更新 manifest；前端自动优先使用。  
当前为程序化 fallback，不宣称画师级。

### 7.3 跨服/合服

```text
状态：crossServer=false，mergeEnabled=false，shardCount=1
工具：merge_readiness / merge_schema_drill / export_shard_snapshot / merge_shards_dryrun
```

需要：第二套实例、两套真实 staging 库导出、双库合并演练、停服/备份/回滚方案。  
当前只做过生产快照的只读演练，不是两套真实 staging 合并。

## 8. v0.3.249 新增（2026-11-14）

- 修复线上 app.js SyntaxError（重复函数前缀导致少 3 个 `}`）；部署前强制 `scripts/check_web_syntax.sh`。
- 151 节点全部生成 4–10 个城中/乡里区划；`/v1/world/districts` 可切换；地图/场景 prompt 已接入。
- 影视感视觉重构：暗场 HUD、金线抽屉、深墨天下页、暗色舆图、城中区划小舆图。

## 9. 最终回归（v0.3.320）

```text
725 tests passed
acceptance_prod.py failures=[]
smoke ok
区划 151/151
```

仍待外部输入：史学签字、画师资产、第二套 staging/跨服。

## 10. 代码侧验收包（2026-11-14）

### 生产验收

```bash
SMOKE_IDENTIFIER=... SMOKE_PASSWORD=... \
  .venv/bin/python scripts/acceptance_prod.py
```

当前结果：

```text
version = 0.3.374
failures = []
```

覆盖：

```text
healthz
登录 / 角色死亡自动转世
区划数量 / 当前区划 / 区划小事 / 足迹
唐长安风物志区划
151 行外部审校台账
审校 CSV 区划列
cluster 诚实开关
外部签字状态
画师资产 manifest 状态
```

### 合服演练

```text
merge_shards_dryrun.py     只读冲突预检
merge_conflict_plan.py     冲突处置计划
merge_remap_drill.py       唯一键/审计/seq 重映射
merge_fk_remap_drill.py    主键+外键+业务键+FK 校验
merge_schema_drill.py      schema 级演练
```

最坏情况（两个相同 dev.db 副本）：

```text
15 主键 + 6 唯一 + 3 标识冲突 → 0/0/0
foreign_key_violations = 0
```

仍不是两套生产 MySQL，不能当跨服上线验收。

### 全量测试

```text
725 passed，0 failed
```

## 11. 实测 Bug 修复（v0.3.320）

- 移除冒烟/验收脚本的自动转世；后端只接受玩家显式 `/v1/life/rebirth`。
- 转世默认新建户、换原籍、父母年龄一致；旧「缘法轮回」需显式 `continueLineage=true`。
- 家庭年龄统一按玩家这一世时钟；新增旧数据修复脚本 `scripts/repair_rebirth_lineage.py`。
- 生产 test_a 旧错位户已修复；dry-run 复查 0 例。


## 12. Three.js 世界舞台（v0.3.320）

- 已上线：天下 3D 水墨舆图、本城 3D 剖景、手游模式 3D 世界舞台。
- 前端：`web/world3d.js`、`web/world-stage.js`、`web/vendor/three/`；无构建动态加载。
- 服务端：`/v1/command` done meta 新增 `stage` 轻量指令。
- 兼容：低端/减少动效/WebGL 失败自动回退 SVG 舆图与纸面；设置可关闭。
- 验证：727 tests collected / exit 0；生产 smoke ok；acceptance failures=[]。
- 边界：程序化剪影级舞台，非写实模型；WebGPU/TSL 尚未启用；真实低端机矩阵待测。


## 13. Three.js 全维度扩展（v0.3.320）

- 3D 天下舆图：地形/山脉/河流/道路/都邑/城邑/时令事件信标；点击节点与原 2D 详情联动。
- 本城 3D 剖景：护城河、城堞、城门楼、宫城高台、区划建筑簇、当前区划光柱；点击区划联动原区划切换。
- 手游模式世界舞台：天穹、远山、城墙、树木、灯火、众生剪影、雨雪、季节色；服务端 stage 指令含 terrain/district/season/weather/event/night。
- 3D 本世行迹（生平弹窗）与 3D 家宅星图（世相页），均支持拖拽/滚轮/投影标签，关闭自动 dispose。
- three.js 改为 minified vendor（约 703KB，较 unminified 1.9MB 瘦身 63%），保留 MIT LICENSE。
- 兼容：低端/减少动效/WebGL 失败自动回 SVG 舆图/纸面；设置可关闭世界舞台；无 3D 时首屏不加载 three.js。
- 验证：727 collected / 全量 exit 0；生命周期测试连续 20 次通过；生产 smoke ok；acceptance failures=[]；v0.3.320 已部署。
- 边界：程序化剪影级舞台，不是写实 3A 资产；未启用 WebGPU/TSL；真实低端机/弱网/发热矩阵待测。


## 14. WebGPU/TSL 实验与街巷（v0.3.320）

- 3D 街巷第三层：本城点击区划进入街巷剖景，再进入原区划逻辑。
- WebGPU 实验后端可选，默认 WebGL；TSL 节点材质用于 WebGPU 地形；初始化失败自动回退。
- `body.dataset.stageBackend=webgpu|webgl` 可在设置/调试中确认。
- 验证：727 collected / 全量 exit 0；headless Chrome WebGPU 开启/关闭两条路径均无错误；生产 v0.3.320 smoke ok/acceptance failures=[]。


## 15. 3D 扩展再迭代（v0.3.320）

- 3D 街巷 / 历史都城地标 / 城市与街巷行人剪影；
- 舆图「天下近事」浮层与 FPS 自适应降级；
- 3D 风物志：151 个 codex 地域的三维山水小品；
- 3D 史册：digest 事件的三维时间长河；
- 3D 舆图/风物志增加「意境化历史舞台，非考古复原」声明。
- 验证：727 collected / 全量 exit 0；生产 smoke ok；acceptance failures=[]；v0.3.320。


## 16. 事件地景接口（v0.3.320）

- `GET /v1/world/scars`：只读返回当前赛季已发生地域事件（regionId/kind/title/body/status/window/result）。
- 天下页拉取 scars，3D 舆图渲染焦土/石碑/旗幡；灾异关键字过滤，不把列传当地景灾害。
- 验证：接口生产返回「冬赈 · sa_yong」；新增回归测试；全量 exit 0；smoke/acceptance 通过。


## 17. 3D 画质/暂停/详情收尾（v0.3.320）

- 设置新增自动/高/中/低三维画质；低档舞台回退纸面。
- 打开抽屉暂停世界舞台，关闭恢复；舞台 FPS 低于 20 自动降 DPR。
- 3D 行迹/家宅星图点击显示地点/成员详情。
- 生产 smoke ok；acceptance failures=[]；全量后端测试 728 collected / exit 0（v0.3.293 基线）。


## 18. 一致性守卫与真实行路（v0.3.320）

- `narrative/coherence.py`：逐句上下文审计 + 局部修正；不整段替换；命令 meta 带 coherence 报告。
- 近邻都邑行路：服务端返回 journey 四步/距离/耗时/到达文案/疲劳；前端全屏步骤/进度 overlay，实时更新地点与地图。
- 验证：740 tests collected / exit 0；生产 smoke ok；acceptance failures=[]；行路 UI 实测成功。


## 19. 场景级一致性与行路事件（v0.3.320）

- 场景级审计：跨段重复句只修后续出现，未知说话人替换为家里人；英文 locale 使用英文修补，不注入中文。
- 行路 journey 增加路边野店/粮车/渡口/同乡/风尘等确定性 encounter，overlay 中段显示。
- 行路仍是四步实时 overlay：出城/官道/望城/入城，结束更新地点与地图。
- 验证：全量测试 exit 0（含英文 locale）；生产 smoke ok；acceptance failures=[]。


## 20. 舞台收窄与网格行囊（v0.3.320）

- 世界舞台默认收窄至 20–22%，可展开/收起；新增舆图入口；世界钟昼夜实时驱动。
- 行囊改为网格槽位 + 搜索/筛选/容量/详情；保留叙事来历与旧事；货币不占格。
- 生产 smoke/acceptance 待复跑；截图 artifacts/threejs/stage-compact.png、bag-grid.png。


## 21. 行囊排序/拖拽（v0.3.320）

- 行囊支持默认/类别/名称/品相排序与拖拽换位，偏好本地保存。
- 生产 smoke/acceptance 待复跑；验证行囊 5 物品/12 格、类别排序正常。


## 22. 世界舞台热点（v0.3.320）

- 舞台地点/天气改为可点击，打开天下舆图；双击画布展开/收起。
- 生产 smoke/acceptance 待复跑。


## 23. 行囊闭环（v0.3.320）

- 网格背包：排序/拖拽/分类/搜索、SVG 类别图标、详情用/卖/赠予/丢弃/挂市/旧事。
- 新增 `POST /v1/items/discard`；钱财不可丢。
- 生产 v0.3.320 smoke/acceptance 待复跑。


## 24. 装备槽/扩容/舞台实时场景（v0.3.320）

- 行囊：装备槽（手中/身上/所佩/随身）、扩容、SVG 图标、排序/拖拽、赠予/丢弃/挂市/旧事。
- 世界舞台：服务端 stage v2 携带 action props/focus/actors；前端按动作重建场景道具与镜头，不再是静态布景。
- 验证：目标全量测试 exit 0；生产 smoke/acceptance 待复跑。


## 25. 舞台实时场景/行囊装备（v0.3.320）

- 世界舞台 stage v2：动作道具/焦点/在场者随命令实时变化；新增「问」快捷入口。
- 行囊：装备槽、容量扩容、赠予/丢弃/挂市、SVG 图标、排序/拖拽。
- 一致性：身份泛称不再误判为不在场者；[SPEAK:] 标记规范化。
- 验证：目标全量 exit0；生产 smoke/acceptance 通过。


## 26. 舞台地标/行路轨迹/装备（v0.3.320）

- 舞台地标随 regionId 变化；行路 overlay 有城际轨迹与移动光点。
- 行囊装备槽/扩容/赠予/丢弃/挂市/旧事；SVG 图标。
- 验证：全量测试目标 exit0；生产 smoke/acceptance 已过。


## 27. 年龄写回锁防护（v0.3.320）

- `ensure_current_age` 微小年龄推进不落库，避免同角色并发请求行锁等待与 502。
- 生产 v0.3.320 smoke/acceptance 通过。


## 28. 行囊图标资产化（v0.3.320）

- 物品图标改为 `web/assets/items/*.svg` 静态资产；行囊仍为网格+装备槽+详情。
- 生产 v0.3.320 smoke/acceptance 通过。


## 29. 3D 行路/小屏舞台（v0.3.325）

- 3D 舆图 playTravel 光点；行路 overlay 底部化+透明化。
- 小屏舞台 clamp 保底；一致性回忆句不再误改。
- 生产 v0.3.325 smoke/acceptance 通过。


## 30. WebGPU 后处理/弱网（v0.3.327）

- WebGPU 舞台 TSL 后处理暗角；失败回退。
- API 22s 超时；低端矩阵与全量回归。


## 31. 流式输出恢复（v0.3.328）

- command SSE 恢复真实 delta 流；前端 provisional 草稿实时显示，定稿替换。
- 生产实测 first delta 1.484s、18 deltas、done 17.652s。


## 32. 舞台游戏化 HUD（v0.3.332）

- 舞台内嵌人物状态、即时动作 hotbar、交互 feed；动作结果/对话/交互消息进舞台。
- 320/768/1440 三种布局验证；移动端提示不遮舞台。


## 33. 一体化舞台/底部收纳（v0.3.337）

- 舞台+正文贴合；动作进舞台 hotbar；底部册页收为悬浮按钮，三端验证。


## 34. 顶部 HUD/悬浮册页/模态框头（v0.3.343）

- 世界钟进 gameHud，舞台重复状态隐藏；FAB 移到发送键右侧。
- 生平/风物/制度标题与关闭按钮 sticky。


## 35. 顶部 header 恢复（v0.3.344）

- 恢复 compact topbar（世界钟/地点/阶段），gameHud 隐藏，舞台状态唯一。
- FAB 移到发送键右侧；modal sticky 头保留。


## 36. 回滚误恢复 topbar（v0.3.345）

- 游戏模式 topbar 保持隐藏，gameHud 为顶部状态条；不再恢复旧 header。


## 37. 手游全屏世界舞台（v0.3.348）

- 手机端舞台全屏、正文底部玻璃对话面板、阅读模式可展开收起。
- 三端分离：手机全屏舞台；平板/PC 保持一体化布局。


## 38. 真全屏舞台/3D 程序化（v0.3.353）

- 手游全屏舞台去掉展开/收起；程序化天穹/前景/演员动画/3D 效果字/对白气泡。
- 动作结果、对白、交互消息、新场景均汇入 3D 舞台。


## 39. 手游动作栏可见性（v0.3.354）

- 手机全屏舞台动作 hotbar 放大为整行 48px 高「动作」栏，修复看不见问题。


## 40. 真机差异/CSS 保底舞台（v0.3.355）

- 放宽真机质量门槛；WebGL 失败时 CSS 全屏舞台+HUD 保底。
- viewport 加 interactive-widget。


## 41. 真机 3D 布景崩溃修复（v0.3.366）

- `buildTerrain` 的 opts ReferenceError 修复；terrain/ward/actors 真正创建。
- 手机 HUD 收拢：gameHud 状态、图标动作坞、对话头像、FAB 册页。


## 42. 角色/对白 HUD 严谨化（v0.3.367）

- 舞台玩家按真实性别/年龄生成；对白说话人独立头像/姓名条；缺失 NPC 程序化生成。


## 43. 动作收纳/说话人/融合（v0.3.368）

- 动作收为 ✦ FAB；对白说话人内嵌头像；对话层渐变融入全屏舞台。


## 44. 动作按钮/暗金动作盘（v0.3.370）

- 修复 ✦ 动作按钮未绑定；动作盘改为暗金 RPG 风格。


## 45. scene 全屏覆盖舞台（v0.3.371）

- 手游 scene 改为 inset:0 全屏渐变层，3D 舞台全部作为背景。
