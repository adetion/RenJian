"""二十朝代商路/贸易速览：商队、舟运、边市、海贸。"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_TRADE: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"routes": ["王畿—诸侯", "渭水舟运"], "goods": ["青铜", "丝", "贝", "粟"], "note": "以车马、舟楫贩运；王畿与诸侯间贡赐兼贸易。", "caveat": "西周转运规模有限，商贾地位不高。"},
    "spring_autumn": {"routes": ["诸侯会盟道", "河济舟运"], "goods": ["盐", "铁", "布", "马"], "note": "会盟与聘问带动商路；盐铁贸易渐盛。", "caveat": "各国关卡与关税不一。"},
    "warring_states": {"routes": ["秦—赵—燕", "齐—楚", "巴蜀—关中"], "goods": ["铁", "盐", "马", "布"], "note": "大城市与关市贸易；商贾、高利贷活跃。", "caveat": "战国商路受战争影响大。"},
    "qin": {"routes": ["驰道", "直道", "巴蜀—关中"], "goods": ["粮", "铁", "盐", "漆"], "note": "驰道、直道连通天下；关市与官营。", "caveat": "秦统一商路但抑商政策并存。"},
    "western_han": {"routes": ["丝路", "漕渠", "蜀—关中"], "goods": ["丝", "漆", "铁", "马"], "note": "张骞通西域；盐铁官营、均输平准。", "caveat": "丝路贸易规模因时期而异。"},
    "eastern_han": {"routes": ["丝路", "海上交通", "漕运"], "goods": ["丝", "漆", "纸", "香药"], "note": "丝路仍通；海上交通初兴。", "caveat": "东汉西域三绝三通，商路断续。"},
    "three_kingdoms": {"routes": ["江防商路", "蜀—吴", "海路"], "goods": ["锦", "盐", "铁", "马"], "note": "战乱中商路受限；蜀锦、吴盐为大宗。", "caveat": "三国商路记载零散。"},
    "western_jin": {"routes": ["南北商路", "丝路"], "goods": ["丝", "布", "马", "盐"], "note": "门阀庄园自给，商路以奢侈品为主。", "caveat": "西晋商业受门阀经济影响。"},
    "eastern_jin": {"routes": ["江左—岭南", "海上交通"], "goods": ["丝", "瓷", "香药", "纸"], "note": "江南开发；海上贸易渐兴。", "caveat": "东晋商路多士族与寺院参与。"},
    "northern_southern": {"routes": ["南北互市", "丝路", "海上"], "goods": ["丝", "瓷", "马", "香药"], "note": "南北互市与丝路、海路并行。", "caveat": "南北朝商路受对峙影响。"},
    "sui": {"routes": ["大运河", "丝路"], "goods": ["粮", "丝", "瓷", "盐"], "note": "大运河贯通南北；洛阳、长安为枢纽。", "caveat": "隋运河以漕运为主，民间贸易次之。"},
    "tang": {"routes": ["丝路", "大运河", "海上丝路"], "goods": ["丝", "瓷", "茶", "香药"], "note": "丝路鼎盛；扬州、广州、长安为枢纽。", "caveat": "唐代商路受安史之乱影响。"},
    "five_dynasties": {"routes": ["南北商路", "海路"], "goods": ["茶", "瓷", "丝", "马"], "note": "南方相对安定；茶马、海贸渐兴。", "caveat": "五代商路受割据影响。"},
    "northern_song": {"routes": ["运河", "榷场", "海贸"], "goods": ["茶", "瓷", "丝", "香药"], "note": "榷场与市舶；商税发达。", "caveat": "榷场时开时闭。"},
    "southern_song": {"routes": ["海上丝路", "运河"], "goods": ["瓷", "茶", "丝", "香药"], "note": "泉州、广州、明州；市舶收入重要。", "caveat": "南宋海贸繁荣但受战局影响。"},
    "liao_jin_xia": {"routes": ["草原丝路", "榷场"], "goods": ["马", "皮毛", "茶", "盐"], "note": "草原商路与榷场；多民族贸易。", "caveat": "辽金西夏商路差异大。"},
    "yuan": {"routes": ["欧亚陆路", "海路", "站赤"], "goods": ["丝", "瓷", "茶", "香料"], "note": "欧亚贸易网络；泉州、大都为枢纽。", "caveat": "元代商路受纸币与政治影响。"},
    "ming": {"routes": ["大运河", "海上丝路", "朝贡"], "goods": ["瓷", "丝", "茶", "棉布"], "note": "朝贡贸易与海禁并行；运河商路繁荣。", "caveat": "明代海禁时紧时松。"},
    "qing": {"routes": ["运河", "海路", "恰克图"], "goods": ["茶", "瓷", "棉布", "皮毛"], "note": "运河、海路、恰克图对俄贸易；海关。", "caveat": "清代海贸受闭关政策影响。"},
    "republic": {"routes": ["铁路", "轮船", "通商口岸"], "goods": ["棉纱", "茶叶", "矿产", "洋货"], "note": "铁路、轮船、通商口岸；近代商会。", "caveat": "民国商路受军阀与列强影响。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_TRADE.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing = [m for m, d in MODULE_TRADE.items() if not d.get("routes") or not d.get("goods")]
    return {"modules": len(MODULE_TRADE), "missing": missing, "ok": not missing}
