"""年号纪年表：唐、五代、宋、辽金西夏、元、明、清。

年份为公历；``game_year`` = 公元 + 1046（公元前为 1046 - 公元前年）。
同一政权内年号重叠/改元频繁，本表只做主纪年；不替代考据。
"""
from __future__ import annotations
from typing import Tuple

# (start CE, end CE, dynasty_zh, reign_zh, dynasty_en, reign_en)
REIGN_SPANS_CE: Tuple[Tuple[int, int, str, str, str, str], ...] = (
    # 隋（以统一年 589 起，避免与南北朝重叠）
    (589, 604, "隋", "开皇", "Sui", "Kaihuang"), (604, 617, "隋", "大业", "Sui", "Daye"),
    # 唐
    (618, 626, "唐", "武德", "Tang", "Wude"), (627, 649, "唐", "贞观", "Tang", "Zhenguan"),
    (650, 683, "唐", "永徽", "Tang", "Yonghui"), (684, 684, "唐", "嗣圣", "Tang", "Sisheng"),
    (684, 690, "唐", "文明", "Tang", "Wenming"), (690, 704, "唐", "天授", "Tang", "Tianshou"),
    (705, 709, "唐", "神龙", "Tang", "Shenlong"), (710, 711, "唐", "景云", "Tang", "Jingyun"),
    (712, 755, "唐", "开元", "Tang", "Kaiyuan"), (756, 762, "唐", "至德", "Tang", "Zhide"),
    (763, 779, "唐", "宝应", "Tang", "Baoying"), (780, 804, "唐", "建中", "Tang", "Jianzhong"),
    (805, 805, "唐", "永贞", "Tang", "Yongzhen"), (806, 820, "唐", "元和", "Tang", "Yuanhe"),
    (821, 824, "唐", "长庆", "Tang", "Changqing"), (825, 826, "唐", "宝历", "Tang", "Baoli"),
    (827, 835, "唐", "大和", "Tang", "Taihe"), (836, 840, "唐", "开成", "Tang", "Kaicheng"),
    (841, 846, "唐", "会昌", "Tang", "Huichang"), (847, 859, "唐", "大中", "Tang", "Dazhong"),
    (860, 873, "唐", "咸通", "Tang", "Xiantong"), (874, 888, "唐", "乾符", "Tang", "Qianfu"),
    (889, 904, "唐", "龙纪", "Tang", "Longji"), (905, 907, "唐", "天祐", "Tang", "Tianyou"),
    # 五代（主系）
    (907, 910, "后梁", "开平", "Later Liang", "Kaiping"), (911, 912, "后梁", "乾化", "Later Liang", "Qianhua"),
    (913, 923, "后梁", "贞明", "Later Liang", "Zhenming"), (923, 925, "后唐", "同光", "Later Tang", "Tongguang"),
    (926, 933, "后唐", "天成", "Later Tang", "Tiancheng"), (934, 936, "后唐", "清泰", "Later Tang", "Qingtai"),
    (936, 943, "后晋", "天福", "Later Jin", "Tianfu"), (944, 946, "后晋", "开运", "Later Jin", "Kaiyun"),
    (947, 950, "后汉", "天福", "Later Han", "Tianfu"), (951, 960, "后周", "显德", "Later Zhou", "Xiande"),
    # 北宋
    (960, 963, "北宋", "建隆", "Northern Song", "Jianlong"), (964, 975, "北宋", "乾德", "Northern Song", "Qiande"),
    (976, 983, "北宋", "太平兴国", "Northern Song", "Taiping Xingguo"), (984, 987, "北宋", "雍熙", "Northern Song", "Yongxi"),
    (988, 989, "北宋", "端拱", "Northern Song", "Duangong"), (990, 994, "北宋", "淳化", "Northern Song", "Chunhua"),
    (995, 997, "北宋", "至道", "Northern Song", "Zhidao"), (998, 1003, "北宋", "咸平", "Northern Song", "Xianping"),
    (1004, 1007, "北宋", "景德", "Northern Song", "Jingde"), (1008, 1016, "北宋", "大中祥符", "Northern Song", "Dazhong Xiangfu"),
    (1017, 1021, "北宋", "天禧", "Northern Song", "Tianxi"), (1022, 1022, "北宋", "乾兴", "Northern Song", "Qianxing"),
    (1023, 1032, "北宋", "天圣", "Northern Song", "Tiansheng"), (1033, 1033, "北宋", "明道", "Northern Song", "Mingdao"),
    (1034, 1037, "北宋", "景祐", "Northern Song", "Jingyou"), (1038, 1040, "北宋", "宝元", "Northern Song", "Baoyuan"),
    (1041, 1048, "北宋", "庆历", "Northern Song", "Qingli"), (1049, 1053, "北宋", "皇祐", "Northern Song", "Huangyou"),
    (1054, 1056, "北宋", "至和", "Northern Song", "Zhihe"), (1057, 1063, "北宋", "嘉祐", "Northern Song", "Jiayou"),
    (1064, 1067, "北宋", "治平", "Northern Song", "Zhiping"), (1068, 1077, "北宋", "熙宁", "Northern Song", "Xining"),
    (1078, 1085, "北宋", "元丰", "Northern Song", "Yuanfeng"), (1086, 1093, "北宋", "元祐", "Northern Song", "Yuanyou"),
    (1094, 1097, "北宋", "绍圣", "Northern Song", "Shaosheng"), (1098, 1100, "北宋", "元符", "Northern Song", "Yuanfu"),
    (1101, 1101, "北宋", "建中靖国", "Northern Song", "Jianzhong Jingguo"), (1102, 1106, "北宋", "崇宁", "Northern Song", "Chongning"),
    (1107, 1110, "北宋", "大观", "Northern Song", "Daguan"), (1111, 1117, "北宋", "政和", "Northern Song", "Zhenghe"),
    (1118, 1118, "北宋", "重和", "Northern Song", "Chonghe"), (1119, 1125, "北宋", "宣和", "Northern Song", "Xuanhe"),
    (1126, 1127, "北宋", "靖康", "Northern Song", "Jingkang"),
    # 南宋
    (1127, 1130, "南宋", "建炎", "Southern Song", "Jianyan"), (1131, 1162, "南宋", "绍兴", "Southern Song", "Shaoxing"),
    (1163, 1164, "南宋", "隆兴", "Southern Song", "Longxing"), (1165, 1173, "南宋", "乾道", "Southern Song", "Qiandao"),
    (1174, 1189, "南宋", "淳熙", "Southern Song", "Chunxi"), (1190, 1194, "南宋", "绍熙", "Southern Song", "Shaoxi"),
    (1195, 1200, "南宋", "庆元", "Southern Song", "Qingyuan"), (1201, 1204, "南宋", "嘉泰", "Southern Song", "Jiatai"),
    (1205, 1207, "南宋", "开禧", "Southern Song", "Kaiyuan"), (1208, 1224, "南宋", "嘉定", "Southern Song", "Jiading"),
    (1225, 1227, "南宋", "宝庆", "Southern Song", "Baoqing"), (1228, 1233, "南宋", "绍定", "Southern Song", "Shaoding"),
    (1234, 1236, "南宋", "端平", "Southern Song", "Duanping"), (1237, 1240, "南宋", "嘉熙", "Southern Song", "Jiaxi"),
    (1241, 1252, "南宋", "淳祐", "Southern Song", "Chunyou"), (1253, 1258, "南宋", "宝祐", "Southern Song", "Baoyou"),
    (1259, 1259, "南宋", "开庆", "Southern Song", "Kaiqing"), (1260, 1264, "南宋", "景定", "Southern Song", "Jingding"),
    (1265, 1274, "南宋", "咸淳", "Southern Song", "Xianchun"), (1275, 1276, "南宋", "德祐", "Southern Song", "Deyou"),
    (1276, 1278, "南宋", "景炎", "Southern Song", "Jingyan"), (1279, 1279, "南宋", "祥兴", "Southern Song", "Xiangxing"),
    # 元
    (1271, 1294, "元", "至元", "Yuan", "Zhiyuan"), (1295, 1297, "元", "元贞", "Yuan", "Yuanzhen"),
    (1298, 1307, "元", "大德", "Yuan", "Dade"), (1308, 1311, "元", "至大", "Yuan", "Zhida"),
    (1312, 1320, "元", "皇庆", "Yuan", "Huangqing"), (1321, 1323, "元", "至治", "Yuan", "Zhizhi"),
    (1324, 1328, "元", "泰定", "Yuan", "Taiding"), (1329, 1330, "元", "天历", "Yuan", "Tianli"),
    (1331, 1333, "元", "至顺", "Yuan", "Zhishun"), (1333, 1333, "元", "元统", "Yuan", "Yuantong"),
    (1334, 1340, "元", "至元", "Yuan", "Zhiyuan"), (1341, 1368, "元", "至正", "Yuan", "Zhizheng"),
    # 明（与 calendar 现有表互补；保持主年号）
    (1368, 1398, "明", "洪武", "Ming", "Hongwu"), (1399, 1402, "明", "建文", "Ming", "Jianwen"),
    (1403, 1424, "明", "永乐", "Ming", "Yongle"), (1425, 1425, "明", "洪熙", "Ming", "Hongxi"),
    (1426, 1435, "明", "宣德", "Ming", "Xuande"), (1436, 1449, "明", "正统", "Ming", "Zhengtong"),
    (1450, 1456, "明", "景泰", "Ming", "Jingtai"), (1457, 1464, "明", "天顺", "Ming", "Tianshun"),
    (1465, 1487, "明", "成化", "Ming", "Chenghua"), (1488, 1505, "明", "弘治", "Ming", "Hongzhi"),
    (1506, 1521, "明", "正德", "Ming", "Zhengde"), (1522, 1566, "明", "嘉靖", "Ming", "Jiajing"),
    (1567, 1572, "明", "隆庆", "Ming", "Longqing"), (1573, 1620, "明", "万历", "Ming", "Wanli"),
    (1621, 1627, "明", "天启", "Ming", "Tianqi"), (1628, 1644, "明", "崇祯", "Ming", "Chongzhen"),
    # 清
    (1644, 1661, "清", "顺治", "Qing", "Shunzhi"), (1662, 1722, "清", "康熙", "Qing", "Kangxi"),
    (1723, 1735, "清", "雍正", "Qing", "Yongzheng"), (1736, 1795, "清", "乾隆", "Qing", "Qianlong"),
    (1796, 1820, "清", "嘉庆", "Qing", "Jiaqing"), (1821, 1850, "清", "道光", "Qing", "Daoguang"),
    (1851, 1861, "清", "咸丰", "Qing", "Xianfeng"), (1862, 1874, "清", "同治", "Qing", "Tongzhi"),
    (1875, 1908, "清", "光绪", "Qing", "Guangxu"), (1909, 1911, "清", "宣统", "Qing", "Xuantong"),
)


def gy(ce: int) -> int:
    return ce + 1046 if ce > 0 else 1046 + ce


def to_reigns() -> Tuple[Tuple[int, int, str, str, str, str], ...]:
    return tuple((gy(a), gy(b), dzh, rzh, den, ren) for a, b, dzh, rzh, den, ren in REIGN_SPANS_CE)
