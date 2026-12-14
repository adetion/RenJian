"""二十朝代军制速览与军饷折算。

兵源、编制、军饷与边防因朝代差异极大；游戏只取可感知的制度轮廓，
不把某朝军制套到另一朝。
"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_MILITARY: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"label": "王师、诸侯师旅、车战", "labelEn": "royal and ducal armies, chariot warfare", "service": "兵农合一，国人为兵", "serviceEn": "farmer-soldiers; citizens served", "term": "战时征发", "termEn": "levied in war", "pay": "粮、田、赏赐", "payEn": "grain, land, rewards", "stipendBei": 1.0, "equipment": "青铜戈矛、弓矢、战车", "frontier": "对淮夷、犬戎、荆楚", "note": "西六师、成周八师；车战为主，兵农合一。", "caveat": "西周军制细节多由金文与礼书推知。"},
    "spring_autumn": {"label": "国人当兵、车战、霸主会盟", "labelEn": "citizen soldiers, chariots, hegemonic alliances", "service": "国人兵役，野人负担有限", "serviceEn": "citizens served; rural commoners had limited duty", "term": "战时", "termEn": "wartime", "pay": "粮、赏、战利", "payEn": "grain, rewards, spoils", "stipendBei": 1.1, "equipment": "青铜兵器、战车、舟师", "frontier": "诸侯争霸、戎狄", "note": "车战为主，步兵渐重；会盟与军赋并行。", "caveat": "各国兵制差异大，不能一概而论。"},
    "warring_states": {"label": "大规模征兵、军功爵", "labelEn": "mass conscription and military ranks", "service": "郡县征兵，军功授爵", "serviceEn": "commandery conscription; ranks for merit", "term": "长期", "termEn": "long service", "pay": "粮、爵位、田宅", "payEn": "grain, rank, land", "stipendBei": 1.2, "equipment": "铁兵器、弩、骑兵", "frontier": "合纵连横、北御匈奴", "note": "步兵、骑兵、弩兵并用；军功爵激励。", "caveat": "商鞅军功爵细节有争议，不能套用于所有列国。"},
    "qin": {"label": "郡县征兵、军功爵二十等", "labelEn": "commandery conscription; twenty ranks", "service": "兵役与徭役结合", "serviceEn": "military and labor service combined", "term": "长期/戍边", "termEn": "long/frontier garrison", "pay": "粮、爵、赏", "payEn": "grain, rank, rewards", "stipendBei": 1.2, "equipment": "标准化青铜/铁兵器、弩", "frontier": "北击匈奴、南征百越", "note": "中央禁军、郡县兵；军功爵与严刑并用。", "caveat": "秦军编制与爵位实际关系复杂。"},
    "western_han": {"label": "南北军、郡国兵、募兵", "labelEn": "north/south armies, commandery troops, volunteers", "service": "更卒、正卒、戍卒；后期募兵", "serviceEn": "rotating, regular and frontier service; later volunteers", "term": "分番", "termEn": "rotating terms", "pay": "粮、钱、赏", "payEn": "grain, coin, rewards", "stipendBei": 1.4, "equipment": "铁兵器、弩、骑兵", "frontier": "匈奴、西域、羌", "note": "武帝扩骑兵、屯田；边防与丝路。", "caveat": "汉军编制前后变化大。"},
    "eastern_han": {"label": "郡国兵、募兵、家兵", "labelEn": "commandery troops, volunteers, private retainers", "service": "郡国兵衰，募兵与家兵并重", "serviceEn": "commandery troops declined; volunteers and retainers", "term": "长期/战时", "termEn": "long/wartime", "pay": "粮、钱、赏", "payEn": "grain, coin, rewards", "stipendBei": 1.3, "equipment": "铁兵器、弩、骑兵", "frontier": "羌患、西域、南匈奴", "note": "豪强家兵兴起；边防长期消耗。", "caveat": "东汉军制地方化，中央控制力下降。"},
    "three_kingdoms": {"label": "世兵、募兵、屯田兵", "labelEn": "hereditary soldiers, volunteers, garrison colonists", "service": "世兵制、军户；屯田养兵", "serviceEn": "hereditary military households; garrison farming", "term": "世袭/长期", "termEn": "hereditary/long", "pay": "粮、赏、屯田分成", "payEn": "grain, rewards, farm shares", "stipendBei": 1.3, "equipment": "铁兵器、弩、水军", "frontier": "魏蜀吴对峙、江防", "note": "水军（吴）、骑兵（魏）为重；屯田供军。", "caveat": "三国军制多承汉制而各有变通。"},
    "western_jin": {"label": "世兵制、都督领兵、宗室掌军", "labelEn": "hereditary soldiers, military governors, royal command", "service": "世兵、都督；宗室诸王掌军", "serviceEn": "hereditary soldiers; princes commanded armies", "term": "世袭/长期", "termEn": "hereditary/long", "pay": "粮、赏、田", "payEn": "grain, rewards, land", "stipendBei": 1.2, "equipment": "铁兵器、弩、骑兵", "frontier": "内迁胡族、边患", "note": "八王之乱后军制崩坏。", "caveat": "西晋军制与宗室政治纠缠，难以单线描述。"},
    "eastern_jin": {"label": "世兵、募兵、北府兵", "labelEn": "hereditary troops, volunteers, Beifu army", "service": "世兵衰，募兵与北府兵兴", "serviceEn": "hereditary service declined; volunteers and Beifu army", "term": "长期/战时", "termEn": "long/wartime", "pay": "粮、赏", "payEn": "grain, rewards", "stipendBei": 1.2, "equipment": "铁兵器、水军、弩", "frontier": "北伐、江防", "note": "江防与北伐并重；士族影响军中。", "caveat": "北府兵兴衰与政治斗争密切相关。"},
    "northern_southern": {"label": "府兵萌芽、部落兵、水军", "labelEn": "incipient fubing, tribal troops, river navies", "service": "北朝府兵/部落兵；南朝募兵/世兵", "serviceEn": "northern fubing/tribal troops; southern volunteers/hereditary", "term": "分番/长期", "termEn": "rotation/long", "pay": "粮、赏、田", "payEn": "grain, rewards, land", "stipendBei": 1.2, "equipment": "铁兵器、马具、舟师", "frontier": "南北对峙、柔然/突厥", "note": "胡汉军制杂糅；水军与骑兵并重。", "caveat": "府兵制形成时间与北朝关系有争议。"},
    "sui": {"label": "府兵制、兵农合一", "labelEn": "fubing system, farmer-soldiers", "service": "府兵，兵农合一", "serviceEn": "fubing; soldiers farmed in peace", "term": "分番", "termEn": "rotating", "pay": "粮、田、赏", "payEn": "grain, land, rewards", "stipendBei": 1.3, "equipment": "铁兵器、骑兵、水军", "frontier": "突厥、高句丽、吐谷浑", "note": "府兵与均田相配；征高句丽消耗巨大。", "caveat": "隋府兵制与前代关系有争议。"},
    "tang": {"label": "府兵 → 募兵、节度使", "labelEn": "fubing to professional armies and military governors", "service": "前期府兵，后期募兵/藩镇", "serviceEn": "early fubing; later professional and provincial armies", "term": "分番/长期", "termEn": "rotation/long", "pay": "粮、绢、赏", "payEn": "grain, silk, rewards", "stipendBei": 1.5, "equipment": "铁兵器、陌刀、骑兵", "frontier": "突厥、吐蕃、契丹、南诏", "note": "府兵瓦解后募兵与节度使坐大。", "caveat": "府兵制起止时间与均田制关系有争议。"},
    "five_dynasties": {"label": "牙兵、禁军、藩镇", "labelEn": "guard troops, imperial armies, warlord commands", "service": "牙兵、募兵；武人政治", "serviceEn": "guard troops and volunteers; military politics", "term": "长期/世袭", "termEn": "long/hereditary", "pay": "粮、赏、劫掠", "payEn": "grain, rewards, plunder", "stipendBei": 1.6, "equipment": "铁兵器、骑兵、攻城器", "frontier": "契丹、十国", "note": "禁军与牙兵决定政权更替；军费沉重。", "caveat": "五代军制混乱，记载零散。"},
    "northern_song": {"label": "禁军、厢军、更戍法", "labelEn": "imperial and provincial armies, rotation system", "service": "募兵，禁军/厢军", "serviceEn": "volunteer armies; imperial and provincial", "term": "长期", "termEn": "long", "pay": "粮、钱、赏", "payEn": "grain, coin, rewards", "stipendBei": 1.6, "equipment": "弩、火器雏形、城防", "frontier": "辽、西夏、吐蕃", "note": "强干弱枝、更戍法；冗兵冗费。", "caveat": "宋代军制复杂，禁军/厢军/乡兵差异大。"},
    "southern_song": {"label": "屯驻大军、水军", "labelEn": "garrison armies and river/naval forces", "service": "募兵，屯驻大军", "serviceEn": "volunteer garrison armies", "term": "长期", "termEn": "long", "pay": "粮、钱、赏", "payEn": "grain, coin, rewards", "stipendBei": 1.7, "equipment": "火器、弩、战船", "frontier": "金、蒙古；江防海防", "note": "水军与城防重要；军费巨大。", "caveat": "南宋军制与权相政治关系密切。"},
    "liao_jin_xia": {"label": "部族军、猛安谋克、军司", "labelEn": "tribal armies, meng-an mou-ke, military commands", "service": "部族兵/猛安谋克/签军", "serviceEn": "tribal troops, meng-an mou-ke, levies", "term": "世袭/战时", "termEn": "hereditary/wartime", "pay": "牧地、赏、粮", "payEn": "pasture, rewards, grain", "stipendBei": 1.3, "equipment": "骑兵、铁兵器、攻城器", "frontier": "宋、草原各部", "note": "兵民合一；骑兵为主，边市与战争并行。", "caveat": "辽金西夏军制差异极大，不能合并叙述。"},
    "yuan": {"label": "怯薛、探马赤、汉军、新附军", "labelEn": "imperial guard, Mongol, Han and surrendered armies", "service": "军户世袭、签军", "serviceEn": "hereditary military households and levies", "term": "世袭/长期", "termEn": "hereditary/long", "pay": "粮、钞、赏", "payEn": "grain, paper money, rewards", "stipendBei": 1.4, "equipment": "骑兵、火炮、攻城器", "frontier": "欧亚、日本、东南亚", "note": "怯薛与探马赤为核心；站赤保障调动。", "caveat": "元代军户与民族等级交织，制度复杂。"},
    "ming": {"label": "卫所制、募兵、边镇", "labelEn": "wei-suo system, volunteers, frontier garrisons", "service": "卫所军户，后期募兵", "serviceEn": "hereditary garrison households; later volunteers", "term": "世袭/长期", "termEn": "hereditary/long", "pay": "粮、银、赏", "payEn": "grain, silver, rewards", "stipendBei": 1.4, "equipment": "火器、冷兵器、战船", "frontier": "北元、倭寇、辽东", "note": "卫所与募兵并行；九边军费沉重。", "caveat": "卫所制实际执行差异大，后期废弛。"},
    "qing": {"label": "八旗、绿营、勇营、新军", "labelEn": "banners, Green Standard, militia, New Army", "service": "八旗世袭、绿营募兵", "serviceEn": "hereditary banners; Green Standard volunteers", "term": "世袭/长期", "termEn": "hereditary/long", "pay": "饷银、旗地、赏", "payEn": "silver pay, banner land, rewards", "stipendBei": 1.6, "equipment": "火器、骑射、近代枪炮", "frontier": "准噶尔、三藩、列强", "note": "八旗/绿营为常备，后期勇营、新军；军饷与旗地制度绑定。", "caveat": "八旗与绿营待遇、战斗力前后变化大。"},
    "republic": {"label": "新军、北洋军、国民革命军", "labelEn": "New Army, Beiyang Army, National Revolutionary Army", "service": "募兵/征兵；地方军阀", "serviceEn": "volunteers/conscription; warlord armies", "term": "长期/战时", "termEn": "long/wartime", "pay": "饷银、粮、赏", "payEn": "silver pay, grain, rewards", "stipendBei": 1.8, "equipment": "近代步枪、机枪、火炮", "frontier": "军阀混战、抗日", "note": "近代军制建立，但派系与财政割裂。", "caveat": "民国军队派系复杂，不能统一描述。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_MILITARY.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing: List[str] = []
    for mid, data in MODULE_MILITARY.items():
        for key in ("label", "service", "pay", "note"):
            if not str(data.get(key) or "").strip():
                missing.append(f"{mid}.{key}")
    return {"modules": len(MODULE_MILITARY), "missing": missing, "ok": not missing}
