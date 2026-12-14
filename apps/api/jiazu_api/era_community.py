"""按朝代模块配置的里中公事内容；不写具体历史事件，只写该时代地方制度与季节事务。"""

from __future__ import annotations

from typing import Dict, List

# {id, season, title, body, choices:[(id,label)]}
ERA_COMMUNITY: Dict[str, List[dict]] = {
    "western_zhou": [
        {"id": "zhou_water", "season": "spring", "title": "春耕争水", "body": "开春下种，上游截了水，里中几户的田等不及。", "choices": [("grain", "出粮"), ("labor", "出人"), ("voice", "去说理")]},
        {"id": "zhou_rite", "season": "spring", "title": "社祭缺祭", "body": "社日将至，里中凑不齐祭品，族老在社树下站了很久。", "choices": [("grain", "出粮"), ("labor", "出人"), ("simple", "从简")]},
        {"id": "zhou_ditch", "season": "autumn", "title": "沟洫淤塞", "body": "秋雨冲了沟洫，来年春耕前必须修好。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
    ],
    "spring_autumn": [
        {"id": "sa_tax", "season": "autumn", "title": "军赋摊派", "body": "邻国用兵，邑中按田亩摊军赋，里正挨家走。", "choices": [("grain", "出粮"), ("voice", "去说理"), ("hide", "藏一点")]},
        {"id": "sa_wall", "season": "summer", "title": "修城墙", "body": "邑中要修城墙、备守具，里中按户出役。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "sa_rite", "season": "spring", "title": "社祭", "body": "社日将至，里中要备祭品、整社树。", "choices": [("grain", "出粮"), ("labor", "出人"), ("simple", "从简")]},
    ],
    "warring_states": [
        {"id": "ws_corvee", "season": "summer", "title": "军赋与力役", "body": "郡县按田亩征军赋，里中要凑人凑粮送到县廷。", "choices": [("grain", "出粮"), ("labor", "出人"), ("hide", "藏一点")]},
        {"id": "ws_dyke", "season": "summer", "title": "修堤", "body": "大河涨水，堤岸要加固，里中要出人筑土。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
        {"id": "ws_famine", "season": "spring", "title": "青黄不接", "body": "秋收前几户断粮，邑中要出粟接济。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
    ],
    "qin": [
        {"id": "qin_corvee", "season": "autumn", "title": "郡县徭役", "body": "县中征发徭役，修驰道、运粮草；名册上有里中的人。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "qin_canal", "season": "spring", "title": "修渠", "body": "秦法重农，渠岸漏水要修，里中趁农隙出人。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
        {"id": "qin_granary", "season": "winter", "title": "仓中盘粟", "body": "县仓要盘陈粟，需人记账、搬运。", "choices": [("grain", "出粮"), ("labor", "出人"), ("voice", "去说理")]},
    ],
    "western_han": [
        {"id": "wh_corvee", "season": "spring", "title": "更卒之役", "body": "县中按更卒之制征人，修道路、转漕粮。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "wh_price", "season": "autumn", "title": "仓中平粜", "body": "仓中要平粜陈粟，需人记账、看秤。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
        {"id": "wh_post", "season": "summer", "title": "郡书", "body": "郡府文书要送到邻县，路上要有人跑一趟。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
    ],
    "eastern_han": [
        {"id": "eh_corvee", "season": "spring", "title": "县中徭役", "body": "县中征人修渠、筑路；里中按户出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "eh_granary", "season": "winter", "title": "义仓盘粟", "body": "仓中要整治陈粟，防备春荒。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
        {"id": "eh_rite", "season": "autumn", "title": "社祭", "body": "社日将至，里中要备祭品、整社树。", "choices": [("grain", "出粮"), ("labor", "出人"), ("simple", "从简")]},
    ],
    "three_kingdoms": [
        {"id": "tk_tuntian", "season": "spring", "title": "屯田转运", "body": "军府屯田要人送粮、修渠；里中按丁出役。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "tk_post", "season": "summer", "title": "军报", "body": "一封军报要送到邻邑，路上要有人跑一趟。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "tk_ditch", "season": "autumn", "title": "修城壕", "body": "城壕与渠口要疏浚，防着雨季。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
    ],
    "western_jin": [
        {"id": "wj_corvee", "season": "spring", "title": "课田之役", "body": "县中按课田征人修渠、转粮；里中出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "wj_price", "season": "autumn", "title": "仓中平粜", "body": "仓中要盘粟平粜，需人记账。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
        {"id": "wj_post", "season": "summer", "title": "州书", "body": "州府文书要送到邻县，路上要有人跑一趟。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
    ],
    "eastern_jin": [
        {"id": "ej_corvee", "season": "summer", "title": "军府力役", "body": "军府征人修城、转粮；里中按户出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "ej_pond", "season": "spring", "title": "修陂塘", "body": "江南陂塘要修，里中趁农隙出人。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
        {"id": "ej_rite", "season": "autumn", "title": "社祭", "body": "社日将至，里中要备祭品、整社树。", "choices": [("grain", "出粮"), ("labor", "出人"), ("simple", "从简")]},
    ],
    "northern_southern": [
        {"id": "ns_corvee", "season": "spring", "title": "州县力役", "body": "州县征人修城、转粮；里中按户出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "ns_canal", "season": "summer", "title": "修渠堰", "body": "渠堰漏水，里中要趁农隙修整。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
        {"id": "ns_granary", "season": "winter", "title": "仓中盘粟", "body": "仓中要盘陈粟，防备春荒。", "choices": [("grain", "出粮"), ("labor", "出人"), ("voice", "去说理")]},
    ],
    "sui": [
        {"id": "sui_canal", "season": "spring", "title": "运河力役", "body": "县中征人修运河堤岸、转漕粮；里中按户出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "sui_granary", "season": "winter", "title": "义仓盘粟", "body": "义仓要盘点陈粟，防备荒年。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
        {"id": "sui_post", "season": "summer", "title": "驿传", "body": "一封公文要沿驿路送到邻邑。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
    ],
    "tang": [
        {"id": "tang_corvee", "season": "spring", "title": "租庸调", "body": "县中按租庸调征人转粮、修渠；里中出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "tang_post", "season": "summer", "title": "驿传", "body": "一封公文要沿驿路送到邻邑，误期要罚。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "tang_relief", "season": "winter", "title": "义仓", "body": "义仓要盘粟平粜，需人记账、看秤。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
    ],
    "five_dynasties": [
        {"id": "fd_corvee", "season": "spring", "title": "军镇力役", "body": "军镇征人修城、转粮；里中按户出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "fd_granary", "season": "winter", "title": "仓中盘粟", "body": "仓中要盘陈粟，防备兵荒。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
        {"id": "fd_post", "season": "summer", "title": "军书", "body": "一封军书要送到邻邑。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
    ],
    "northern_song": [
        {"id": "nsong_baojia", "season": "spring", "title": "保甲修路", "body": "县中按保甲征人修路、修渠；里中出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "nsong_post", "season": "summer", "title": "递铺", "body": "一封公文要沿递铺送到邻县。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "nsong_xiangyue", "season": "autumn", "title": "乡约", "body": "乡约要在社树下聚会，需人备席、记事。", "choices": [("grain", "出粮"), ("labor", "出人"), ("voice", "去说理")]},
    ],
    "southern_song": [
        {"id": "ssong_corvee", "season": "spring", "title": "修城转粮", "body": "军府征人修城、转粮；里中按户出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "ssong_price", "season": "autumn", "title": "仓中平粜", "body": "仓中要盘粟平粜，需人记账、看秤。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
        {"id": "ssong_post", "season": "summer", "title": "递铺", "body": "一封公文要沿递铺送到邻县。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
    ],
    "liao_jin_xia": [
        {"id": "ljx_corvee", "season": "spring", "title": "部族力役", "body": "部族/州县征人修城、转粮；里中按户出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "ljx_canal", "season": "summer", "title": "修渠", "body": "渠岸漏水，里中要趁农隙修整。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
        {"id": "ljx_post", "season": "autumn", "title": "驿传", "body": "一封公文要沿驿路送到邻邑。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
    ],
    "yuan": [
        {"id": "yuan_she", "season": "spring", "title": "村社河工", "body": "村社按丁出人修河、修路；里中要凑人凑粮。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "yuan_zhanchi", "season": "summer", "title": "站赤", "body": "一封公文要沿站赤送到邻邑。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "yuan_granary", "season": "winter", "title": "仓中盘粟", "body": "仓中要盘陈粟，防备春荒。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
    ],
    "ming": [
        {"id": "ming_lijia", "season": "spring", "title": "里甲差役", "body": "里甲按户征人修路、转粮；里中出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "ming_post", "season": "summer", "title": "递运", "body": "一封公文要沿递运送往邻县。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "ming_pond", "season": "autumn", "title": "河塘", "body": "河塘淤塞，里中要趁农隙疏浚。", "choices": [("labor", "出人"), ("grain", "出粮"), ("wait", "再等等")]},
    ],
    "qing": [
        {"id": "qing_baojia", "season": "spring", "title": "保甲河工", "body": "县中按保甲征人修河、修路；里中出丁。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "qing_post", "season": "summer", "title": "驿递", "body": "一封公文要沿驿递送到邻县。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "qing_price", "season": "autumn", "title": "仓中平粜", "body": "仓中要盘粟平粜，需人记账、看秤。", "choices": [("grain", "出粮"), ("labor", "出人"), ("wait", "再等等")]},
    ],
    "republic": [
        {"id": "roc_works", "season": "spring", "title": "地方工役", "body": "县中征人修路、修堤；里中按户出工。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "roc_post", "season": "summer", "title": "邮路", "body": "一封公文要沿邮路送到邻县。", "choices": [("labor", "出人"), ("grain", "出粮"), ("voice", "去说理")]},
        {"id": "roc_relief", "season": "winter", "title": "赈济盘粮", "body": "地方要盘粮赈济，需人记账、发放。", "choices": [("grain", "出粮"), ("labor", "出人"), ("voice", "去说理")]},
    ],
}


def templates_for(module_id: str) -> List[dict]:
    return list(ERA_COMMUNITY.get(str(module_id or "")) or ERA_COMMUNITY["western_zhou"])


def validate() -> List[str]:
    errors: List[str] = []
    for module_id, rows in ERA_COMMUNITY.items():
        if len(rows) < 3:
            errors.append("{} fewer than 3 era community events".format(module_id))
        for row in rows:
            if not row.get("title") or not row.get("body"):
                errors.append("{} empty community event".format(module_id))
            if not row.get("choices"):
                errors.append("{} no choices".format(module_id))
    return errors
