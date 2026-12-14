"""二十朝代监察/言路速览：御史、台谏、都察院、厂卫、监察院。"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_CENSOR: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"office": "王官、宗伯、司寇兼纠", "duty": "纠察违礼、弹劾失职", "method": "礼制与宗法约束；无独立监察机构", "risk": "触怒贵族则受谴", "note": "西周尚无后世御史台；纠察主要靠礼制与王权。", "caveat": "西周监察制度多由礼书推知，具体形态有争议。"},
    "spring_autumn": {"office": "诸侯国司寇、谏臣", "duty": "谏君、纠官", "method": "谏议、盟誓、乡校舆论", "risk": "谏而不听可去国", "note": "言路靠谏臣与舆论；无独立监察。", "caveat": "各国差异大。"},
    "warring_states": {"office": "国君近臣、御史", "duty": "纠察百官、掌文书", "method": "御史渐掌监察与文书", "risk": "法家重刑，言官亦危", "note": "御史开始具有监察色彩；各国不一。", "caveat": "战国御史职能尚在形成。"},
    "qin": {"office": "御史大夫、监御史", "duty": "监察郡县、纠劾百官", "method": "御史系统自上而下监督", "risk": "秦法严，失职连坐", "note": "御史大夫为副丞相，监御史监郡。", "caveat": "秦御史体系细节有争议。"},
    "western_han": {"office": "御史大夫、刺史", "duty": "监察州郡、纠劾公卿", "method": "刺史六条问事；御史台", "risk": "触犯权贵可下狱", "note": "刺史以六条监察地方；御史大夫掌副丞相。", "caveat": "汉代刺史职能前后变化大。"},
    "eastern_han": {"office": "御史台、司隶校尉", "duty": "监察京官与地方", "method": "御史、司隶、清议并用", "risk": "宦官外戚干政，言官危", "note": "清议与太学生议政；监察受政治斗争影响。", "caveat": "东汉监察与党争纠缠。"},
    "three_kingdoms": {"office": "御史台、校事", "duty": "纠察百官、刺探", "method": "御史与校事并行", "risk": "校事弄权，人人自危", "note": "各国设御史；魏吴有校事一类特务。", "caveat": "校事制度记载零散。"},
    "western_jin": {"office": "御史台、司隶", "duty": "纠劾百官", "method": "御史台弹劾；门阀干预", "risk": "门阀政治使监察软弱", "note": "监察受门阀影响；清议仍有作用。", "caveat": "西晋监察实际效果有限。"},
    "eastern_jin": {"office": "御史台", "duty": "纠劾百官", "method": "御史弹劾；士族干预", "risk": "弹劾权贵反遭报复", "note": "士族政治下监察多虚文。", "caveat": "东晋监察效果因门阀而异。"},
    "northern_southern": {"office": "御史台、侯官", "duty": "纠察、刺探", "method": "御史与特务并行", "risk": "北朝监察严酷，南朝多虚文", "note": "北朝御史较有实权；南朝监察软弱。", "caveat": "南北朝监察差异大。"},
    "sui": {"office": "御史台", "duty": "纠劾百官、巡察", "method": "御史巡察地方", "risk": "皇权直接干预", "note": "御史台整备，巡察地方。", "caveat": "隋代监察资料有限。"},
    "tang": {"office": "御史台（台院、殿院、察院）", "duty": "弹劾、巡察、谏议", "method": "三院分工；谏官封驳", "risk": "触怒权贵可贬谪", "note": "台谏制度成熟；御史可风闻奏事。", "caveat": "唐代台谏实际效力受皇权与党争影响。"},
    "five_dynasties": {"office": "御史台、军府", "duty": "纠察、弹劾", "method": "御史多承唐制；武人干预", "risk": "武人政治下言官危险", "note": "监察受军府压制。", "caveat": "五代监察记载零散。"},
    "northern_song": {"office": "御史台、谏院", "duty": "弹劾、谏议、封驳", "method": "台谏合一趋势；风闻言事", "risk": "党争中言官被贬", "note": "台谏发达；言官参与党争。", "caveat": "宋代台谏与党争关系复杂。"},
    "southern_song": {"office": "御史台、谏院", "duty": "弹劾、谏议", "method": "台谏；权相干预", "risk": "权相打击言官", "note": "台谏受权相控制；太学生议政。", "caveat": "南宋监察受权相政治影响大。"},
    "liao_jin_xia": {"office": "御史台/监察官", "duty": "纠察百官", "method": "御史与部族监督并行", "risk": "部族贵族干预", "note": "辽金西夏监察制度各不同。", "caveat": "多民族政权监察差异大。"},
    "yuan": {"office": "御史台、行御史台", "duty": "纠劾百官、巡察", "method": "御史台与行台；达鲁花赤监督", "risk": "民族等级影响执法", "note": "御史台体系较完整；实际受民族等级影响。", "caveat": "元代监察与民族政治交织。"},
    "ming": {"office": "都察院、六科给事中、厂卫", "duty": "弹劾、封驳、侦缉", "method": "科道言官；厂卫特务", "risk": "廷杖、下狱、厂卫迫害", "note": "言官敢谏；厂卫可绕过司法。", "caveat": "厂卫属非常态，不等于正式监察。"},
    "qing": {"office": "都察院、科道、军机处", "duty": "弹劾、封驳、巡察", "method": "科道言官；皇权严密控制", "risk": "文字狱、革职流放", "note": "科道仍有言责；皇权压制言路。", "caveat": "清代言路受皇权与满汉关系影响。"},
    "republic": {"office": "监察院、检察院", "duty": "弹劾、纠举、审计", "method": "近代监察与检察制度", "risk": "政局动荡，监察难独立", "note": "监察院与检察厅建立；实际受政治干预。", "caveat": "民国监察制度与政治现实差距大。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_CENSOR.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing = [m for m, d in MODULE_CENSOR.items() if not d.get("office") or not d.get("method")]
    return {"modules": len(MODULE_CENSOR), "missing": missing, "ok": not missing}
