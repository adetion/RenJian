"""二十朝代水运/船帮速览：内河、漕运、海舶、水军。"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_SHIPPING: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"vessels": ["舟楫", "木筏"], "routes": ["渭水", "黄河津渡"], "cargo": ["粟", "帛", "青铜"], "note": "舟楫用于贡赋、军运；水运规模有限。", "caveat": "西周水运记载有限。"},
    "spring_autumn": {"vessels": ["舟师", "漕船"], "routes": ["河济", "江淮"], "cargo": ["粟", "盐", "木"], "note": "诸侯舟师与河运；会盟、军运多用舟。", "caveat": "各国水运能力差异大。"},
    "warring_states": {"vessels": ["漕船", "战船"], "routes": ["鸿沟", "江汉"], "cargo": ["粟", "铁", "盐"], "note": "河渠与舟师；水运支撑大军与都邑。", "caveat": "战国水运与水利工程密切相关。"},
    "qin": {"vessels": ["漕船", "楼船"], "routes": ["驰道水陆", "灵渠"], "cargo": ["粮", "铁", "盐"], "note": "灵渠通岭南；漕运供军。", "caveat": "秦水运以军需为主。"},
    "western_han": {"vessels": ["漕船", "楼船"], "routes": ["漕渠", "长江"], "cargo": ["粮", "丝", "盐"], "note": "漕渠、楼船；水军与漕运并重。", "caveat": "汉代漕运成本与规模因时期而异。"},
    "eastern_han": {"vessels": ["漕船", "海船"], "routes": ["漕运", "海上交通"], "cargo": ["粮", "丝", "香药"], "note": "漕运与海上交通初兴。", "caveat": "东汉海路记载零散。"},
    "three_kingdoms": {"vessels": ["楼船", "蒙冲", "斗舰"], "routes": ["长江", "江防"], "cargo": ["军粮", "锦", "盐"], "note": "水军与江防为核心；造船技术发展。", "caveat": "三国水军规模与造船细节有争议。"},
    "western_jin": {"vessels": ["漕船", "舟师"], "routes": ["黄河", "长江"], "cargo": ["粮", "布", "盐"], "note": "水运承前；门阀庄园自给影响商运。", "caveat": "西晋水运受战乱影响。"},
    "eastern_jin": {"vessels": ["江船", "海船"], "routes": ["长江", "海路"], "cargo": ["粮", "瓷", "香药"], "note": "江南水运与海贸渐兴。", "caveat": "东晋水运多服务于士族与官府。"},
    "northern_southern": {"vessels": ["漕船", "海船", "战船"], "routes": ["南北水路", "海路"], "cargo": ["粮", "瓷", "马"], "note": "南北水运与海路；水军重要。", "caveat": "南北朝水运差异大。"},
    "sui": {"vessels": ["漕船", "龙舟"], "routes": ["大运河", "长江"], "cargo": ["粮", "丝", "盐"], "note": "大运河贯通；漕运与巡幸。", "caveat": "隋运河以漕运为主，民力消耗大。"},
    "tang": {"vessels": ["漕船", "海舶", "福船雏形"], "routes": ["大运河", "海上丝路"], "cargo": ["粮", "丝", "瓷", "香药"], "note": "漕运与海贸并盛；扬州、广州为枢纽。", "caveat": "唐代海贸受安史之乱影响。"},
    "five_dynasties": {"vessels": ["海船", "漕船"], "routes": ["海路", "运河"], "cargo": ["茶", "瓷", "香药"], "note": "南方海贸渐兴；运河断续。", "caveat": "五代水运记载零散。"},
    "northern_song": {"vessels": ["漕船", "海舶"], "routes": ["运河", "市舶"], "cargo": ["粮", "瓷", "茶", "香药"], "note": "运河漕运与市舶；造船、指南针。", "caveat": "宋代漕运与海贸制度复杂。"},
    "southern_song": {"vessels": ["海舶", "战船"], "routes": ["海上丝路", "江防"], "cargo": ["瓷", "茶", "丝", "香药"], "note": "海贸繁荣；水军江防。", "caveat": "南宋海贸受战局影响。"},
    "liao_jin_xia": {"vessels": ["河船", "海船"], "routes": ["河运", "海路"], "cargo": ["马", "皮毛", "粮"], "note": "河运与海路；多民族贸易。", "caveat": "辽金西夏水运差异大。"},
    "yuan": {"vessels": ["海船", "漕船"], "routes": ["海运漕粮", "运河", "海路"], "cargo": ["粮", "瓷", "丝", "香料"], "note": "海运漕粮、泉州海贸；站赤与船运。", "caveat": "元代海运规模大但风险高。"},
    "ming": {"vessels": ["宝船", "漕船", "福船"], "routes": ["大运河", "海上丝路"], "cargo": ["粮", "瓷", "丝", "茶"], "note": "郑和下西洋；运河漕运；海禁反复。", "caveat": "宝船尺度与郑和航线有争议。"},
    "qing": {"vessels": ["沙船", "漕船", "海船"], "routes": ["漕运", "海路", "海关"], "cargo": ["粮", "茶", "瓷", "棉布"], "note": "漕运、沙船、海关；后期轮船。", "caveat": "清代海贸受闭关政策影响。"},
    "republic": {"vessels": ["轮船", "帆船"], "routes": ["长江", "沿海", "远洋"], "cargo": ["棉纱", "茶叶", "矿产", "洋货"], "note": "轮船、海关、通商口岸；近代航运。", "caveat": "民国航运受列强与战乱影响。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_SHIPPING.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing = [m for m, d in MODULE_SHIPPING.items() if not d.get("vessels") or not d.get("routes")]
    return {"modules": len(MODULE_SHIPPING), "missing": missing, "ok": not missing}
