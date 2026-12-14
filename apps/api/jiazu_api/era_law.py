"""二十朝代律法与刑狱速览。

只写制度轮廓与当时人可感知的诉讼方式；具体条文/刑罚轻重因地区、
身份与时代而变化，有争议处进入 caveat。
"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_LAW: Dict[str, Dict[str, str]] = {
    "western_zhou": {"court": "王畿/诸侯国宗庙与司徒、司寇", "courtEn": "royal and ducal courts,司徒/司寇", "code": "礼刑并用，宗法断案", "codeEn": "rites and punishments; clan law", "trial": "乡里长老、宗族长者先调处；重案上于国君。", "trialEn": "Elders and clan heads mediated first; grave cases went to the ruler.", "note": "刑不上大夫、礼不下庶人；刑罚以肉刑为主。"},
    "spring_autumn": {"court": "诸侯国司寇、县邑", "courtEn": "ducal courts and county towns", "code": "成文法公布（刑书/刑鼎）", "codeEn": "published penal codes", "trial": "盟誓、乡校舆论与成文法并行。", "trialEn": "Oaths, local opinion and written law coexisted.", "note": "礼法开始分离；贵族仍有司法特权。"},
    "warring_states": {"court": "郡县廷、国君法官", "courtEn": "commandery courts and rulers", "code": "李悝《法经》、各国变法", "codeEn": "Li Kui's Canon of Law and reforms", "trial": "告奸、连坐、成文判决；刑名之学兴。", "trialEn": "Accusation, collective liability and written judgments.", "note": "法家重刑；各国法律差异大。"},
    "qin": {"court": "郡县廷、廷尉", "courtEn": "commandery courts and commandant of justice", "code": "秦律、令、式", "codeEn": "Qin statutes, ordinances and models", "trial": "以法为教、以吏为师；讯狱、爰书。", "trialEn": "Law taught by officials; interrogation records and written depositions.", "note": "秦律细密，连坐、告奸、误期有罚。"},
    "western_han": {"court": "县廷、郡府、廷尉", "courtEn": "county, commandery and central courts", "code": "《九章律》，春秋决狱", "codeEn": "Nine Chapters Code; judging by Spring and Autumn", "trial": "乡里三老调处；上书、诣阙可伸冤。", "trialEn": "Village elders mediated; petitions to higher authority.", "note": "儒法合流；刑制渐宽，仍有肉刑。"},
    "eastern_han": {"court": "县廷、郡府、廷尉", "courtEn": "county, commandery and central courts", "code": "汉律续修，儒家化", "codeEn": "Han code, increasingly Confucianized", "trial": "乡论、清议影响判决；赦令频繁。", "trialEn": "Local opinion shaped judgments; frequent amnesties.", "note": "豪强干预司法；冤狱与赦令并存。"},
    "three_kingdoms": {"court": "各国廷尉、军府", "courtEn": "three states' central and military courts", "code": "魏《新律》、蜀《蜀科》、吴律", "codeEn": "Wei, Shu and Wu legal codes", "trial": "军法从重；门第影响量刑。", "trialEn": "Military law was harsh; status affected sentencing.", "note": "战乱中军法与常法并用。"},
    "western_jin": {"court": "廷尉、州郡", "courtEn": "central and provincial courts", "code": "《泰始律》", "codeEn": "Taishi Code", "trial": "律令儒家化；八议入律。", "trialEn": "Confucianized law; eight deliberations for elites.", "note": "门阀有司法优待；律令体系渐密。"},
    "eastern_jin": {"court": "廷尉、州郡", "courtEn": "central and provincial courts", "code": "承晋律", "codeEn": "Jin code continued", "trial": "士族优免；乡里调处仍常用。", "trialEn": "Elite exemptions; local mediation common.", "note": "南北士族司法差异大。"},
    "northern_southern": {"court": "北朝廷尉/南朝廷尉", "courtEn": "northern and southern central courts", "code": "北齐律、北周律；南朝承晋律", "codeEn": "Northern Qi and Zhou codes; southern Jin code", "trial": "佛教影响刑罚；重案会审。", "trialEn": "Buddhism influenced punishment; grave cases jointly reviewed.", "note": "北齐律影响隋唐；南朝刑政不一。"},
    "sui": {"court": "大理寺、刑部、州县", "courtEn": "Court of Judicature, Ministry of Justice and local courts", "code": "《开皇律》", "codeEn": "Kaihuang Code", "trial": "死刑复奏；地方官兼理狱讼。", "trialEn": "Death sentences reviewed; local officials handled cases.", "note": "封建五刑定型；律令格式体系化。"},
    "tang": {"court": "大理寺、刑部、御史台", "courtEn": "Court of Judicature, Ministry of Justice, Censorate", "code": "《唐律疏议》", "codeEn": "Tang Code with Commentary", "trial": "三司推事、会审；上诉、直诉。", "trialEn": "Joint trials; appeals and direct petitions.", "note": "礼法合一，中华法系典范；实际操作仍有冤滥。"},
    "five_dynasties": {"court": "州县、军府", "courtEn": "local and military courts", "code": "承唐律，刑重", "codeEn": "Tang law continued with harsher penalties", "trial": "武人干预司法；军法严酷。", "trialEn": "Military men intervened; military law harsh.", "note": "《大周刑统》影响宋；司法随政权更替波动。"},
    "northern_song": {"court": "大理寺、刑部、御史台、提刑司", "courtEn": "central courts and judicial commissioners", "code": "《宋刑统》、编敕", "codeEn": "Song Criminal Code and edicts", "trial": "鞫谳分司；翻异别勘；书铺、讼师。", "trialEn": "Separation of investigation and sentencing; retrials; legal scribes.", "note": "司法专业化提高，但冗官、诏狱并存。"},
    "southern_song": {"court": "大理寺、刑部、提刑司", "courtEn": "central courts and judicial commissioners", "code": "《宋刑统》、编敕、断例", "codeEn": "Song code, edicts and precedents", "trial": "讼学、书铺发达；地方官兼理。", "trialEn": "Litigation learning and legal scribes flourished.", "note": "权相干预司法；纸币/经济纠纷增多。"},
    "liao_jin_xia": {"court": "南北面官/金尚书省/西夏蕃汉 court", "courtEn": "Liao dual administration, Jin and Xia courts", "code": "辽国制与汉制并用；金泰和律；西夏律令", "codeEn": "Liao dual law; Jin Taihe Code; Xia codes", "trial": "部族习惯法与汉法并行。", "trialEn": "Tribal customary law and Chinese-style law coexisted.", "note": "民族与地域差异极大。"},
    "yuan": {"court": "刑部、御史台、行省", "courtEn": "Ministry of Justice, Censorate, provinces", "code": "《至元新格》《大元通制》", "codeEn": "Yuan statutes and comprehensive regulations", "trial": "蒙汉法并用；达鲁花赤监督。", "trialEn": "Mongol and Chinese law combined; darughachi oversight.", "note": "四等人制影响司法；实际执行差异大。"},
    "ming": {"court": "刑部、都察院、大理寺、厂卫", "courtEn": "Ministry of Justice, Censorate, Court of Review, secret police", "code": "《大明律》《大诰》", "codeEn": "Great Ming Code and Grand Pronouncements", "trial": "三法司会审；厂卫可干预；乡约调处。", "trialEn": "Three judicial offices reviewed; secret police intervened; community covenants mediated.", "note": "皇权与特务司法并存；律例与例案并行。"},
    "qing": {"court": "刑部、都察院、大理寺、督抚", "courtEn": "Ministry of Justice, Censorate, Court of Review, governors", "code": "《大清律例》", "codeEn": "Great Qing Code with substatutes", "trial": "秋审、朝审；满汉异法；州县初审。", "trialEn": "Autumn and court assizes; Manchu-Han legal differences; county first instance.", "note": "律例繁杂；地方司法与宗族调处并行。"},
    "republic": {"court": "法院、检察厅、县知事", "courtEn": "courts, procuratorates, county heads", "code": "六法全书", "codeEn": "Six Codes", "trial": "近代三级三审；律师、检察制度建立。", "trialEn": "Modern three-instance system; lawyers and prosecutors.", "note": "政局动荡、租界与地方军阀影响司法统一。"},
}

CAVEATS: Dict[str, str] = {
    "western_zhou": "西周司法制度多由礼书与金文推知，具体程序有争议。",
    "warring_states": "李悝《法经》内容与成书年代有争议。",
    "qin": "秦律细节多赖睡虎地秦简，不能以一地简牍概括全秦。",
    "tang": "《唐律疏议》是法典文本，实际司法仍受皇权、地方与身份影响。",
    "northern_song": "“鞫谳分司”实施程度因时因地而异。",
    "ming": "厂卫干预司法属非常态，不能等同于正式司法程序。",
    "qing": "满汉异法与秋审实际执行差异很大。",
    "republic": "民国法统与法院实际控制范围变动频繁。",
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_LAW.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data, "caveat": CAVEATS.get(module_id, "")}


def audit() -> Dict[str, Any]:
    missing: List[str] = []
    for mid, data in MODULE_LAW.items():
        for key in ("court", "code", "trial", "note"):
            if not str(data.get(key) or "").strip():
                missing.append(f"{mid}.{key}")
    return {"modules": len(MODULE_LAW), "missing": missing, "ok": not missing, "caveats": len(CAVEATS)}
