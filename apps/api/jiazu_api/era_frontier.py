"""二十朝代边塞/关卡速览：关隘、边防、边市、威胁。"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_FRONTIER: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"label": "王畿边鄙、诸侯封疆", "threat": "犬戎、淮夷、荆楚", "trade": "边鄙互市有限", "note": "以封建藩屏为主；关隘多为封疆、津渡。", "caveat": "西周边塞形态与后世长城不同。"},
    "spring_autumn": {"label": "诸侯关塞、津渡", "threat": "戎狄、邻国", "trade": "盟会与边市", "note": "关塞随诸侯疆界而设；以车战、津渡为要。", "caveat": "各国关塞制度不一。"},
    "warring_states": {"label": "关塞、长城雏形", "threat": "匈奴、邻国", "trade": "关市", "note": "各国筑长城、设关塞；关市与军防并行。", "caveat": "战国长城与秦长城有区别。"},
    "qin": {"label": "长城、驰道、关隘", "threat": "匈奴、百越", "trade": "关市受限", "note": "北筑长城、南征百越；驰道连通边疆。", "caveat": "秦长城多利用旧长城，非全新建。"},
    "western_han": {"label": "长城、河西四郡、西域都护", "threat": "匈奴、羌", "trade": "丝路、关市", "note": "河西走廊与西域都护；烽燧、屯田。", "caveat": "汉长城与烽燧体系因地区而异。"},
    "eastern_han": {"label": "边郡、西域、羌塞", "threat": "羌、匈奴、鲜卑", "trade": "丝路、边市", "note": "西域反复；羌患长期；边郡屯田。", "caveat": "东汉边防收缩，西域三绝三通。"},
    "three_kingdoms": {"label": "江防、关隘、军镇", "threat": "魏蜀吴对峙", "trade": "互市有限", "note": "江防、栈道、关隘为核心；水军重要。", "caveat": "三国边防以对峙为主，非草原边防。"},
    "western_jin": {"label": "边郡、关塞、军镇", "threat": "内迁胡族、边患", "trade": "边市", "note": "边郡与军镇；八王之乱后边防崩坏。", "caveat": "西晋边防与宗室政治纠缠。"},
    "eastern_jin": {"label": "江防、淮防、北伐", "threat": "北方胡族政权", "trade": "南北互市有限", "note": "江防、淮防为要；北伐与侨置。", "caveat": "东晋边防以江淮为主。"},
    "northern_southern": {"label": "南北边镇、关塞、互市", "threat": "柔然、突厥、南朝", "trade": "南北互市、边市", "note": "北朝边镇与南朝江防；互市与战争并行。", "caveat": "南北朝边防差异极大。"},
    "sui": {"label": "长城、边郡、运河关津", "threat": "突厥、高句丽、吐谷浑", "trade": "边市", "note": "修长城、设边郡；运河关津控制粮运。", "caveat": "隋长城规模与作用有争议。"},
    "tang": {"label": "节度使、都护府、关津", "threat": "突厥、吐蕃、契丹、南诏", "trade": "丝路、边市、市舶", "note": "安西/北庭都护府、节度使；关津与驿路。", "caveat": "唐代边防前后变化大，节度使坐大。"},
    "five_dynasties": {"label": "军镇、关塞、边市", "threat": "契丹、党项、十国", "trade": "边市", "note": "军镇与关塞；政权更替频繁。", "caveat": "五代边防空虚、记载零散。"},
    "northern_song": {"label": "边镇、堡寨、榷场", "threat": "辽、西夏、吐蕃", "trade": "榷场、边市", "note": "堡寨、禁军；榷场贸易与岁币并行。", "caveat": "宋代边防以防御为主，榷场时开时闭。"},
    "southern_song": {"label": "江防、海防、关隘", "threat": "金、蒙古", "trade": "市舶、海贸", "note": "江防、海防；市舶收入重要。", "caveat": "南宋边防重心从淮到江、再到海。"},
    "liao_jin_xia": {"label": "部族边地、关塞、榷场", "threat": "宋、草原各部", "trade": "榷场、边市", "note": "部族军与边地；榷场贸易。", "caveat": "辽金西夏边制差异大。"},
    "yuan": {"label": "站赤、边镇、海防", "threat": "西北诸王、日本、东南亚", "trade": "欧亚陆海贸易", "note": "站赤保障调动；边镇与海防。", "caveat": "元代边疆形态与中原王朝不同。"},
    "ming": {"label": "九边、卫所、海防", "threat": "北元、倭寇、辽东", "trade": "朝贡、海禁、互市", "note": "九边重镇、卫所；海防与倭寇。", "caveat": "明代海禁与朝贡贸易时紧时松。"},
    "qing": {"label": "八旗驻防、卡伦、海防", "threat": "准噶尔、三藩、列强", "trade": "边市、海关", "note": "卡伦、驻防将军；后期海防与条约口岸。", "caveat": "清代边疆治理因地区而异。"},
    "republic": {"label": "边防、海关、铁路", "threat": "列强、军阀", "trade": "通商口岸、海关", "note": "近代边防与海关；铁路、电报。", "caveat": "民国边防受军阀与列强影响。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_FRONTIER.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing = [m for m, d in MODULE_FRONTIER.items() if not d.get("label")]
    return {"modules": len(MODULE_FRONTIER), "missing": missing, "ok": not missing}
