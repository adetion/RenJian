"""二十朝代边事/战事速览：敌人、关防、兵事形态。

不虚构具体战役与真实人物；只写该时代常见的边事类型与军防形态。
"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_BATTLE: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"enemies": ["犬戎", "淮夷", "荆楚"], "defense": "王师、诸侯师旅、车战", "note": "王师与诸侯会伐；车战为主。", "caveat": "西周战事细节多由金文与《诗经》推知。"},
    "spring_autumn": {"enemies": ["戎狄", "邻国"], "defense": "车战、会盟、城池", "note": "霸主会盟与征伐；车战为主。", "caveat": "各国战事差异大。"},
    "warring_states": {"enemies": ["匈奴", "邻国"], "defense": "步骑、弩兵、长城雏形", "note": "大规模征兵、军功爵；合纵连横。", "caveat": "战事规模与记载有夸张。"},
    "qin": {"enemies": ["匈奴", "百越"], "defense": "长城、驰道、郡县兵", "note": "北击匈奴、南征百越；军功爵。", "caveat": "秦军战役细节多由文献与考古推知。"},
    "western_han": {"enemies": ["匈奴", "羌", "南越"], "defense": "骑兵、长城、屯田", "note": "和亲与反击；河西、西域。", "caveat": "汉匈战争记载丰富但双方数字多夸大。"},
    "eastern_han": {"enemies": ["羌", "匈奴", "鲜卑"], "defense": "边郡、屯田、募兵", "note": "羌患长期；西域反复。", "caveat": "东汉边事记载分散。"},
    "three_kingdoms": {"enemies": ["魏蜀吴互攻"], "defense": "江防、关隘、军镇", "note": "对峙与北伐；水军重要。", "caveat": "三国战事多由后世史书整理。"},
    "western_jin": {"enemies": ["内迁胡族", "边患"], "defense": "军镇、边郡", "note": "八王之乱后边防崩坏。", "caveat": "西晋边事与宗室政治纠缠。"},
    "eastern_jin": {"enemies": ["北方胡族政权"], "defense": "江防、淮防、北府兵", "note": "北伐与淝水之战；江淮防线。", "caveat": "东晋战事与门阀政治相关。"},
    "northern_southern": {"enemies": ["柔然", "突厥", "南北政权"], "defense": "边镇、江防、水军", "note": "南北互攻；边镇与江防。", "caveat": "南北朝战事差异极大。"},
    "sui": {"enemies": ["突厥", "高句丽", "吐谷浑"], "defense": "府兵、长城、运河", "note": "征高句丽消耗巨大；突厥边患。", "caveat": "隋征高句丽损失数字有争议。"},
    "tang": {"enemies": ["突厥", "吐蕃", "契丹", "南诏"], "defense": "府兵/募兵、节度使、都护府", "note": "安西/北庭、节度使；安史之乱后藩镇。", "caveat": "唐代战事记载丰富，数字需谨慎。"},
    "five_dynasties": {"enemies": ["契丹", "党项", "十国"], "defense": "牙兵、禁军、军镇", "note": "政权更替靠军事；边事频繁。", "caveat": "五代战事记载零散。"},
    "northern_song": {"enemies": ["辽", "西夏", "吐蕃"], "defense": "禁军、堡寨、榷场", "note": "防御为主；澶渊之盟、岁币。", "caveat": "宋代战事与和议交替。"},
    "southern_song": {"enemies": ["金", "蒙古"], "defense": "屯驻大军、江防、海防", "note": "抗金、抗蒙；襄樊、崖山。", "caveat": "南宋战事与权相政治相关。"},
    "liao_jin_xia": {"enemies": ["宋", "草原各部"], "defense": "部族军、猛安谋克、军司", "note": "辽金西夏互攻与对宋战争。", "caveat": "多民族政权战事差异大。"},
    "yuan": {"enemies": ["西北诸王", "日本", "东南亚"], "defense": "怯薛、探马赤、站赤", "note": "欧亚征战；征日本受挫。", "caveat": "元代战事记载多语种，细节有争议。"},
    "ming": {"enemies": ["北元", "倭寇", "辽东"], "defense": "九边、卫所、海防", "note": "北边、海防；土木堡、倭寇。", "caveat": "明代战事记载丰富，数字需辨析。"},
    "qing": {"enemies": ["准噶尔", "三藩", "列强"], "defense": "八旗、绿营、卡伦、海防", "note": "平定准噶尔、三藩；近代列强。", "caveat": "清代战事记载丰富，立场差异大。"},
    "republic": {"enemies": ["军阀", "日本", "列强"], "defense": "新军、国民革命军、近代工事", "note": "军阀混战、抗日战争。", "caveat": "民国战事派系复杂。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_BATTLE.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing = [m for m, d in MODULE_BATTLE.items() if not d.get("enemies")]
    return {"modules": len(MODULE_BATTLE), "missing": missing, "ok": not missing}
