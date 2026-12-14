"""并立政权年号表（主年号之外的辽、金、西夏、三国、两晋南北朝、十国）。"""
from __future__ import annotations
from typing import Tuple
from .parallel_short_reigns import SHORT_SPANS

# (start CE, end CE, regime_zh, era_zh, regime_en, era_en)
PARALLEL_REIGN_SPANS = SHORT_SPANS + (
    # 三国
    (220, 226, "曹魏", "黄初", "Cao Wei", "Huangchu"), (227, 233, "曹魏", "太和", "Cao Wei", "Taihe"),
    (233, 237, "曹魏", "青龙", "Cao Wei", "Qinglong"), (237, 239, "曹魏", "景初", "Cao Wei", "Jingchu"),
    (240, 249, "曹魏", "正始", "Cao Wei", "Zhengshi"), (249, 254, "曹魏", "嘉平", "Cao Wei", "Jiaping"),
    (254, 256, "曹魏", "正元", "Cao Wei", "Zhengyuan"), (256, 260, "曹魏", "甘露", "Cao Wei", "Ganlu"),
    (260, 264, "曹魏", "景元", "Cao Wei", "Jingyuan"), (264, 266, "曹魏", "咸熙", "Cao Wei", "Xianxi"),
    (221, 223, "蜀汉", "章武", "Shu Han", "Zhangwu"), (223, 237, "蜀汉", "建兴", "Shu Han", "Jianxing"),
    (238, 257, "蜀汉", "延熙", "Shu Han", "Yanxi"), (258, 263, "蜀汉", "景耀", "Shu Han", "Jingyao"),
    (263, 263, "蜀汉", "炎兴", "Shu Han", "Yanxing"),
    (222, 229, "东吴", "黄武", "Eastern Wu", "Huangwu"), (229, 231, "东吴", "黄龙", "Eastern Wu", "Huanglong"),
    (232, 238, "东吴", "嘉禾", "Eastern Wu", "Jiahe"), (238, 251, "东吴", "赤乌", "Eastern Wu", "Chiwu"),
    (252, 253, "东吴", "建兴", "Eastern Wu", "Jianxing"), (254, 256, "东吴", "五凤", "Eastern Wu", "Wufeng"),
    (256, 258, "东吴", "太平", "Eastern Wu", "Taiping"), (258, 264, "东吴", "永安", "Eastern Wu", "Yongan"),
    (265, 266, "东吴", "甘露", "Eastern Wu", "Ganlu"), (266, 269, "东吴", "宝鼎", "Eastern Wu", "Baoding"),
    (269, 271, "东吴", "建衡", "Eastern Wu", "Jianheng"), (272, 274, "东吴", "凤凰", "Eastern Wu", "Fenghuang"),
    (275, 275, "东吴", "天册", "Eastern Wu", "Tiance"), (276, 276, "东吴", "天玺", "Eastern Wu", "Tianxi"),
    (277, 280, "东吴", "天纪", "Eastern Wu", "Tianji"),
    # 辽
    (916, 922, "辽", "神册", "Liao", "Shence"), (922, 926, "辽", "天赞", "Liao", "Tianzan"),
    (926, 938, "辽", "天显", "Liao", "Tianxian"), (938, 947, "辽", "会同", "Liao", "Huitong"),
    (947, 951, "辽", "天禄", "Liao", "Tianlu"), (951, 969, "辽", "应历", "Liao", "Yingli"),
    (969, 979, "辽", "保宁", "Liao", "Baoning"), (979, 983, "辽", "乾亨", "Liao", "Qianheng"),
    (983, 1012, "辽", "统和", "Liao", "Tonghe"), (1012, 1021, "辽", "开泰", "Liao", "Kaitai"),
    (1021, 1031, "辽", "太平", "Liao", "Taiping"), (1032, 1055, "辽", "重熙", "Liao", "Chongxi"),
    (1055, 1064, "辽", "清宁", "Liao", "Qingning"), (1065, 1074, "辽", "咸雍", "Liao", "Xianyong"),
    (1075, 1084, "辽", "大康", "Liao", "Dakang"), (1085, 1094, "辽", "大安", "Liao", "Da'an"),
    (1095, 1101, "辽", "寿昌", "Liao", "Shouchang"), (1101, 1110, "辽", "乾统", "Liao", "Qiantong"),
    (1111, 1120, "辽", "天庆", "Liao", "Tianqing"), (1121, 1125, "辽", "保大", "Liao", "Baoda"),
    # 金
    (1115, 1116, "金", "收国", "Jin", "Shouguo"), (1117, 1123, "金", "天辅", "Jin", "Tianfu"),
    (1123, 1137, "金", "天会", "Jin", "Tianhui"), (1138, 1140, "金", "天眷", "Jin", "Tianjuan"),
    (1141, 1149, "金", "皇统", "Jin", "Huangtong"), (1149, 1153, "金", "天德", "Jin", "Tiande"),
    (1153, 1156, "金", "贞元", "Jin", "Zhenyuan"), (1156, 1161, "金", "正隆", "Jin", "Zhenglong"),
    (1161, 1189, "金", "大定", "Jin", "Dading"), (1190, 1196, "金", "明昌", "Jin", "Mingchang"),
    (1196, 1200, "金", "承安", "Jin", "Cheng'an"), (1201, 1208, "金", "泰和", "Jin", "Taihe"),
    (1209, 1211, "金", "大安", "Jin", "Da'an"), (1212, 1213, "金", "崇庆", "Jin", "Chongqing"),
    (1213, 1217, "金", "贞祐", "Jin", "Zhenyou"), (1217, 1222, "金", "兴定", "Jin", "Xingding"),
    (1222, 1223, "金", "元光", "Jin", "Yuanguang"), (1224, 1231, "金", "正大", "Jin", "Zhengda"),
    (1232, 1234, "金", "天兴", "Jin", "Tianxing"),
    # 西夏
    (1038, 1048, "西夏", "天授礼法延祚", "Western Xia", "Tianshou Lifa Yanzuo"),
    (1049, 1049, "西夏", "延嗣宁国", "Western Xia", "Yansi Ningguo"),
    (1050, 1052, "西夏", "天祐垂圣", "Western Xia", "Tianyou Chuisheng"),
    (1053, 1056, "西夏", "福圣承道", "Western Xia", "Fusheng Chengdao"),
    (1057, 1062, "西夏", "奲都", "Western Xia", "Duodu"), (1063, 1067, "西夏", "拱化", "Western Xia", "Gonghua"),
    (1068, 1069, "西夏", "乾道", "Western Xia", "Qiandao"), (1070, 1074, "西夏", "天赐礼盛国庆", "Western Xia", "Tianci Lisheng Guoqing"),
    (1075, 1085, "西夏", "大安", "Western Xia", "Da'an"), (1086, 1089, "西夏", "天仪治平", "Western Xia", "Tianyi Zhiping"),
    (1090, 1097, "西夏", "天祐民安", "Western Xia", "Tianyou Min'an"), (1098, 1100, "西夏", "永安", "Western Xia", "Yongan"),
    (1101, 1113, "西夏", "贞观", "Western Xia", "Zhenguan"), (1114, 1118, "西夏", "雍宁", "Western Xia", "Yongning"),
    (1119, 1127, "西夏", "元德", "Western Xia", "Yuande"), (1127, 1134, "西夏", "正德", "Western Xia", "Zhengde"),
    (1135, 1139, "西夏", "大德", "Western Xia", "Dade"), (1140, 1143, "西夏", "大庆", "Western Xia", "Daqing"),
    (1144, 1148, "西夏", "人庆", "Western Xia", "Renqing"), (1149, 1169, "西夏", "天盛", "Western Xia", "Tiansheng"),
    (1170, 1193, "西夏", "乾祐", "Western Xia", "Qianyou"), (1194, 1205, "西夏", "天庆", "Western Xia", "Tianqing"),
    (1206, 1209, "西夏", "应天", "Western Xia", "Yingtian"), (1210, 1210, "西夏", "皇建", "Western Xia", "Huangjian"),
    (1211, 1223, "西夏", "光定", "Western Xia", "Guangding"), (1223, 1226, "西夏", "乾定", "Western Xia", "Qianding"),
    (1226, 1227, "西夏", "宝义", "Western Xia", "Baoyi"),
    # 十国（主要）
    (902, 937, "吴", "天祐", "Wu", "Tianyou"), (937, 943, "南唐", "昇元", "Southern Tang", "Shengyuan"),
    (943, 957, "南唐", "保大", "Southern Tang", "Baoda"), (958, 958, "南唐", "交泰", "Southern Tang", "Jiaotai"),
    (958, 975, "南唐", "显德", "Southern Tang", "Xiande"),
    (907, 925, "前蜀", "天复", "Former Shu", "Tianfu"), (934, 965, "后蜀", "明德", "Later Shu", "Mingde"),
    (917, 971, "南汉", "乾亨", "Southern Han", "Qianheng"), (907, 951, "楚", "天成", "Chu", "Tiancheng"),
    (924, 963, "南平", "同光", "Jingnan", "Tongguang"), (909, 945, "闽", "开平", "Min", "Kaiping"),
    (951, 979, "北汉", "乾祐", "Northern Han", "Qianyou"),
    # 两晋
    (265, 274, "西晋", "泰始", "Western Jin", "Taishi"), (275, 280, "西晋", "咸宁", "Western Jin", "Xianning"),
    (280, 289, "西晋", "太康", "Western Jin", "Taikang"), (291, 299, "西晋", "元康", "Western Jin", "Yuankang"),
    (300, 301, "西晋", "永康", "Western Jin", "Yongkang"), (307, 313, "西晋", "永嘉", "Western Jin", "Yongjia"),
    (313, 316, "西晋", "建兴", "Western Jin", "Jianxing"),
    (317, 317, "东晋", "建武", "Eastern Jin", "Jianwu"), (318, 321, "东晋", "大兴", "Eastern Jin", "Daxing"),
    (323, 325, "东晋", "太宁", "Eastern Jin", "Taining"), (326, 334, "东晋", "咸和", "Eastern Jin", "Xianhe"),
    (335, 342, "东晋", "咸康", "Eastern Jin", "Xiankang"), (345, 356, "东晋", "永和", "Eastern Jin", "Yonghe"),
    (357, 361, "东晋", "升平", "Eastern Jin", "Shengping"), (366, 371, "东晋", "太和", "Eastern Jin", "Taihe"),
    (376, 396, "东晋", "太元", "Eastern Jin", "Taiyuan"), (397, 401, "东晋", "隆安", "Eastern Jin", "Longan"),
    (405, 418, "东晋", "义熙", "Eastern Jin", "Yixi"), (419, 420, "东晋", "元熙", "Eastern Jin", "Yuanxi"),
    # 南朝
    (420, 422, "刘宋", "永初", "Liu Song", "Yongchu"), (424, 453, "刘宋", "元嘉", "Liu Song", "Yuanjia"),
    (454, 456, "刘宋", "孝建", "Liu Song", "Xiaojian"), (457, 464, "刘宋", "大明", "Liu Song", "Daming"),
    (465, 471, "刘宋", "泰始", "Liu Song", "Taishi"), (473, 477, "刘宋", "元徽", "Liu Song", "Yuanhui"),
    (477, 479, "刘宋", "昇明", "Liu Song", "Shengming"),
    (479, 482, "南齐", "建元", "Southern Qi", "Jianyuan"), (483, 493, "南齐", "永明", "Southern Qi", "Yongming"),
    (494, 498, "南齐", "建武", "Southern Qi", "Jianwu"), (499, 501, "南齐", "永元", "Southern Qi", "Yongyuan"),
    (501, 502, "南齐", "中兴", "Southern Qi", "Zhongxing"),
    (502, 519, "梁", "天监", "Liang", "Tianjian"), (520, 527, "梁", "普通", "Liang", "Putong"),
    (527, 529, "梁", "大通", "Liang", "Datong"), (529, 534, "梁", "中大通", "Liang", "Zhongdatong"),
    (535, 546, "梁", "大同", "Liang", "Datong"), (547, 549, "梁", "太清", "Liang", "Taiqing"),
    (552, 555, "梁", "承圣", "Liang", "Chengsheng"), (555, 556, "梁", "绍泰", "Liang", "Shaotai"),
    (556, 557, "梁", "太平", "Liang", "Taiping"),
    (557, 559, "陈", "永定", "Chen", "Yongding"), (560, 566, "陈", "天嘉", "Chen", "Tianjia"),
    (566, 566, "陈", "天康", "Chen", "Tiankang"), (567, 568, "陈", "光大", "Chen", "Guangda"),
    (569, 582, "陈", "太建", "Chen", "Taijian"), (583, 586, "陈", "至德", "Chen", "Zhide"),
    (587, 589, "陈", "祯明", "Chen", "Zhenming"),
    # 北朝（主系）
    (386, 396, "北魏", "登国", "Northern Wei", "Dengguo"), (396, 398, "北魏", "皇始", "Northern Wei", "Huangshi"),
    (398, 404, "北魏", "天兴", "Northern Wei", "Tianxing"), (409, 413, "北魏", "永兴", "Northern Wei", "Yongxing"),
    (424, 428, "北魏", "始光", "Northern Wei", "Shiguang"), (440, 451, "北魏", "太平真君", "Northern Wei", "Taiping Zhenjun"),
    (452, 454, "北魏", "兴安", "Northern Wei", "Xing'an"), (455, 459, "北魏", "太安", "Northern Wei", "Tai'an"),
    (460, 465, "北魏", "和平", "Northern Wei", "Heping"), (471, 476, "北魏", "延兴", "Northern Wei", "Yanxing"),
    (477, 499, "北魏", "太和", "Northern Wei", "Taihe"), (500, 503, "北魏", "景明", "Northern Wei", "Jingming"),
    (504, 508, "北魏", "正始", "Northern Wei", "Zhengshi"), (508, 512, "北魏", "永平", "Northern Wei", "Yongping"),
    (512, 515, "北魏", "延昌", "Northern Wei", "Yanchang"), (516, 518, "北魏", "熙平", "Northern Wei", "Xiping"),
    (518, 520, "北魏", "神龟", "Northern Wei", "Shengui"), (520, 525, "北魏", "正光", "Northern Wei", "Zhengguang"),
    (525, 528, "北魏", "孝昌", "Northern Wei", "Xiaochang"), (528, 530, "北魏", "永安", "Northern Wei", "Yong'an"),
    (531, 532, "北魏", "中兴", "Northern Wei", "Zhongxing"), (532, 534, "北魏", "永熙", "Northern Wei", "Yongxi"),
    (534, 550, "东魏", "天平", "Eastern Wei", "Tianping"), (535, 551, "西魏", "大统", "Western Wei", "Datong"),
    (550, 559, "北齐", "天保", "Northern Qi", "Tianbao"), (560, 561, "北齐", "皇建", "Northern Qi", "Huangjian"),
    (562, 565, "北齐", "河清", "Northern Qi", "Heqing"), (565, 569, "北齐", "天统", "Northern Qi", "Tiantong"),
    (570, 576, "北齐", "武平", "Northern Qi", "Wuping"), (577, 577, "北齐", "承光", "Northern Qi", "Chengguang"),
    (557, 560, "北周", "武成", "Northern Zhou", "Wucheng"), (561, 565, "北周", "保定", "Northern Zhou", "Baoding"),
    (566, 572, "北周", "天和", "Northern Zhou", "Tianhe"), (572, 578, "北周", "建德", "Northern Zhou", "Jiande"),
    (579, 580, "北周", "大象", "Northern Zhou", "Daxiang"), (581, 581, "北周", "大定", "Northern Zhou", "Dading"),
)


def _gy(ce: int) -> int:
    return ce + 1046 if ce > 0 else 1046 + ce


def parallel_for_year(year: int) -> list[dict]:
    best: dict[str, tuple] = {}
    for a, b, rz, ez, ren, een in PARALLEL_REIGN_SPANS:
        start, end = _gy(a), _gy(b)
        if start <= year <= end and (rz not in best or start > best[rz][0]):
            best[rz] = (start, ez, ren, een)
    out = []
    for rz, (start, ez, ren, een) in best.items():
        n = year - start + 1
        label = ez + ("元年" if n == 1 else str(n) + "年")
        out.append({"regime": rz, "reign": label, "regimeEn": ren,
                    "reignEn": f"{een}, Year {n}"})
    return out
