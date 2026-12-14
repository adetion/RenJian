"""按朝代模块配置的赛季世界事件。

只写该时代真实存在的地方制度/季节事务，不写具体历史事件；choices 由 season_events 映射。
"""

from __future__ import annotations

from typing import Dict, List, Tuple

EraEvent = Tuple[str, str, str, List[str]]

ERA_EVENTS: Dict[str, List[EraEvent]] = {
    "western_zhou": [
        ("spring_plough", "籍田", "开春，王畿公田要行籍田礼；里中要出人整地、备种。", ["labor", "grain", "voice"]),
        ("spring_rite", "春社", "社日将至，里中要备祭品、修社树。", ["grain", "labor", "voice"]),
        ("water", "沟洫", "井田间的沟洫淤塞，里中要趁旱修整。", ["labor", "grain", "wait"]),
    ],
    "spring_autumn": [
        ("corvee", "城役", "邻国用兵，邑中要修城墙、备守具。", ["labor", "grain", "voice"]),
        ("post", "盟书", "一封盟书要送到邻邑，路上要人跑一趟。", ["labor", "grain", "voice"]),
        ("relief", "青黄不接", "秋收前几户断粮，邑中要出粟接济。", ["grain", "labor", "wait"]),
    ],
    "warring_states": [
        ("corvee", "军赋", "郡县按田亩征军赋，里中要凑人凑粮。", ["grain", "labor", "voice"]),
        ("water", "修堤", "大河涨水，堤岸要加固。", ["labor", "grain", "wait"]),
        ("post", "军书", "县廷有一封军书要送到邻邑。", ["labor", "grain", "voice"]),
    ],
    "qin": [
        ("corvee", "郡县徭役", "县中征发徭役，修驰道、运粮草。", ["labor", "grain", "voice"]),
        ("water", "修渠", "秦法重农，渠岸漏水要修。", ["labor", "grain", "wait"]),
        ("relief", "仓中盘粟", "县仓要盘陈粟，需人记账、搬运。", ["grain", "labor", "voice"]),
    ],
    "western_han": [
        ("corvee", "更卒之役", "县中按更卒之制征人，修道路、转漕粮。", ["labor", "grain", "voice"]),
        ("relief", "常平出粟", "仓中要平粜陈粟，需人记账、看秤。", ["grain", "labor", "wait"]),
        ("post", "郡书", "郡府文书要送到邻县。", ["labor", "grain", "voice"]),
    ],
    "eastern_han": [
        ("corvee", "县中徭役", "县中征人修渠、筑路。", ["labor", "grain", "voice"]),
        ("relief", "义仓盘粟", "仓中要整治陈粟，防备春荒。", ["grain", "labor", "wait"]),
        ("rite", "社祭", "社日将至，里中要备祭品、整社树。", ["grain", "labor", "voice"]),
    ],
    "three_kingdoms": [
        ("corvee", "屯田转运", "军府屯田要人送粮、修渠。", ["labor", "grain", "voice"]),
        ("post", "军报", "一封军报要送到邻邑。", ["labor", "grain", "voice"]),
        ("water", "修城壕", "城壕与渠口要疏浚，防着雨季。", ["labor", "grain", "wait"]),
    ],
    "western_jin": [
        ("corvee", "课田之役", "县中按课田征人修渠、转粮。", ["labor", "grain", "voice"]),
        ("relief", "仓中平粜", "仓中要盘粟平粜，需人记账。", ["grain", "labor", "wait"]),
        ("post", "州书", "州府文书要送到邻县。", ["labor", "grain", "voice"]),
    ],
    "eastern_jin": [
        ("corvee", "军府力役", "军府征人修城、转粮。", ["labor", "grain", "voice"]),
        ("water", "修陂塘", "江南陂塘要修，里中趁农隙出人。", ["labor", "grain", "wait"]),
        ("rite", "社祭", "社日将至，里中要备祭品、整社树。", ["grain", "labor", "voice"]),
    ],
    "northern_southern": [
        ("corvee", "州县力役", "州县征人修城、转粮。", ["labor", "grain", "voice"]),
        ("water", "修渠堰", "渠堰漏水，里中要趁农隙修整。", ["labor", "grain", "wait"]),
        ("relief", "仓中盘粟", "仓中要盘陈粟，防备春荒。", ["grain", "labor", "voice"]),
    ],
    "sui": [
        ("corvee", "运河力役", "县中征人修运河堤岸、转漕粮。", ["labor", "grain", "voice"]),
        ("relief", "义仓盘粟", "义仓要盘点陈粟，防备荒年。", ["grain", "labor", "wait"]),
        ("post", "驿传", "一封公文要沿驿路送到邻邑。", ["labor", "grain", "voice"]),
    ],
    "tang": [
        ("corvee", "租庸调", "县中按租庸调征人转粮、修渠。", ["labor", "grain", "voice"]),
        ("post", "驿传", "一封公文要沿驿路送到邻邑。", ["labor", "grain", "voice"]),
        ("relief", "义仓", "义仓要盘粟平粜，需人记账、看秤。", ["grain", "labor", "wait"]),
    ],
    "five_dynasties": [
        ("corvee", "军镇力役", "军镇征人修城、转粮。", ["labor", "grain", "voice"]),
        ("relief", "仓中盘粟", "仓中要盘陈粟，防备兵荒。", ["grain", "labor", "wait"]),
        ("post", "军书", "一封军书要送到邻邑。", ["labor", "grain", "voice"]),
    ],
    "northern_song": [
        ("corvee", "保甲修路", "县中按保甲征人修路、修渠。", ["labor", "grain", "voice"]),
        ("post", "递铺", "一封公文要沿递铺送到邻县。", ["labor", "grain", "voice"]),
        ("rite", "乡约", "乡约要在社树下聚会，需人备席、记事。", ["grain", "labor", "voice"]),
    ],
    "southern_song": [
        ("corvee", "修城转粮", "军府征人修城、转粮。", ["labor", "grain", "voice"]),
        ("relief", "仓中平粜", "仓中要盘粟平粜，需人记账、看秤。", ["grain", "labor", "wait"]),
        ("post", "递铺", "一封公文要沿递铺送到邻县。", ["labor", "grain", "voice"]),
    ],
    "liao_jin_xia": [
        ("corvee", "部族力役", "部族/州县征人修城、转粮。", ["labor", "grain", "voice"]),
        ("water", "修渠", "渠岸漏水，里中要趁农隙修整。", ["labor", "grain", "wait"]),
        ("post", "驿传", "一封公文要沿驿路送到邻邑。", ["labor", "grain", "voice"]),
    ],
    "yuan": [
        ("corvee", "村社河工", "村社按丁出人修河、修路。", ["labor", "grain", "voice"]),
        ("post", "站赤", "一封公文要沿站赤送到邻邑。", ["labor", "grain", "voice"]),
        ("relief", "仓中盘粟", "仓中要盘陈粟，防备春荒。", ["grain", "labor", "wait"]),
    ],
    "ming": [
        ("corvee", "里甲差役", "里甲按户征人修路、转粮。", ["labor", "grain", "voice"]),
        ("post", "递运", "一封公文要沿递运送往邻县。", ["labor", "grain", "voice"]),
        ("water", "河塘", "河塘淤塞，里中要趁农隙疏浚。", ["labor", "grain", "wait"]),
    ],
    "qing": [
        ("corvee", "保甲河工", "县中按保甲征人修河、修路。", ["labor", "grain", "voice"]),
        ("post", "驿递", "一封公文要沿驿递送到邻县。", ["labor", "grain", "voice"]),
        ("relief", "仓中平粜", "仓中要盘粟平粜，需人记账、看秤。", ["grain", "labor", "wait"]),
    ],
    "republic": [
        ("corvee", "地方工役", "县中征人修路、修堤。", ["labor", "grain", "voice"]),
        ("post", "邮路", "一封公文要沿邮路送到邻县。", ["labor", "grain", "voice"]),
        ("relief", "赈济盘粮", "地方要盘粮赈济，需人记账、发放。", ["grain", "labor", "voice"]),
    ],
}

VALID_CHOICES = {"grain", "labor", "medicine", "voice", "wait", "close", "pray", "self", "hide"}


def templates_for(module_id: str) -> List[EraEvent]:
    return list(ERA_EVENTS.get(str(module_id or "")) or ERA_EVENTS["western_zhou"])


def validate() -> List[str]:
    errors: List[str] = []
    for module_id, rows in ERA_EVENTS.items():
        if len(rows) < 3:
            errors.append("{} fewer than 3 era events".format(module_id))
        for kind, title, body, choices in rows:
            if not kind or not title or len(body) < 8:
                errors.append("{} weak seasonal event".format(module_id))
            if not choices or any(c not in VALID_CHOICES for c in choices):
                errors.append("{} bad choices".format(module_id))
    return errors
