# 《人间》外部史学审校包（交接说明）

## 1. 用途

把开放世界 151 个历史节点、20 朝代制度层交给**外部独立史学编辑**逐条审阅、批注、签字。  
本文件是操作说明，不代表外部签字已经完成。

## 2. 导出物

```text
API: GET /v1/world/history-review.csv
API: GET /v1/world/history-review/packet
脚本: scripts/export_history_review.py
```

CSV 字段：

```text
moduleId, regionId, nameZh, nameEn, kind,
startYear, endYear, sourceNote, noteZh, noteEn,
reviewStatus, reviewedAt, caveat,
districtCount, districtCaveat
```

## 3. 审校流程

1. 打开 CSV，按朝代/节点逐条阅读；
2. 核对：
   - 地名与今地对应；
   - 起讫年；
   - 史源是否可靠；
   - 区划数量（districtCount）与「概括性通名，不是具体遗址复原」限定是否接受；
   - 说明是否把争议写死；
   - 是否出现真实墓葬/未公开文物/盗掘/现代政治映射；
3. 在 `review_note` 写修改建议；
4. 有异说时写“存疑/有异说”，不强行定论；
5. 审校人签字并写日期；
6. 签字版本回传后，再更新 `REVIEW_AT`、`externalSigned=true`。

## 4. 已知 caveat

```text
qin_luoyang  秦洛阳定位有异说
qin_ji       秦姬姓/嬴姓表述
wz_ji        吴越姬姓细节
ssong_ezhou  南宋鄂州地位
tk_xuchang   曹魏许昌是否正式都城
sa_jiang     春秋江国地望
```

## 5. 当前状态

```text
内部逐条复核：151/151
状态：terminal
外部独立签字：未完成
```

**在外部编辑实际签字前，不得对外宣称“已通过外部史学审校”。**

## 5.1 外部签字页

```text
https://renjian.wop.cc/history-review
```

页面无需登录，需填写审校令牌后提交；成功后写 `history_reviews` 并置 externalSigned=true。

## 6. 签字 API（外部编辑实际操作）

```text
POST /v1/world/history-review/signoff
Header: X-History-Review-Token: <HISTORY_REVIEW_TOKEN>
Body:
{
  "reviewerName": "审校人姓名",
  "reviewerOrg": "机构",
  "notes": "审校意见",
  "caveatsAck": true
}
```

- 未配置 `HISTORY_REVIEW_TOKEN` 时返回 503，明确“未启用”；
- token 错误 403；
- 未确认 caveat 409；
- 成功后 `/v1/world/history-review/status` 返回 `externalSigned=true` 与 `signedBy/signedAt`；
- 签字记录存 `history_reviews` 表。

## 7. 当前生产状态

```text
history_reviews 表已迁移
externalSigned = false
signoff 端点返回 503（未配置外部 token）
```
