"""二十朝代灾害与赈济速览：灾种、仓储、赈济方式。"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_DISASTER: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"hazards": ["旱", "蝗", "疫"], "relief": ["王赈", "社仓", "邻里互助"], "note": "灾年王命赈粟、减免贡赋；里社互济。", "caveat": "西周赈灾记载有限，多由礼书与金文推知。"},
    "spring_autumn": {"hazards": ["旱", "水", "蝗", "兵灾"], "relief": ["诸侯赈粟", "会盟乞籴", "里社互济"], "note": "灾年诸侯赈济、乞籴于邻国；会盟亦有救灾条款。", "caveat": "各国救灾能力差异大。"},
    "warring_states": {"hazards": ["水", "旱", "蝗", "兵灾"], "relief": ["仓廪", "以工代赈", "移民就食"], "note": "各国建仓、修水利；灾年移民就食。", "caveat": "战国救灾多与变法、军事相关。"},
    "qin": {"hazards": ["旱", "水", "疫", "兵灾"], "relief": ["仓律", "官府赈济"], "note": "秦律有仓律；灾年官府赈济但徭役仍重。", "caveat": "秦赈灾实际执行受徭役与战争影响。"},
    "western_han": {"hazards": ["旱", "水", "蝗", "疫"], "relief": ["常平仓", "赈粟", "假田", "减租"], "note": "常平仓、赈粟、假民田；灾年减免田租。", "caveat": "常平仓实际效果因地方吏治而异。"},
    "eastern_han": {"hazards": ["旱", "水", "蝗", "疫"], "relief": ["常平仓", "义仓雏形", "赈粟", "度田"], "note": "常平、赈粟；豪强隐户影响赈济。", "caveat": "东汉度田失败，赈济常被地方截留。"},
    "three_kingdoms": {"hazards": ["旱", "水", "疫", "兵灾"], "relief": ["屯田", "军粮赈济", "移民"], "note": "屯田供军，灾年军粮优先；民食艰难。", "caveat": "三国赈灾记载零散。"},
    "western_jin": {"hazards": ["旱", "水", "疫"], "relief": ["常平仓", "赈粟", "士族私赈"], "note": "官仓与士族私赈并行；门阀庄园自给。", "caveat": "西晋赈灾受门阀政治影响。"},
    "eastern_jin": {"hazards": ["水", "旱", "疫"], "relief": ["官仓", "佛寺赈济", "侨赈"], "note": "官仓不足，佛寺与士族私赈常见。", "caveat": "东晋赈灾资料多士族视角。"},
    "northern_southern": {"hazards": ["水", "旱", "蝗", "疫"], "relief": ["常平仓", "义仓", "佛寺赈济"], "note": "北朝常平、义仓；南朝佛寺与私赈。", "caveat": "南北朝赈灾制度差异大。"},
    "sui": {"hazards": ["水", "旱", "蝗", "疫"], "relief": ["义仓", "官仓", "赈粟"], "note": "义仓、官仓；隋末仓储虽丰而民乱。", "caveat": "隋代仓储充足不等于赈济到位。"},
    "tang": {"hazards": ["水", "旱", "蝗", "疫"], "relief": ["义仓", "常平仓", "赈粟", "以工代赈"], "note": "义仓、常平仓；灾年赈粟、减免。", "caveat": "唐代义仓后期挪用严重。"},
    "five_dynasties": {"hazards": ["水", "旱", "兵灾", "疫"], "relief": ["军仓", "地方赈济", "寺院"], "note": "战乱中军仓优先；地方与寺院赈济。", "caveat": "五代赈灾记载零散。"},
    "northern_song": {"hazards": ["水", "旱", "蝗", "疫"], "relief": ["常平仓", "义仓", "以工代赈", "赈粜"], "note": "常平、义仓、以工代赈；荒政制度较完备。", "caveat": "宋代荒政执行因地方财政而异。"},
    "southern_song": {"hazards": ["水", "旱", "蝗", "疫"], "relief": ["常平仓", "义仓", "赈粜", "社仓"], "note": "社仓、常平；朱熹社仓影响后世。", "caveat": "南宋社仓实际效果因地区而异。"},
    "liao_jin_xia": {"hazards": ["旱", "雪灾", "蝗", "兵灾"], "relief": ["部族赈济", "官仓", "寺院"], "note": "部族互济、官仓、寺院赈济并行。", "caveat": "辽金西夏灾害记载有限。"},
    "yuan": {"hazards": ["水", "旱", "蝗", "疫"], "relief": ["常平仓", "义仓", "赈粟", "河工"], "note": "常平、义仓；河工与赈济；纸币贬值影响。", "caveat": "元代赈灾受纸币与财政影响。"},
    "ming": {"hazards": ["水", "旱", "蝗", "疫"], "relief": ["预备仓", "社仓", "赈粟", "以工代赈"], "note": "预备仓、社仓；灾年赈粟、蠲免。", "caveat": "明代仓储备荒后期废弛。"},
    "qing": {"hazards": ["水", "旱", "蝗", "疫"], "relief": ["常平仓", "义仓", "社仓", "赈捐", "蠲免"], "note": "常平、义仓、社仓；赈捐与蠲免。", "caveat": "清代荒政规模大，但吏治影响执行。"},
    "republic": {"hazards": ["水", "旱", "蝗", "疫", "兵灾"], "relief": ["义赈", "华洋义赈", "银行", "政府赈济"], "note": "近代义赈、红十字会、银行；政局动荡。", "caveat": "民国赈灾受军阀与财政制约。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_DISASTER.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing = [m for m, d in MODULE_DISASTER.items() if not d.get("hazards") or not d.get("relief")]
    return {"modules": len(MODULE_DISASTER), "missing": missing, "ok": not missing}
