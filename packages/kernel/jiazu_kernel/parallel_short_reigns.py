"""并立政权短年号补编（不足整年或仅数月的改元）。"""
from __future__ import annotations
from typing import Tuple

# (start CE, end CE, regime_zh, era_zh, regime_en, era_en)
SHORT_SPANS: Tuple[Tuple[int, int, str, str, str, str], ...] = (
    # 东吴
    (252, 252, "东吴", "神凤", "Eastern Wu", "Shenfeng"), (264, 265, "东吴", "元兴", "Eastern Wu", "Yuanxing"),
    (265, 266, "东吴", "甘露", "Eastern Wu", "Ganlu"),
    # 西晋
    (290, 290, "西晋", "太熙", "Western Jin", "Taixi"), (290, 290, "西晋", "永熙", "Western Jin", "Yongxi"),
    (291, 291, "西晋", "永平", "Western Jin", "Yongping"), (301, 302, "西晋", "永宁", "Western Jin", "Yongning"),
    (302, 303, "西晋", "太安", "Western Jin", "Tai'an"), (304, 304, "西晋", "永安", "Western Jin", "Yong'an"),
    (304, 304, "西晋", "建武", "Western Jin", "Jianwu"), (306, 306, "西晋", "光熙", "Western Jin", "Guangxi"),
    # 东晋
    (322, 322, "东晋", "永昌", "Eastern Jin", "Yongchang"), (343, 344, "东晋", "建元", "Eastern Jin", "Jianyuan"),
    (362, 362, "东晋", "隆和", "Eastern Jin", "Longhe"), (363, 365, "东晋", "兴宁", "Eastern Jin", "Xingning"),
    (371, 372, "东晋", "咸安", "Eastern Jin", "Xian'an"), (373, 375, "东晋", "宁康", "Eastern Jin", "Ningkang"),
    (402, 404, "东晋", "元兴", "Eastern Jin", "Yuanxing"),
    # 刘宋
    (423, 424, "刘宋", "景平", "Liu Song", "Jingping"), (465, 465, "刘宋", "永光", "Liu Song", "Yongguang"),
    (465, 465, "刘宋", "景和", "Liu Song", "Jinghe"), (472, 472, "刘宋", "泰豫", "Liu Song", "Taiyu"),
    # 南齐
    (494, 494, "南齐", "隆昌", "Southern Qi", "Longchang"), (494, 494, "南齐", "延兴", "Southern Qi", "Yanxing"),
    (498, 498, "南齐", "永泰", "Southern Qi", "Yongtai"),
    # 梁
    (555, 556, "梁", "天成", "Liang", "Tiancheng"), (557, 557, "梁", "太平", "Liang", "Taiping"),
    # 陈
    (566, 566, "陈", "天康", "Chen", "Tiankang"), (567, 568, "陈", "光大", "Chen", "Guangda"),
    # 北魏
    (414, 416, "北魏", "神瑞", "Northern Wei", "Shenrui"), (428, 431, "北魏", "神䴥", "Northern Wei", "Shenjia"),
    (432, 435, "北魏", "延和", "Northern Wei", "Yanhe"), (451, 452, "北魏", "正平", "Northern Wei", "Zhengping"),
    (454, 455, "北魏", "兴光", "Northern Wei", "Xingguang"), (466, 467, "北魏", "天安", "Northern Wei", "Tian'an"),
    (467, 471, "北魏", "皇兴", "Northern Wei", "Huangxing"), (476, 476, "北魏", "承明", "Northern Wei", "Chengming"),
    (528, 528, "北魏", "武泰", "Northern Wei", "Wutai"), (528, 528, "北魏", "建义", "Northern Wei", "Jianyi"),
    (531, 531, "北魏", "普泰", "Northern Wei", "Putai"), (532, 532, "北魏", "太昌", "Northern Wei", "Taichang"),
    (532, 532, "北魏", "永兴", "Northern Wei", "Yongxing"),
    # 北齐
    (560, 560, "北齐", "乾明", "Northern Qi", "Qianming"), (560, 561, "北齐", "皇建", "Northern Qi", "Huangjian"),
    (561, 562, "北齐", "太宁", "Northern Qi", "Taining"), (576, 576, "北齐", "隆化", "Northern Qi", "Longhua"),
    (576, 576, "北齐", "德昌", "Northern Qi", "Dechang"),
    # 北周
    (578, 578, "北周", "宣政", "Northern Zhou", "Xuanzheng"), (579, 579, "北周", "大成", "Northern Zhou", "Dacheng"),
    # 辽
    (947, 947, "辽", "大同", "Liao", "Datong"), (947, 951, "辽", "天禄", "Liao", "Tianlu"),
    (1031, 1032, "辽", "景福", "Liao", "Jingfu"),
    # 金
    (1135, 1137, "金", "天会", "Jin", "Tianhui"), (1140, 1140, "金", "天眷", "Jin", "Tianjuan"),
    (1213, 1213, "金", "至宁", "Jin", "Zhining"), (1232, 1232, "金", "开兴", "Jin", "Kaixing"),
    # 十国
    (907, 910, "吴", "天祐", "Wu", "Tianyou"), (919, 921, "吴", "武义", "Wu", "Wuyi"),
    (921, 927, "吴", "顺义", "Wu", "Shunyi"), (927, 929, "吴", "乾贞", "Wu", "Qianzhen"),
    (929, 935, "吴", "大和", "Wu", "Dahe"), (935, 937, "吴", "天祚", "Wu", "Tianzuo"),
    (937, 943, "南唐", "昇元", "Southern Tang", "Shengyuan"), (958, 958, "南唐", "中兴", "Southern Tang", "Zhongxing"),
    (958, 958, "南唐", "交泰", "Southern Tang", "Jiaotai"),
    (907, 908, "吴越", "天宝", "Wuyue", "Tianbao"), (908, 912, "吴越", "凤历", "Wuyue", "Fengli"),
    (913, 915, "吴越", "乾化", "Wuyue", "Qianhua"), (915, 921, "吴越", "贞明", "Wuyue", "Zhenming"),
    (921, 923, "吴越", "龙德", "Wuyue", "Longde"), (924, 925, "吴越", "宝大", "Wuyue", "Baoda"),
    (926, 931, "吴越", "宝正", "Wuyue", "Baozheng"),
    (907, 910, "楚", "开平", "Chu", "Kaiping"), (911, 912, "楚", "乾化", "Chu", "Qianhua"),
    (913, 915, "楚", "贞明", "Chu", "Zhenming"), (916, 920, "楚", "龙德", "Chu", "Longde"),
    (921, 924, "楚", "同光", "Chu", "Tongguang"), (925, 926, "楚", "天成", "Chu", "Tiancheng"),
    (927, 929, "楚", "长兴", "Chu", "Changxing"), (930, 933, "楚", "应顺", "Chu", "Yingshun"),
)
