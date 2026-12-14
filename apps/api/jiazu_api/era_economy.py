"""二十朝代经济/金融速览：通行货币、物价水平、信用形态、市场制度。

数值仅用于界面与叙事提示；实际家户结算仍以内部一般等价物“贝”统一表示，
避免跨朝代汇率把玩家账目弄乱。历史货币名称只作展示与对话依据。
"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_ECONOMY: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"currency": "贝朋", "currencyEn": "cowrie strings", "priceIndex": 1.0, "credit": "里社赊贷、贵族借贷", "creditEn": "lineage and village credit", "market": "王畿市、里社交换", "marketEn": "royal markets and village exchange", "note": "贝为主要等价物，布帛、铜块并用；交易重质人、契券。"},
    "spring_autumn": {"currency": "布币、刀币、贝", "currencyEn": "cloth and knife money", "priceIndex": 1.05, "credit": "贵族放贷、商人赊卖", "creditEn": "aristocratic loans, merchant credit", "market": "诸侯都城、市官", "marketEn": "capital markets under market officers", "note": "货币形态因国而异，布帛仍为重要支付手段。"},
    "warring_states": {"currency": "刀布圜钱", "currencyEn": "knife, spade and round coins", "priceIndex": 1.1, "credit": "高利贷、货币借贷", "creditEn": "usury and money loans", "market": "大城市市集、关市", "marketEn": "large city markets and frontier markets", "note": "货币经济扩张，商贾、高利贷活跃；各国度量衡不一。"},
    "qin": {"currency": "半两钱", "currencyEn": "banliang coin", "priceIndex": 1.15, "credit": "官府赊贷有限", "creditEn": "limited state credit", "market": "郡县市、官市", "marketEn": "commander y markets", "note": "统一货币、度量衡；盐铁之利归官。"},
    "western_han": {"currency": "五铢钱", "currencyEn": "wuzhu coin", "priceIndex": 1.1, "credit": "子钱家、官府赊贷", "creditEn": "money-lenders and state loans", "market": "长安市、郡国市", "marketEn": "Chang'an and commandery markets", "note": "五铢钱、盐铁官营、均输平准；黄金、布帛兼用。"},
    "eastern_han": {"currency": "五铢钱、布帛", "currencyEn": "wuzhu coin and cloth", "priceIndex": 1.2, "credit": "豪强放贷、赊贷", "creditEn": "elite and merchant credit", "market": "洛阳市、郡县市", "marketEn": "Luoyang and local markets", "note": "货币经济波动，布帛地位上升；豪强庄园自给。"},
    "three_kingdoms": {"currency": "五铢、直百钱、大泉", "currencyEn": "wuzhu, zhibai and daquan coins", "priceIndex": 1.35, "credit": "军府借贷、屯田预支", "creditEn": "military and garrison credit", "market": "军市、都城", "marketEn": "army markets and capitals", "note": "战乱与币制混乱，谷帛常作支付；各国货币不同。"},
    "western_jin": {"currency": "五铢、布帛", "currencyEn": "wuzhu coin and cloth", "priceIndex": 1.3, "credit": "士族放贷、田庄赊贷", "creditEn": "aristocratic estate credit", "market": "洛阳、州郡市", "marketEn": "Luoyang and provincial markets", "note": "货币经济衰退，布帛为重要货币；庄园自给。"},
    "eastern_jin": {"currency": "布帛、钱", "currencyEn": "cloth and coin", "priceIndex": 1.3, "credit": "士族、佛寺借贷", "creditEn": "aristocratic and temple credit", "market": "建康市、江南草市", "marketEn": "Jiankang and Jiangnan markets", "note": "江南商业渐兴，钱帛并用；侨置影响赋役。"},
    "northern_southern": {"currency": "钱帛并行", "currencyEn": "coin and cloth", "priceIndex": 1.25, "credit": "寺院质库、士族放贷", "creditEn": "temple pawnshops, elite credit", "market": "南北互市、城市市集", "marketEn": "interstate and city markets", "note": "北朝铸币与南朝货币混乱并存；寺院金融兴起。"},
    "sui": {"currency": "五铢钱", "currencyEn": "wuzhu coin", "priceIndex": 1.15, "credit": "官府义仓、寺院借贷", "creditEn": "state granaries and temple credit", "market": "长安、洛阳、运河市", "marketEn": "Chang'an, Luoyang, canal markets", "note": "统一五铢、仓廪丰实；大运河降低运输成本。"},
    "tang": {"currency": "开元通宝", "currencyEn": "kaiyuan tongbao", "priceIndex": 1.2, "credit": "柜坊、飞钱、寺院质库", "creditEn": "deposit shops, flying money, temple pawnshops", "market": "坊市、草市、市舶", "marketEn": "walled markets, rural markets, maritime trade", "note": "开元通宝、两税法、盐铁专卖；飞钱为汇兑雏形。"},
    "five_dynasties": {"currency": "钱帛、铁钱", "currencyEn": "coin, cloth, iron coins", "priceIndex": 1.45, "credit": "藩镇、寺院放贷", "creditEn": "warlord and temple credit", "market": "都城、区域市镇", "marketEn": "capitals and regional towns", "note": "战乱导致币制混乱，南方相对稳定。"},
    "northern_song": {"currency": "铜钱、交子", "currencyEn": "copper coin and jiaozi", "priceIndex": 1.25, "credit": "交子铺、榷场信用", "creditEn": "jiaozi houses and frontier credit", "market": "开封、草市、榷场、市舶", "marketEn": "Kaifeng, rural fairs, border and sea trade", "note": "交子为早期纸币；商税、专卖发达。"},
    "southern_song": {"currency": "铜钱、会子", "currencyEn": "copper coin and huizi", "priceIndex": 1.4, "credit": "会子、质库、海商借贷", "creditEn": "huizi, pawnshops, maritime credit", "market": "临安、市舶、草市", "marketEn": "Lin'an, maritime ports, rural fairs", "note": "纸币扩大、通胀压力；海外贸易繁荣。"},
    "liao_jin_xia": {"currency": "辽钱、金钱、西夏钱", "currencyEn": "Liao, Jin and Xia coins", "priceIndex": 1.3, "credit": "部族互贷、寺院", "creditEn": "tribal and temple credit", "market": "边市、榷场", "marketEn": "frontier markets", "note": "多种货币并存，边市与朝贡贸易重要。"},
    "yuan": {"currency": "交钞、白银", "currencyEn": "jiaochao paper money, silver", "priceIndex": 1.55, "credit": "斡脱钱、寺院、官府", "creditEn": "ortoq credit, temples, state", "market": "大都、泉州、站赤", "marketEn": "Dadu, Quanzhou, post stations", "note": "纸币为主、通胀严重；欧亚贸易网络发达。"},
    "ming": {"currency": "宝钞、白银、制钱", "currencyEn": "baochao, silver, copper cash", "priceIndex": 1.45, "credit": "钱庄雏形、典当、商帮", "creditEn": "early banks, pawnshops, merchant guilds", "market": "北京、南京、运河市镇", "marketEn": "Beijing, Nanjing, canal towns", "note": "宝钞贬值、白银货币化；一条鞭法折银。"},
    "qing": {"currency": "银两、制钱", "currencyEn": "silver ingots and copper cash", "priceIndex": 1.5, "credit": "票号、钱庄、典当", "creditEn": "draft banks, qianzhuang, pawnshops", "market": "北京、江南市镇、海关", "marketEn": "Beijing, Jiangnan towns, customs houses", "note": "银钱并行、票号汇兑；后期银元、新式银行。"},
    "republic": {"currency": "银元、法币", "currencyEn": "silver dollar, fabi", "priceIndex": 1.8, "credit": "银行、钱庄、交易所", "creditEn": "banks, qianzhuang, exchanges", "market": "上海、武汉、天津、广州", "marketEn": "Shanghai, Wuhan, Tianjin, Guangzhou", "note": "币制改革与通胀并存；近代金融体系建立。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_ECONOMY.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing: List[str] = []
    for mid, data in MODULE_ECONOMY.items():
        for key in ("currency", "currencyEn", "credit", "market", "note"):
            if not str(data.get(key) or "").strip():
                missing.append(f"{mid}.{key}")
    return {"modules": len(MODULE_ECONOMY), "missing": missing, "ok": not missing}
