"""二十朝代宴席/庙会/乡饮酒速览。

宴饮与庙会不是“吃饭 Buff”：它们是乡里人情、面子、结社与议事的场合。
"""

from __future__ import annotations

from typing import Any, Dict, List

MODULE_BANQUET: Dict[str, Dict[str, Any]] = {
    "western_zhou": {"label": "乡饮酒、社祭宴、宗庙宴", "occasion": "社日、籍田、宗庙祭后", "customs": ["乡饮酒", "社祭宴", "宗庙宴"], "note": "席次、献酬、乐舞有等级；乡饮酒礼敬老、序齿。", "caveat": "西周宴饮细节多由礼书推知。"},
    "spring_autumn": {"label": "盟会宴、乡饮酒、士人宴集", "occasion": "盟誓、聘问、乡校", "customs": ["盟会宴", "乡饮酒", "士人宴集"], "note": "会盟与聘问必宴；士人借宴集议政。", "caveat": "各国宴礼差异大。"},
    "warring_states": {"label": "养士宴、军宴、市井酒肆", "occasion": "军功、养士、市井", "customs": ["养士宴", "军宴", "酒肆"], "note": "养士之风盛；军功宴与市井酒肆并存。", "caveat": "战国宴饮材料零散。"},
    "qin": {"label": "军宴、官宴、里社", "occasion": "军功、里社", "customs": ["军宴", "官宴", "里社宴"], "note": "法家抑奢，宴饮从简；军功赐宴。", "caveat": "秦宴饮记载有限。"},
    "western_han": {"label": "乡饮酒、太学宴、豪门宴", "occasion": "乡饮、节日、太学", "customs": ["乡饮酒", "太学宴", "豪门宴"], "note": "乡饮酒礼与儒术结合；豪强宴饮奢靡。", "caveat": "汉代宴饮贫富差异极大。"},
    "eastern_han": {"label": "乡饮酒、清议宴、厚葬宴", "occasion": "乡饮、名节、丧祭", "customs": ["乡饮酒", "士人宴集", "丧祭宴"], "note": "名节与清议影响宴集；厚葬与宴饮相联。", "caveat": "东汉厚葬与宴饮常被批评。"},
    "three_kingdoms": {"label": "军宴、士人雅集、江左宴", "occasion": "军功、佳节、士人", "customs": ["军宴", "雅集", "江左宴"], "note": "战乱中军宴与士人雅集并存。", "caveat": "三国宴饮记载分散。"},
    "western_jin": {"label": "士族雅集、清谈宴、曲水流觞", "occasion": "上巳、士族雅集", "customs": ["清谈宴", "曲水流觞", "士族宴"], "note": "门阀雅集、清谈、服食；宴饮重排场。", "caveat": "西晋宴饮与门阀政治相关。"},
    "eastern_jin": {"label": "兰亭雅集、佛寺斋宴、江左宴", "occasion": "上巳、佛事、山水", "customs": ["兰亭雅集", "佛寺斋宴", "山水宴"], "note": "士族雅集与佛寺斋宴；山水之乐。", "caveat": "东晋雅集材料丰富但多士族视角。"},
    "northern_southern": {"label": "北朝军宴、南朝雅集、佛寺斋", "occasion": "军功、佛事、节令", "customs": ["军宴", "雅集", "佛寺斋宴"], "note": "北朝重军宴；南朝重文会、佛斋。", "caveat": "南北宴俗差异大。"},
    "sui": {"label": "宫宴、乡饮酒、佛寺斋", "occasion": "朝会、乡饮、佛事", "customs": ["宫宴", "乡饮酒", "佛寺斋"], "note": "统一后宴礼整备；佛教斋宴盛行。", "caveat": "隋代宴礼多承北朝。"},
    "tang": {"label": "曲江宴、烧尾宴、胡姬酒肆", "occasion": "科举放榜、节令、胡商", "customs": ["曲江宴", "烧尾宴", "胡姬酒肆"], "note": "科举宴饮、胡风酒肆；宴乐极盛。", "caveat": "唐代宴饮胡汉融合程度因地区而异。"},
    "five_dynasties": {"label": "军宴、节令宴、南方文会", "occasion": "军功、节令", "customs": ["军宴", "节令宴", "文会"], "note": "武人宴饮粗豪；南方相对文雅。", "caveat": "五代宴饮记载零散。"},
    "northern_song": {"label": "瓦子宴、酒楼、士大夫雅集", "occasion": "节令、科举、士大夫", "customs": ["瓦子宴", "酒楼", "雅集"], "note": "城市酒楼、瓦子；士大夫宴集与茶会。", "caveat": "宋代城市宴饮繁荣但贫富差距大。"},
    "southern_song": {"label": "临安酒楼、西湖宴、士人雅集", "occasion": "节令、西湖、科举", "customs": ["酒楼", "西湖宴", "雅集"], "note": "临安酒楼繁华；西湖游宴。", "caveat": "南宋宴饮记载多城市视角。"},
    "liao_jin_xia": {"label": "捺钵宴、部族宴、佛寺斋", "occasion": "捺钵、部族、佛事", "customs": ["捺钵宴", "部族宴", "佛寺斋"], "note": "捺钵迁徙中的宴饮；部族与佛教并行。", "caveat": "辽金西夏宴俗差异大。"},
    "yuan": {"label": "宫宴、那达慕、汉地酒楼", "occasion": "朝会、那达慕、节令", "customs": ["宫宴", "那达慕", "酒楼"], "note": "蒙古宴饮与汉地酒楼并存；藏传佛教影响。", "caveat": "元代宴饮蒙汉差异大。"},
    "ming": {"label": "乡饮酒、士大夫宴、庙会", "occasion": "乡饮、节令、庙会", "customs": ["乡饮酒", "士大夫宴", "庙会"], "note": "乡饮酒礼与乡约；城市庙会、酒楼。", "caveat": "明代宴饮礼制与民间实践有差异。"},
    "qing": {"label": "满汉宴、乡饮酒、庙会", "occasion": "节令、乡饮、庙会", "customs": ["满汉宴", "乡饮酒", "庙会"], "note": "满汉宴俗并存；城市庙会、戏园。", "caveat": "清代宴俗满汉差异与融合并存。"},
    "republic": {"label": "新式宴会、茶会、庙会", "occasion": "节庆、商会、新式婚礼", "customs": ["新式宴会", "茶会", "庙会"], "note": "城市新式宴会、茶会；乡村庙会仍盛。", "caveat": "民国城乡宴俗差异极大。"},
}


def for_module(module_id: str) -> Dict[str, Any]:
    data = MODULE_BANQUET.get(str(module_id or ""))
    if not data:
        return {"moduleId": module_id, "known": False}
    return {"moduleId": module_id, "known": True, **data}


def audit() -> Dict[str, Any]:
    missing = [m for m, d in MODULE_BANQUET.items() if not d.get("customs")]
    return {"modules": len(MODULE_BANQUET), "missing": missing, "ok": not missing}
