"""二十朝代选官/科举速览。

不是每个朝代都有“科举”：西周世卿、汉察举、魏晋九品中正、唐科举、
明清八股、民国文官考试。游戏内统一成“应举/干谒”动作，但名目与功名不同。
"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_EXAM: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"label": "世卿世禄、乡里举荐", "labelEn": "hereditary office and local recommendation", "method": "世官为主，士由乡里举荐；无科举。", "methodEn": "Hereditary office dominated; local recommendation for shi; no examinations.", "degrees": ["士", "大夫", "卿"], "subjects": ["礼、乐、射、御、书、数"], "note": "出身与宗法决定仕途；‘学在官府’。", "caveat": "西周选官细节多由礼书推知，具体制度有争议。"},
    "spring_autumn": {"label": "世卿、荐举、游仕", "labelEn": "hereditary office, recommendation, wandering service", "method": "世卿仍盛；士人可游说诸侯、入卿大夫之门。", "methodEn": "Hereditary office persisted; shi could travel and serve rulers.", "degrees": ["士", "大夫", "卿"], "subjects": ["礼、乐、射、御、书、数", "政事"], "note": "私学兴起，才学渐受重视。", "caveat": "各国选官差异大，不能一概而论。"},
    "warring_states": {"label": "军功爵、养士、荐举", "labelEn": "military ranks, patronage, recommendation", "method": "军功授爵；各国养士、荐举；官僚由君主任免。", "methodEn": "Military merit, patronage and recommendation; rulers appointed officials.", "degrees": ["士", "大夫", "将军"], "subjects": ["兵法", "律令", "纵横"], "note": "世卿衰落，军功与实用才能上升。", "caveat": "商鞅军功爵细节有争议，不能套用于所有列国。"},
    "qin": {"label": "军功爵、吏道", "labelEn": "military ranks and clerk route", "method": "军功爵二十等；通法者可为吏；以吏为师。", "methodEn": "Twenty military ranks; those versed in law could become clerks.", "degrees": ["公士", "上造", "大夫"], "subjects": ["律令", "军功"], "note": "无科举；文法吏与军功是主要上升通道。", "caveat": "秦爵位与实际职权关系复杂，不能简单等同官品。"},
    "western_han": {"label": "察举、征辟、太学", "labelEn": "recommendation, summons, Imperial Academy", "method": "察举孝廉、茂才；征辟；博士弟子经学入仕。", "methodEn": "Recommendation for filial piety and talent; summons; Academy students entered office.", "degrees": ["孝廉", "茂才", "郎官"], "subjects": ["经学", "策问"], "note": "乡评与经学并重；举主与被举者有恩义。", "caveat": "察举后期被门阀把持，执行差异大。"},
    "eastern_han": {"label": "察举、征辟、太学", "labelEn": "recommendation, summons, Imperial Academy", "method": "察举、征辟；太学生、经学世家兴起；清议影响乡评。", "methodEn": "Recommendation and summons; Academy and classical families; local opinion mattered.", "degrees": ["孝廉", "茂才", "郎官"], "subjects": ["经学", "策问"], "note": "门生故吏网络重要；后期察举腐败。", "caveat": "清议与实际选官关系复杂。"},
    "three_kingdoms": {"label": "九品中正、军功、征辟", "labelEn": "nine-rank system, military merit, summons", "method": "九品中正制创立；军功与军府辟召并行。", "methodEn": "Nine-rank system began; military merit and military patronage continued.", "degrees": ["中正品", "军吏", "将军"], "subjects": ["经学", "军功"], "note": "门第渐重；各国执行不同。", "caveat": "九品中正制在三国尚在形成期，不能与两晋完全等同。"},
    "western_jin": {"label": "九品中正、门阀", "labelEn": "nine-rank system and aristocratic houses", "method": "九品中正定品；门第决定仕途；寒门难进。", "methodEn": "Nine-rank grading; family status determined office; commoners struggled.", "degrees": ["中正品", "郎官", "太守"], "subjects": ["经学", "清谈"], "note": "上品无寒门，下品无势族。", "caveat": "九品中正制并非完全按门第，具体执行有差异。"},
    "eastern_jin": {"label": "九品中正、门阀", "labelEn": "nine-rank system and aristocratic houses", "method": "门阀垄断清要官；寒人渐掌机要。", "methodEn": "Elite houses monopolized prestigious offices; lesser men gained clerical power.", "degrees": ["中正品", "郎官", "太守"], "subjects": ["经学", "清谈"], "note": "侨姓、吴姓、士庶之别影响仕途。", "caveat": "门阀政治在各地区、各时期强弱不同。"},
    "northern_southern": {"label": "九品中正、军功、荐举", "labelEn": "nine-rank, military merit, recommendation", "method": "南朝门阀；北朝渐重军功、考试与荐举。", "methodEn": "Southern elite houses; northern military merit, examinations and recommendation grew.", "degrees": ["中正品", "军吏", "太守"], "subjects": ["经学", "军功"], "note": "北朝制度改革为隋唐科举准备条件。", "caveat": "南北朝选官差异极大，不能统一描述。"},
    "sui": {"label": "科举萌芽、察举", "labelEn": "incipient examinations and recommendation", "method": "隋代始设科举，具体时间有争议；察举、荐举仍存。", "methodEn": "Examinations began under Sui (date disputed); recommendation continued.", "degrees": ["秀才", "明经", "进士"], "subjects": ["经学", "策问"], "note": "科举尚在形成期，录取规模小。", "caveat": "科举制起于隋文帝还是隋炀帝，学界有争议。"},
    "tang": {"label": "科举（进士、明经）", "labelEn": "examinations: jinshi and mingjing", "method": "进士、明经等科；行卷、公荐仍有影响；门荫并行。", "methodEn": "Jinshi and mingjing; presentation of works and patronage still mattered; hereditary privilege continued.", "degrees": ["明经", "进士", "状元"], "subjects": ["经义", "诗赋", "策问"], "note": "科举打破门阀垄断，但请托、行卷仍常见。", "caveat": "唐代科举录取少，门荫与荐举仍占重要地位。"},
    "five_dynasties": {"label": "科举断续、军功、幕职", "labelEn": "intermittent examinations, military merit, patronage", "method": "战乱中科举断续；军功、幕职、荐举重要。", "methodEn": "Examinations were intermittent; military merit and staff appointments mattered.", "degrees": ["明经", "进士", "幕职"], "subjects": ["经义", "策问"], "note": "武人政治下，文官仕途不稳定。", "caveat": "五代科举规模小、记录不全。"},
    "northern_song": {"label": "科举（进士、明经、制科）", "labelEn": "examinations: jinshi, mingjing, special exams", "method": "殿试、糊名、誊录；进士科最重；恩荫、学校并行。", "methodEn": "Palace exams,匿名 and copying; jinshi most prestigious; hereditary privilege and schools continued.", "degrees": ["秀才", "举人", "进士"], "subjects": ["经义", "策论", "诗赋"], "note": "重文抑武，科举取士规模扩大。", "caveat": "宋代科举程序复杂，不同科目、不同时期差异大。"},
    "southern_song": {"label": "科举、太学", "labelEn": "examinations and Imperial Academy", "method": "科举、太学；理学影响经义；权相干预。", "methodEn": "Examinations and Academy; Neo-Confucianism shaped classics; powerful ministers intervened.", "degrees": ["秀才", "举人", "进士"], "subjects": ["经义", "策论", "诗赋"], "note": "科举竞争激烈；太学生可议政。", "caveat": "南宋科举与政治斗争关系密切，不能只看考试。"},
    "liao_jin_xia": {"label": "世选、科举、部族", "labelEn": "hereditary selection, examinations, tribal offices", "method": "辽金世选与科举并行；西夏蕃汉官；部族贵族重要。", "methodEn": "Liao/Jin hereditary selection alongside exams; Xia dual offices; tribal elites mattered.", "degrees": ["部族官", "进士", "汉官"], "subjects": ["经义", "策问", "国语骑射"], "note": "多民族政权，选官按族群与地域分途。", "caveat": "辽金西夏选官制度差异大，不能合并叙述。"},
    "yuan": {"label": "怯薛、荐举、科举", "labelEn": "imperial guard, recommendation, examinations", "method": "怯薛入仕、荐举、科举（1315 后）；民族等级影响。", "methodEn": "Imperial guard, recommendation and exams after 1315; ethnic hierarchy mattered.", "degrees": ["儒吏", "进士", "怯薛官"], "subjects": ["经义", "策问"], "note": "科举时停时行，规模有限。", "caveat": "元代科举录取少，四等人制影响仕途。"},
    "ming": {"label": "科举（童试、乡试、会试、殿试）", "labelEn": "examinations: county, provincial, metropolitan, palace", "method": "八股取士；学校、监生；捐纳渐起。", "methodEn": "Eight-legged essays; schools and监生; sale of offices grew.", "degrees": ["秀才", "举人", "进士"], "subjects": ["四书五经", "八股文", "策论"], "note": "科举是正途，但荐举、捐纳、荫叙并行。", "caveat": "八股取士非明代独有，清承之；具体考试程序有差异。"},
    "qing": {"label": "科举、捐纳、荫叙", "labelEn": "examinations, office purchase, hereditary privilege", "method": "科举正途；捐纳、荫叙、八旗子弟并进。", "methodEn": "Exams were the orthodox route; purchase, hereditary privilege and banner status mattered.", "degrees": ["童生", "秀才", "举人", "进士"], "subjects": ["四书五经", "八股文", "策论"], "note": "满汉、旗民差异影响仕途；1905 废科举。", "caveat": "清代科举与捐纳、荫叙长期并存，不能只看正途。"},
    "republic": {"label": "学堂、文官考试", "labelEn": "modern schools and civil service exams", "method": "1905 废科举；学堂、留学、文官考试；政党与军队影响。", "methodEn": "Examinations abolished in 1905; schools, study abroad and civil service exams; parties and armies mattered.", "degrees": ["学堂毕业", "文官考试", "荐任"], "subjects": ["新学", "法政", "国文"], "note": "近代文官制度建立，但政局动荡。", "caveat": "民国文官考试制度与实际任官差异很大。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_EXAM.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing: List[str] = []
    for mid, data in MODULE_EXAM.items():
        if not data.get("degrees") or not data.get("method"):
            missing.append(mid)
    return {"modules": len(MODULE_EXAM), "missing": missing, "ok": not missing}
