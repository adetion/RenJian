"""二十朝代赋役速览与家户税负折算。

税率/役期用于游戏内“折算”，不是把现代税率套到古代；各朝征收对象、
货币与优免不同，无法用一套精确公式还原，故只取有代表性的制度轮廓。
"""

from __future__ import annotations

from typing import Any, Dict, List

GS_DAY = 86_400
PERIOD_DAYS = 90

MODULE_FISCAL: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"label": "籍田、贡赋、力役", "labelEn": "royal field, tribute, corvee", "landRate": 0.10, "headRate": 0.0, "corveeDays": 20, "note": "庶人先公后私，籍田与社祭、军赋并行；贵族有优免。", "noteEn": "Commoners worked royal fields and owed tribute and labor; nobles held exemptions."},
    "spring_autumn": {"label": "初税亩、军赋、力役", "labelEn": "tax per mu, military levies, corvee", "landRate": 0.12, "headRate": 0.0, "corveeDays": 25, "note": "按亩征税渐起，霸主会盟与军赋加重。", "noteEn": "Per-mu taxation spread; hegemony and war levies grew."},
    "warring_states": {"label": "田租、户赋、军赋", "labelEn": "land, household and military taxes", "landRate": 0.15, "headRate": 0.2, "corveeDays": 30, "note": "变法后按田亩/户等征赋，军赋与徭役沉重。", "noteEn": "Reforms taxed land and households; military and labor demands were heavy."},
    "qin": {"label": "田租、口赋、徭役", "labelEn": "land tax, poll tax, corvee", "landRate": 0.20, "headRate": 0.5, "corveeDays": 45, "note": "秦律细密、役重；田租口赋并征，误期有罚。", "noteEn": "Qin law was detailed and corvee heavy; late service was punished."},
    "western_han": {"label": "田租三十税一、算赋口赋、更卒", "labelEn": "land tax, poll taxes, rotating labor", "landRate": 0.033, "headRate": 0.3, "corveeDays": 20, "note": "田租轻、人头税重；更卒、正卒、戍卒分番。", "noteEn": "Land tax was light, poll taxes heavy; rotating service was divided."},
    "eastern_han": {"label": "田租、口赋、户调、徭役", "labelEn": "land, poll, household levies and corvee", "landRate": 0.08, "headRate": 0.3, "corveeDays": 25, "note": "豪强田庄有隐户，度田失败；灾年减免。", "noteEn": "Great estates hid households; land surveys failed; disaster relief existed."},
    "three_kingdoms": {"label": "户调、田租、屯田分成", "labelEn": "household levy, land tax, garrison share", "landRate": 0.15, "headRate": 0.2, "corveeDays": 30, "note": "战乱中军粮优先；屯田民按分成纳粮。", "noteEn": "Military grain came first; garrison colonists paid a share."},
    "western_jin": {"label": "户调式、田租、徭役", "labelEn": "household levy, land tax, corvee", "landRate": 0.12, "headRate": 0.2, "corveeDays": 25, "note": "按户等征户调；士族荫客、荫亲属有优免。", "noteEn": "Household levies by grade; elite families held exemptions."},
    "eastern_jin": {"label": "侨旧赋役、田租、户调", "labelEn": "refugee and local levies", "landRate": 0.12, "headRate": 0.2, "corveeDays": 25, "note": "侨置州郡赋役不均，土断后整顿；士族优免。", "noteEn": "Refugee registrations made levies uneven; after land resettlement they were regularized."},
    "northern_southern": {"label": "租调、均田、三长制", "labelEn": "grain and cloth levies, equal-field, tri-chief", "landRate": 0.12, "headRate": 0.15, "corveeDays": 25, "note": "北朝均田与三长制；南朝门阀优免、赋役不均。", "noteEn": "Northern equal-field and tri-chief systems; southern elite exemptions."},
    "sui": {"label": "租调力役、大索貌阅", "labelEn": "grain, cloth and labor levies", "landRate": 0.10, "headRate": 0.15, "corveeDays": 20, "note": "均田、租调；大索貌阅整顿户口，增加纳税户。", "noteEn": "Equal-field and levies; household registration audits expanded taxpayers."},
    "tang": {"label": "租庸调 → 两税法", "labelEn": "zu-yong-diao, then two-tax system", "landRate": 0.10, "headRate": 0.15, "corveeDays": 20, "note": "前期租庸调，780 年后两税按资产田亩；色役、杂税仍多。", "noteEn": "Early zu-yong-diao; after 780 the two-tax system assessed assets and land."},
    "five_dynasties": {"label": "两税、杂税、军赋", "labelEn": "two taxes, surtaxes, military levies", "landRate": 0.15, "headRate": 0.2, "corveeDays": 30, "note": "藩镇军费重，附加税繁多；南方相对轻。", "noteEn": "Warlord military costs brought heavy surtaxes; the south was lighter."},
    "northern_song": {"label": "两税、支移折变、商税", "labelEn": "two taxes, transport surcharges, commercial tax", "landRate": 0.10, "headRate": 0.1, "corveeDays": 15, "note": "两税、支移折变；商税、专卖与徭役并行。", "noteEn": "Two taxes with transport surcharges; commercial taxes and monopolies too."},
    "southern_song": {"label": "两税、经总制钱、和籴", "labelEn": "two taxes, surcharges, grain requisition", "landRate": 0.12, "headRate": 0.1, "corveeDays": 15, "note": "军费大，经总制钱、和籴、杂税叠加。", "noteEn": "War costs added surcharges and grain requisitions."},
    "liao_jin_xia": {"label": "贡赋、户调、榷场税", "labelEn": "tribute, household levies, frontier market tax", "landRate": 0.12, "headRate": 0.15, "corveeDays": 25, "note": "部族与汉地异制；边市、榷场税重要。", "noteEn": "Tribal and Chinese-style administration differed; frontier market taxes mattered."},
    "yuan": {"label": "税粮、科差、包银", "labelEn": "grain tax, levies, silver payments", "landRate": 0.12, "headRate": 0.2, "corveeDays": 20, "note": "南北异制；村社催征，包银、俸钞折纳。", "noteEn": "North and south differed; village communities collected taxes."},
    "ming": {"label": "里甲赋役、一条鞭法", "labelEn": "li-jia levies, single-whip reform", "landRate": 0.10, "headRate": 0.1, "corveeDays": 20, "note": "前期里甲、均徭；后期一条鞭折银，加派渐重。", "noteEn": "Early li-jia service; later single-whip commutation into silver."},
    "qing": {"label": "地丁银、漕粮、盐课", "labelEn": "land and poll silver, grain tribute, salt tax", "landRate": 0.08, "headRate": 0.05, "corveeDays": 10, "note": "摊丁入亩后丁银并入地亩；漕粮、盐课、关税并重。", "noteEn": "Poll silver merged into land after the reform; grain, salt and customs mattered."},
    "republic": {"label": "田赋、厘金、关税、盐税", "labelEn": "land tax, likin, customs, salt tax", "landRate": 0.12, "headRate": 0.05, "corveeDays": 5, "note": "税制混乱、地方附加多；后期法币通胀。", "noteEn": "Fragmented taxes and local surcharges; later inflation."},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_FISCAL.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing: List[str] = []
    for mid, data in MODULE_FISCAL.items():
        for key in ("label", "labelEn", "note", "noteEn"):
            if not str(data.get(key) or "").strip():
                missing.append(f"{mid}.{key}")
    return {"modules": len(MODULE_FISCAL), "missing": missing, "ok": not missing}


def current_period(gs: int) -> int:
    return int(int(gs) // (PERIOD_DAYS * GS_DAY))
