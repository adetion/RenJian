"""二十朝代学校/书院速览：官学、私学、书院、学堂与课业。"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_SCHOOL: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"label": "官学：辟雍、庠序", "institution": "辟雍、泮宫、乡庠", "curriculum": ["礼", "乐", "射", "御", "书", "数"], "note": "学在官府，贵族子弟入学；庶人受教有限。", "caveat": "西周学校制度多由礼书推知，具体形态有争议。"},
    "spring_autumn": {"label": "官学衰、私学兴、乡校", "institution": "乡校、私学", "curriculum": ["诗", "书", "礼", "乐"], "note": "孔子开私学，士人游学；乡校议政。", "caveat": "私学规模与教学内容差异大。"},
    "warring_states": {"label": "私学、稷下学宫", "institution": "稷下学宫、各国学宫、私学", "curriculum": ["经世", "兵法", "律令", "百家"], "note": "百家争鸣，养士与游学盛行。", "caveat": "稷下学宫制度细节有争议。"},
    "qin": {"label": "学室、以吏为师", "institution": "学室、官府", "curriculum": ["律令", "文书", "法令"], "note": "以法为教、以吏为师；私学受禁。", "caveat": "秦的教育政策与基层实践有差异。"},
    "western_han": {"label": "太学、郡国学", "institution": "太学、郡国学校", "curriculum": ["五经", "经学", "策问"], "note": "博士弟子经学入仕；太学兴于武帝。", "caveat": "汉太学规模与课程前后变化大。"},
    "eastern_han": {"label": "太学、私学、家学", "institution": "太学、精舍、家学", "curriculum": ["五经", "经学", "小学"], "note": "太学生议政；经学世家与私学兴盛。", "caveat": "东汉太学与清议关系复杂。"},
    "three_kingdoms": {"label": "太学、军学、家学", "institution": "太学、学官、家学", "curriculum": ["经学", "兵法", "律令"], "note": "战乱中官学断续；家学与军学重要。", "caveat": "三国教育材料零散。"},
    "western_jin": {"label": "国子学、太学", "institution": "国子学、太学", "curriculum": ["经学", "玄学", "礼学"], "note": "门阀子弟入国子学；太学渐衰。", "caveat": "国子学与太学的等级差异明显。"},
    "eastern_jin": {"label": "国子学、家学、佛寺", "institution": "国子学、家学、佛寺", "curriculum": ["经学", "玄学", "佛学"], "note": "士族家学、佛寺讲经；官学不昌。", "caveat": "东晋官学兴废不定。"},
    "northern_southern": {"label": "国子学、寺院、私学", "institution": "国子学、郡学、寺院", "curriculum": ["经学", "佛学", "礼学"], "note": "北朝官学较盛；南朝家学、佛学发达。", "caveat": "南北教育差异大。"},
    "sui": {"label": "国子监、州县学", "institution": "国子监、州县学", "curriculum": ["五经", "策问"], "note": "官学整备，科举初兴。", "caveat": "隋代学校规模与科举关系有争议。"},
    "tang": {"label": "国子监、州县学、私学", "institution": "国子监、弘文馆、州县学、私学", "curriculum": ["五经", "诗赋", "策问", "律学", "算学"], "note": "官学与科举衔接；私学、寺院教育并行。", "caveat": "唐代官学等级森严，入学资格受门第影响。"},
    "five_dynasties": {"label": "官学废弛、私学、书院雏形", "institution": "私学、寺院、书院雏形", "curriculum": ["经学", "诗赋"], "note": "战乱中官学衰；私学与书院萌芽。", "caveat": "五代教育记载零散。"},
    "northern_song": {"label": "书院、州县学、太学", "institution": "书院、州县学、太学、国子监", "curriculum": ["五经", "策论", "诗赋", "理学"], "note": "书院大兴，科举与学校衔接；理学兴起。", "caveat": "书院官学化程度因时因地而异。"},
    "southern_song": {"label": "书院、太学、理学", "institution": "书院、太学、州县学", "curriculum": ["四书", "五经", "理学", "策论"], "note": "朱熹等讲学；书院成为理学重镇。", "caveat": "南宋书院与政治斗争关系密切。"},
    "liao_jin_xia": {"label": "国子学、蕃学、书院", "institution": "国子学、蕃学、书院", "curriculum": ["经学", "国语", "骑射"], "note": "多民族教育并存；金代科举与学校。", "caveat": "辽金西夏教育制度差异大。"},
    "yuan": {"label": "国子学、书院、社学", "institution": "国子学、书院、社学", "curriculum": ["经学", "蒙古文", "回回文"], "note": "多元教育；书院继续发展。", "caveat": "元代教育与民族等级交织。"},
    "ming": {"label": "国子监、书院、社学", "institution": "国子监、府州县学、书院、社学", "curriculum": ["四书五经", "八股文", "律令"], "note": "科举正途；书院讲学与议政。", "caveat": "明代书院兴废与党争相关。"},
    "qing": {"label": "国子监、书院、学堂", "institution": "国子监、府州县学、书院、新式学堂", "curriculum": ["四书五经", "八股文", "西学", "法政"], "note": "科举与学校并行；1905 后新式学堂。", "caveat": "清末教育转型剧烈，地区差异大。"},
    "republic": {"label": "学堂、大学、师范", "institution": "小学、中学、大学、师范学校", "curriculum": ["国文", "历史", "地理", "法政", "科学"], "note": "近代学制建立；新学与留学。", "caveat": "民国教育城乡与地区差距极大。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_SCHOOL.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing = [m for m, d in MODULE_SCHOOL.items() if not d.get("institution") or not d.get("curriculum")]
    return {"modules": len(MODULE_SCHOOL), "missing": missing, "ok": not missing}
