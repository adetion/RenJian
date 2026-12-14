"""内置「西周身份种子表」与陌生人模板（≥30 条）。

来源与口径（01 章 / 04 章）：
- 姓（别婚姻）：姬、姜、妫、姒、嬴、妘、妊、风、子。
- 氏（别贵贱）：以国/邑/官/字/谥为氏（04.3.2）。西周庶人多无氏，本表统一以「里名」为氏，
  保证 ``era_tag='pre_qin'`` 下氏非空（08.8.5 的 CHECK），也便于称名生成（04.3.3）。
- 生年 ``birth_gy`` 为**世界历游戏年**（game_year 0 = 西周元年 ≈ 前 1046）。
- 四元组 ``full_name|home_town|birth_gy|father_name`` 全表唯一（IDL 硬约束）。

这些记录是 P0 的「可玩种子」：真实人物（伯禽、太公望等）标 ``crowned``；
推定的小人物标 ``materialized``，``source_ref`` 注明「推定」。
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# 身份种子
# ---------------------------------------------------------------------------
# 字段：姓 / 氏 / 名 / 性别 / 生年(gy) / 籍贯 / 父名 / 等级 / 出处
IDENTITY_SEEDS: List[Dict[str, Any]] = [
    # —— 王室与公室（crowned：史册有名） ——
    dict(surname="姬", clan_name="周", given_name="诵", gender="male", birth_gy=0,
         home_town="宗周·镐京·丰邑", father_name="姬发", tier="crowned",
         source_kind="official_history", source_ref="《史记·周本纪》成王诵"),
    dict(surname="姬", clan_name="周", given_name="钊", gender="male", birth_gy=12,
         home_town="宗周·镐京·丰邑", father_name="姬诵", tier="crowned",
         source_kind="official_history", source_ref="《史记·周本纪》康王钊"),
    dict(surname="姬", clan_name="周", given_name="瑕", gender="male", birth_gy=38,
         home_town="宗周·镐京·丰邑", father_name="姬钊", tier="crowned",
         source_kind="official_history", source_ref="《史记·周本纪》昭王瑕"),
    dict(surname="姬", clan_name="鲁", given_name="伯禽", gender="male", birth_gy=-6,
         home_town="鲁·曲阜", father_name="姬旦", tier="crowned",
         source_kind="official_history", source_ref="《史记·鲁周公世家》"),
    dict(surname="姬", clan_name="鲁", given_name="酋", gender="male", birth_gy=10,
         home_town="鲁·曲阜", father_name="伯禽", tier="crowned",
         source_kind="official_history", source_ref="《史记·鲁周公世家》考公酋"),
    dict(surname="姜", clan_name="齐", given_name="伋", gender="male", birth_gy=2,
         home_town="齐·营丘", father_name="姜尚", tier="crowned",
         source_kind="official_history", source_ref="《史记·齐太公世家》丁公伋"),
    dict(surname="姜", clan_name="齐", given_name="得", gender="male", birth_gy=26,
         home_town="齐·营丘", father_name="姜伋", tier="crowned",
         source_kind="official_history", source_ref="《史记·齐太公世家》乙公得"),
    dict(surname="姬", clan_name="晋", given_name="虞", gender="male", birth_gy=4,
         home_town="晋·唐", father_name="姬诵", tier="crowned",
         source_kind="official_history", source_ref="《史记·晋世家》唐叔虞"),
    dict(surname="姬", clan_name="卫", given_name="封", gender="male", birth_gy=5,
         home_town="卫·朝歌", father_name="姬发", tier="crowned",
         source_kind="official_history", source_ref="《史记·卫康叔世家》"),
    dict(surname="子", clan_name="宋", given_name="武", gender="male", birth_gy=3,
         home_town="宋·商丘", father_name="子启", tier="crowned",
         source_kind="official_history", source_ref="《史记·宋微子世家》"),
    dict(surname="妫", clan_name="陈", given_name="满", gender="male", birth_gy=1,
         home_town="陈·宛丘", father_name="妫阏父", tier="crowned",
         source_kind="official_history", source_ref="《史记·陈杞世家》陈胡公满"),
    dict(surname="姒", clan_name="杞", given_name="甸", gender="male", birth_gy=8,
         home_town="杞·雍丘", father_name="姒维", tier="crowned",
         source_kind="official_history", source_ref="《史记·陈杞世家》杞东楼公"),
    dict(surname="嬴", clan_name="秦", given_name="大骆", gender="male", birth_gy=20,
         home_town="秦·西垂", father_name="嬴中潏", tier="crowned",
         source_kind="official_history", source_ref="《史记·秦本纪》（推定年代）"),
    dict(surname="妘", clan_name="郐", given_name="求", gender="male", birth_gy=14,
         home_town="郐·郐邑", father_name="妘某", tier="crowned",
         source_kind="local_gazetteer", source_ref="《国语·郑语》（推定）"),
    dict(surname="风", clan_name="宿", given_name="叔", gender="male", birth_gy=18,
         home_town="宿·宿邑", father_name="风某", tier="crowned",
         source_kind="local_gazetteer", source_ref="《左传》僖公二十一年（推定）"),
    dict(surname="妊", clan_name="薛", given_name="轸", gender="male", birth_gy=22,
         home_town="薛·薛邑", father_name="妊某", tier="crowned",
         source_kind="local_gazetteer", source_ref="《左传》隐公十一年（推定）"),
    # —— 卿大夫与家臣（crowned / materialized 混合） ——
    dict(surname="姬", clan_name="召", given_name="奭", gender="male", birth_gy=-8,
         home_town="宗周·镐京·召邑", father_name="姬某", tier="crowned",
         source_kind="official_history", source_ref="《史记·燕召公世家》"),
    dict(surname="姬", clan_name="毕", given_name="高", gender="male", birth_gy=-4,
         home_town="宗周·镐京·毕邑", father_name="姬某", tier="crowned",
         source_kind="official_history", source_ref="《史记·魏世家》（推定）"),
    dict(surname="姬", clan_name="荣", given_name="伯", gender="male", birth_gy=6,
         home_town="宗周·镐京·荣邑", father_name="姬某", tier="materialized",
         source_kind="bronze_inscription", source_ref="荣伯簋铭（推定）"),
    dict(surname="姬", clan_name="单", given_name="仲", gender="male", birth_gy=16,
         home_town="宗周·镐京·单邑", father_name="姬某", tier="materialized",
         source_kind="bronze_inscription", source_ref="单仲簋铭（推定）"),
    dict(surname="姜", clan_name="申", given_name="伯", gender="male", birth_gy=24,
         home_town="申·申邑", father_name="姜某", tier="materialized",
         source_kind="bronze_inscription", source_ref="申伯簋铭（推定）"),
    dict(surname="姒", clan_name="褒", given_name="仲", gender="female", birth_gy=10,
         home_town="褒·褒邑", father_name="姒某", tier="materialized",
         source_kind="local_gazetteer", source_ref="《国语·晋语》（推定）"),
    # —— 士与庶人（materialized：小人物显影） ——
    dict(surname="姬", clan_name="丰里", given_name="季", gender="male", birth_gy=9,
         home_town="宗周·镐京·丰邑·丰里", father_name="姬仲", tier="materialized",
         source_kind="bronze_inscription", source_ref="丰里某器铭（推定）"),
    dict(surname="姬", clan_name="丰里", given_name="仲", gender="male", birth_gy=15,
         home_town="宗周·镐京·丰邑·丰里", father_name="姬季", tier="materialized",
         source_kind="bronze_inscription", source_ref="丰里某器铭（推定）"),
    dict(surname="姜", clan_name="丰里", given_name="女", gender="female", birth_gy=12,
         home_town="宗周·镐京·丰邑·丰里", father_name="姜某", tier="materialized",
         source_kind="bronze_inscription", source_ref="丰里某器铭（推定）"),
    dict(surname="姜", clan_name="丰里", given_name="叔", gender="male", birth_gy=21,
         home_town="宗周·镐京·丰邑·丰里", father_name="姜女父", tier="materialized",
         source_kind="bronze_inscription", source_ref="丰里某器铭（推定）"),
    dict(surname="姬", clan_name="成周", given_name="辛", gender="male", birth_gy=7,
         home_town="成周·洛邑·成周里", father_name="姬某", tier="materialized",
         source_kind="bronze_inscription", source_ref="成周里某器铭（推定）"),
    dict(surname="妫", clan_name="成周", given_name="丁", gender="female", birth_gy=13,
         home_town="成周·洛邑·成周里", father_name="妫某", tier="materialized",
         source_kind="bronze_inscription", source_ref="成周里某器铭（推定）"),
    dict(surname="嬴", clan_name="西垂", given_name="己", gender="male", birth_gy=19,
         home_town="秦·西垂·西垂里", father_name="嬴某", tier="materialized",
         source_kind="archaeology", source_ref="西垂某器（推定）"),
    dict(surname="姬", clan_name="曲阜", given_name="癸", gender="male", birth_gy=11,
         home_town="鲁·曲阜·曲阜里", father_name="姬某", tier="materialized",
         source_kind="bronze_inscription", source_ref="曲阜某器铭（推定）"),
    dict(surname="姜", clan_name="营丘", given_name="甲", gender="male", birth_gy=17,
         home_town="齐·营丘·营丘里", father_name="姜某", tier="materialized",
         source_kind="bronze_inscription", source_ref="营丘某器铭（推定）"),
    dict(surname="姒", clan_name="雍丘", given_name="乙", gender="female", birth_gy=23,
         home_town="杞·雍丘·雍丘里", father_name="姒某", tier="materialized",
         source_kind="bronze_inscription", source_ref="雍丘某器铭（推定）"),
    dict(surname="子", clan_name="商丘", given_name="丙", gender="male", birth_gy=25,
         home_town="宋·商丘·商丘里", father_name="子某", tier="materialized",
         source_kind="bronze_inscription", source_ref="商丘某器铭（推定）"),
    dict(surname="姬", clan_name="洛邑", given_name="戊", gender="male", birth_gy=27,
         home_town="成周·洛邑·洛邑里", father_name="姬某", tier="materialized",
         source_kind="bronze_inscription", source_ref="洛邑某器铭（推定）"),
    dict(surname="妘", clan_name="郐邑", given_name="敬", gender="female", birth_gy=29,
         home_town="郐·郐邑·郐里", father_name="妘某", tier="materialized",
         source_kind="local_gazetteer", source_ref="《国语》（推定）"),
    dict(surname="姜", clan_name="申邑", given_name="姜", gender="female", birth_gy=31,
         home_town="申·申邑·申里", father_name="姜伯", tier="materialized",
         source_kind="bronze_inscription", source_ref="申氏器铭（推定）"),
    dict(surname="姬", clan_name="晋里", given_name="叔", gender="male", birth_gy=33,
         home_town="晋·唐·晋里", father_name="姬某", tier="materialized",
         source_kind="bronze_inscription", source_ref="晋地某器铭（推定）"),
]


def quad_hash(full_name: str, home_town: str, birth_gy: int, father_name: str) -> str:
    """四元组哈希：IDL 唯一性的 DB 兜底键（08.8.4 U1）。"""
    raw = "{}|{}|{}|{}".format(full_name, home_town, int(birth_gy), father_name or "")
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def full_name_of(seed: Dict[str, Any]) -> str:
    """称名口径（04.3.3）：西周贵族男称「氏+名」，女称「姓+名」。"""
    if seed["gender"] == "female":
        return "{}{}".format(seed["surname"], seed["given_name"])
    clan = seed.get("clan_name") or ""
    return "{}{}".format(clan, seed["given_name"]) if clan else seed["given_name"]



# ---------------------------------------------------------------------------
# 多时代种子池（P1.7 占位：待 IDL 史实校订后替换）
# 口径：非先秦姓=氏（08.8.5 CHECK）；出生年落在各时代档内。
# ---------------------------------------------------------------------------
IDENTITY_SEEDS.extend([
    # 汉魏（era_tag=han_wei，gy 825–1465）
    dict(surname="李", clan_name="李", given_name="禾", gender="male", birth_gy=900,
         home_town="京兆·长安", father_name="李安", tier="presumed", era_tag="han_wei",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="王", clan_name="王", given_name="仲", gender="male", birth_gy=980,
         home_town="河南·洛阳", father_name="王顺", tier="presumed", era_tag="han_wei",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="张", clan_name="张", given_name="阿", gender="female", birth_gy=1040,
         home_town="河南·洛阳", father_name="张平", tier="presumed", era_tag="han_wei",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="赵", clan_name="赵", given_name="季", gender="male", birth_gy=1120,
         home_town="京兆·长安", father_name="赵崇", tier="presumed", era_tag="han_wei",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="刘", clan_name="刘", given_name="安", gender="male", birth_gy=1230,
         home_town="颍川·许县", father_name="刘德", tier="presumed", era_tag="han_wei",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="陈", clan_name="陈", given_name="妪", gender="female", birth_gy=1300,
         home_town="魏郡·邺", father_name="陈显", tier="presumed", era_tag="han_wei",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    # 唐宋（era_tag=tang_song，gy 1466–2324）
    dict(surname="崔", clan_name="崔", given_name="衡", gender="male", birth_gy=1520,
         home_town="京兆·长安", father_name="崔珪", tier="presumed", era_tag="tang_song",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="卢", clan_name="卢", given_name="媛", gender="female", birth_gy=1600,
         home_town="河南·洛阳", father_name="卢正", tier="presumed", era_tag="tang_song",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="郑", clan_name="郑", given_name="虔", gender="male", birth_gy=1700,
         home_town="淮南·扬州", father_name="郑元", tier="presumed", era_tag="tang_song",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="裴", clan_name="裴", given_name="柔", gender="female", birth_gy=1800,
         home_town="京兆·长安", father_name="裴济", tier="presumed", era_tag="tang_song",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="柳", clan_name="柳", given_name="宗", gender="male", birth_gy=2000,
         home_town="东京·汴梁", father_name="柳明", tier="presumed", era_tag="tang_song",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="韦", clan_name="韦", given_name="娘", gender="female", birth_gy=2200,
         home_town="两浙·临安", father_name="韦远", tier="presumed", era_tag="tang_song",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    # 明清（era_tag=ming_qing，gy 2325–2957）
    dict(surname="张", clan_name="张", given_name="诚", gender="male", birth_gy=2400,
         home_town="应天·南京", father_name="张本", tier="presumed", era_tag="ming_qing",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="王", clan_name="王", given_name="贞", gender="female", birth_gy=2500,
         home_town="顺天·北京", father_name="王朴", tier="presumed", era_tag="ming_qing",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="李", clan_name="李", given_name="儒", gender="male", birth_gy=2600,
         home_town="苏州·吴县", father_name="李敬", tier="presumed", era_tag="ming_qing",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="刘", clan_name="刘", given_name="氏", gender="female", birth_gy=2700,
         home_town="顺天·北京", father_name="刘安", tier="presumed", era_tag="ming_qing",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="陈", clan_name="陈", given_name="济", gender="male", birth_gy=2800,
         home_town="广州·番禺", father_name="陈厚", tier="presumed", era_tag="ming_qing",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="杨", clan_name="杨", given_name="安", gender="female", birth_gy=2900,
         home_town="松江·上海", father_name="杨素", tier="presumed", era_tag="ming_qing",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    # 现代（era_tag=modern，gy 2958+；2026 ≈ gy 3072）
    dict(surname="周", clan_name="周", given_name="宁", gender="female", birth_gy=3000,
         home_town="上海", father_name="周平", tier="presumed", era_tag="modern",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="吴", clan_name="吴", given_name="川", gender="male", birth_gy=3020,
         home_town="成都", father_name="吴安", tier="presumed", era_tag="modern",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="郑", clan_name="郑", given_name="禾", gender="female", birth_gy=3040,
         home_town="广州", father_name="郑立", tier="presumed", era_tag="modern",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="孙", clan_name="孙", given_name="明", gender="male", birth_gy=3050,
         home_town="北京", father_name="孙远", tier="presumed", era_tag="modern",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="钱", clan_name="钱", given_name="多", gender="female", birth_gy=3060,
         home_town="杭州", father_name="钱塘", tier="presumed", era_tag="modern",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
    dict(surname="许", clan_name="许", given_name="知", gender="male", birth_gy=3070,
         home_town="武汉", father_name="许文", tier="presumed", era_tag="modern",
         source_kind="seed", source_ref="P1 占位（待史实校订）"),
])


# ---------------------------------------------------------------------------
# 史实人物池（IDL 史实校订第一批；公版古籍为据，生年/父名可考）
# gy = 公元年 + 1045（gy0 = 前 1046）；先秦以外姓=氏（08.8.5 CHECK）。
# ---------------------------------------------------------------------------
IDENTITY_SEEDS.extend([
    # 汉魏
    dict(surname="刘", clan_name="刘", given_name="彻", gender="male", birth_gy=890,
         home_town="京兆·长安", father_name="刘启", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《史记·孝武本纪》《汉书·武帝纪》"),
    dict(surname="司马", clan_name="司马", given_name="迁", gender="male", birth_gy=901,
         home_town="左冯翊·夏阳", father_name="司马谈", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《史记·太史公自序》"),
    dict(surname="班", clan_name="班", given_name="固", gender="male", birth_gy=1077,
         home_town="扶风·安陵", father_name="班彪", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《后汉书·班固传》"),
    dict(surname="曹", clan_name="曹", given_name="操", gender="male", birth_gy=1200,
         home_town="沛国·谯县", father_name="曹嵩", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《三国志·武帝纪》"),
    dict(surname="诸葛", clan_name="诸葛", given_name="亮", gender="male", birth_gy=1226,
         home_town="琅琊·阳都", father_name="诸葛珪", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《三国志·诸葛亮传》"),
    # 唐宋
    dict(surname="李", clan_name="李", given_name="白", gender="male", birth_gy=1746,
         home_town="绵州·昌隆", father_name="李客", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《新唐书·李白传》"),
    dict(surname="杜", clan_name="杜", given_name="甫", gender="male", birth_gy=1757,
         home_town="河南·巩县", father_name="杜闲", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《旧唐书·杜甫传》"),
    dict(surname="苏", clan_name="苏", given_name="轼", gender="male", birth_gy=2082,
         home_town="眉州·眉山", father_name="苏洵", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《宋史·苏轼传》"),
    dict(surname="李", clan_name="李", given_name="清照", gender="female", birth_gy=2129,
         home_town="齐州·章丘", father_name="李格非", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《宋史·李格非传》（李清照生年据年谱）"),
    # 明清
    dict(surname="王", clan_name="王", given_name="守仁", gender="male", birth_gy=2517,
         home_town="绍兴府·余姚", father_name="王华", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《明史·王守仁传》"),
    dict(surname="李", clan_name="李", given_name="时珍", gender="male", birth_gy=2563,
         home_town="黄州府·蕲州", father_name="李言闻", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《明史·方技传》"),
    dict(surname="周", clan_name="周", given_name="树人", gender="male", birth_gy=2926,
         home_town="绍兴府·会稽", father_name="周伯宜", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《鲁迅自传》（公版）"),
])

# ---------------------------------------------------------------------------
# 刚性史实：史实人物生平事件（公版古籍；world game_year）
# ---------------------------------------------------------------------------
HISTORICAL_EVENTS: List[Dict[str, Any]] = [
    dict(name="刘彻", game_year=905, kind="ascend", title_zh="即皇帝位", title_en="Ascends the throne",
         source_ref="《汉书·武帝纪》建元元年（前141）"),
    dict(name="司马迁", game_year=947, kind="event", title_zh="李陵之祸", title_en="The Li Ling affair",
         source_ref="《史记·太史公自序》天汉二年（前99）"),
    dict(name="李白", game_year=1787, kind="event", title_zh="供奉翰林", title_en="Entered the Hanlin Academy",
         source_ref="《新唐书·李白传》天宝元年（742）"),
    dict(name="杜甫", game_year=1800, kind="event", title_zh="安史之乱", title_en="The An Lushan Rebellion",
         source_ref="《旧唐书·杜甫传》天宝十四载（755）"),
    dict(name="苏轼", game_year=2124, kind="exile", title_zh="乌台诗案", title_en="The Crow Terrace case",
         source_ref="《宋史·苏轼传》元丰二年（1079）"),
    dict(name="王守仁", game_year=2553, kind="event", title_zh="龙场悟道", title_en="Enlightenment at Longchang",
         source_ref="《明史·王守仁传》正德三年（1508）"),
    dict(name="武曌", game_year=1735, kind="ascend", title_zh="称帝改元", title_en="Proclaims herself emperor",
         source_ref="《旧唐书·则天皇后纪》天授元年（690）"),
    dict(name="蔡琰", game_year=1252, kind="event", title_zh="归汉", title_en="Returns to Han",
         source_ref="《后汉书·列女传》（约207）"),
    dict(name="孙思邈", game_year=1697, kind="event", title_zh="《千金要方》成书", title_en="Completes the Thousand Ducat Formulas",
         source_ref="《旧唐书·方伎传》（约652）"),
    dict(name="张骞", game_year=908, kind="event", title_zh="出使西域", title_en="Mission to the Western Regions",
         source_ref="《史记·大宛列传》建元二年（前138）"),
    dict(name="陈祎", game_year=1674, kind="event", title_zh="西行求法", title_en="Journey to the West",
         source_ref="《大慈恩寺三藏法师传》贞观三年（629）"),
    dict(name="徐弘祖", game_year=2652, kind="event", title_zh="远游考察", title_en="Begins his travels",
         source_ref="《徐霞客游记》万历三十五年（1607）"),
]

# ---------------------------------------------------------------------------
# 刚性史实：天下大事（与具体身份无关，按世界年份发生；公版史籍）
# ---------------------------------------------------------------------------
HISTORICAL_WORLD_EVENTS: List[Dict[str, Any]] = [
    dict(game_year=275, era_tag="pre_qin", title_zh="平王东迁", title_en="The Eastern Migration",
         source_ref="《史记·周本纪》"),
    dict(game_year=816, era_tag="pre_qin", title_zh="秦并六国", title_en="Qin unifies the realms",
         source_ref="《史记·秦始皇本纪》"),
    dict(game_year=2956, era_tag="ming_qing", title_zh="辛亥革命", title_en="The Xinhai Revolution",
         source_ref="《清史稿·宣统皇帝本纪》"),
    dict(game_year=2964, era_tag="modern", title_zh="五四运动", title_en="The May Fourth Movement",
         source_ref="《民国纪事》"),
    dict(game_year=2982, era_tag="modern", title_zh="抗日战争", title_en="The War of Resistance",
         source_ref="《民国纪事》"),
    dict(game_year=3023, era_tag="modern", title_zh="改革开放", title_en="Reform and Opening",
         source_ref="公开史事"),
    dict(game_year=3042, era_tag="modern", title_zh="香港回归", title_en="Hong Kong handover",
         source_ref="公开史事"),
]

# ---------------------------------------------------------------------------
# 刚性史实：史实人物卒年（公版古籍；world game_year）
# ---------------------------------------------------------------------------
HISTORICAL_DEATHS: List[Dict[str, Any]] = [
    dict(name="刘彻", game_year=959, source_ref="《汉书·武帝纪》后元二年（前87）"),
    dict(name="司马迁", game_year=960, source_ref="《汉书·司马迁传》（卒年约前86）"),
    dict(name="班固", game_year=1137, source_ref="《后汉书·班固传》永元四年（92）"),
    dict(name="曹操", game_year=1265, source_ref="《三国志·武帝纪》建安二十五年（220）"),
    dict(name="诸葛亮", game_year=1279, source_ref="《三国志·诸葛亮传》建兴十二年（234）"),
    dict(name="李白", game_year=1807, source_ref="《新唐书·李白传》宝应元年（762）"),
    dict(name="杜甫", game_year=1815, source_ref="《旧唐书·杜甫传》大历五年（770）"),
    dict(name="苏轼", game_year=2146, source_ref="《宋史·苏轼传》建中靖国元年（1101）"),
    dict(name="李清照", game_year=2200, source_ref="《宋史·李格非传》附（卒年约1155）"),
    dict(name="王守仁", game_year=2574, source_ref="《明史·王守仁传》嘉靖七年（1529）"),
    dict(name="李时珍", game_year=2638, source_ref="《明史·方技传》万历二十一年（1593）"),
    dict(name="周树人", game_year=2981, source_ref="《鲁迅年谱》1936年"),
    # 第二批史实人物（女性/工匠/医者）卒年
    dict(name="班昭", game_year=1165, source_ref="《后汉书·列女传》（约120）"),
    dict(name="蔡琰", game_year=1294, source_ref="《后汉书·列女传》（约249）"),
    dict(name="华佗", game_year=1253, source_ref="《三国志·华佗传》建安十三年（208）"),
    dict(name="张机", game_year=1264, source_ref="《伤寒杂病论》（约219）"),
    dict(name="孙思邈", game_year=1727, source_ref="《旧唐书·方伎传》永淳元年（682）"),
    dict(name="武曌", game_year=1750, source_ref="《旧唐书·则天皇后纪》神龙元年（705）"),
    dict(name="黄道婆", game_year=2375, source_ref="元·陶宗仪《南村辍耕录》（约1330）"),
    dict(name="谈允贤", game_year=2601, source_ref="《女医杂言》（约1556）"),
    dict(name="宋应星", game_year=2711, source_ref="《天工开物》（约1666）"),
    dict(name="秋瑾", game_year=2952, source_ref="《秋瑾集》（1907）"),
    # 第三批史实人物卒年
    dict(name="屈平", game_year=768, source_ref="《史记·屈原贾生列传》顷襄王二十一年（前278）"),
    dict(name="张骞", game_year=932, source_ref="《史记·大宛列传》（前114）"),
    dict(name="蔡伦", game_year=1166, source_ref="《后汉书·宦者列传》建光元年（121）"),
    dict(name="祖冲之", game_year=1545, source_ref="《南齐书·祖冲之传》永元二年（500）"),
    dict(name="陈祎", game_year=1709, source_ref="《大慈恩寺三藏法师传》麟德元年（664）"),
    dict(name="白居易", game_year=1891, source_ref="《旧唐书·白居易传》会昌六年（846）"),
    dict(name="沈括", game_year=2140, source_ref="《宋史·沈括传》绍圣二年（1095）"),
    dict(name="徐弘祖", game_year=2686, source_ref="《徐霞客游记》（1641）"),
    # 第四批（近代）卒年
    dict(name="詹天佑", game_year=2964, source_ref="《詹天佑评传》1919年"),
    dict(name="张謇", game_year=2971, source_ref="《张謇日记》1926年"),
    dict(name="蔡元培", game_year=2985, source_ref="《蔡元培自述》1940年"),
    dict(name="胡适", game_year=3007, source_ref="《胡适年谱》1962年"),
    dict(name="钱学森", game_year=3054, source_ref="公开年谱 2009年"),
    dict(name="邓稼先", game_year=3031, source_ref="公开年谱 1986年"),
    dict(name="袁隆平", game_year=3066, source_ref="公开年谱 2021年"),
    dict(name="华罗庚", game_year=3030, source_ref="公开年谱 1985年"),
]


# ---------------------------------------------------------------------------
# 史实人物池 · 第二批（女性/工匠/医者，公版古籍为据）
# ---------------------------------------------------------------------------
IDENTITY_SEEDS.extend([
    dict(surname="班", clan_name="班", given_name="昭", gender="female", birth_gy=1090,
         home_town="扶风·安陵", father_name="班彪", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《后汉书·列女传·曹世叔妻》"),
    dict(surname="蔡", clan_name="蔡", given_name="琰", gender="female", birth_gy=1222,
         home_town="陈留·圉县", father_name="蔡邕", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《后汉书·列女传·董祀妻》"),
    dict(surname="华", clan_name="华", given_name="佗", gender="male", birth_gy=1190,
         home_town="沛国·谯县", father_name="华某", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《三国志·华佗传》"),
    dict(surname="张", clan_name="张", given_name="机", gender="male", birth_gy=1195,
         home_town="南阳·涅阳", father_name="张某", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《伤寒杂病论·序》（张仲景自序）"),
    dict(surname="孙", clan_name="孙", given_name="思邈", gender="male", birth_gy=1626,
         home_town="京兆·华原", father_name="孙某", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《旧唐书·方伎传》"),
    dict(surname="武", clan_name="武", given_name="曌", gender="female", birth_gy=1669,
         home_town="并州·文水", father_name="武士彟", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《旧唐书·则天皇后纪》"),
    dict(surname="黄", clan_name="黄", given_name="道婆", gender="female", birth_gy=2290,
         home_town="松江·乌泥泾", father_name="黄某", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="元·陶宗仪《南村辍耕录》"),
    dict(surname="谈", clan_name="谈", given_name="允贤", gender="female", birth_gy=2506,
         home_town="常州·无锡", father_name="谈纲", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《女医杂言》（谈允贤自序）"),
    dict(surname="宋", clan_name="宋", given_name="应星", gender="male", birth_gy=2632,
         home_town="南昌·奉新", father_name="宋某", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《天工开物·序》"),
    dict(surname="秋", clan_name="秋", given_name="瑾", gender="female", birth_gy=2920,
         home_town="绍兴府·山阴", father_name="秋寿南", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《秋瑾集》（公版）"),
])


# ---------------------------------------------------------------------------
# 史实人物池 · 第三批（文学家/科学家/旅行家，公版古籍为据）
# ---------------------------------------------------------------------------
IDENTITY_SEEDS.extend([
    dict(surname="芈", clan_name="屈", given_name="平", gender="male", birth_gy=706,
         home_town="楚·秭归", father_name="屈伯庸", tier="crowned", era_tag="pre_qin",
         source_kind="official_history", source_ref="《史记·屈原贾生列传》"),
    dict(surname="张", clan_name="张", given_name="骞", gender="male", birth_gy=882,
         home_town="汉中·成固", father_name="张某", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《史记·大宛列传》"),
    dict(surname="蔡", clan_name="蔡", given_name="伦", gender="male", birth_gy=1108,
         home_town="桂阳·耒阳", father_name="蔡某", tier="crowned", era_tag="han_wei",
         source_kind="official_history", source_ref="《后汉书·宦者列传》"),
    dict(surname="祖", clan_name="祖", given_name="冲之", gender="male", birth_gy=1474,
         home_town="范阳·遒县", father_name="祖朔之", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《南齐书·祖冲之传》"),
    dict(surname="陈", clan_name="陈", given_name="祎", gender="male", birth_gy=1647,
         home_town="洛州·缑氏", father_name="陈惠", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《大慈恩寺三藏法师传》"),
    dict(surname="白", clan_name="白", given_name="居易", gender="male", birth_gy=1817,
         home_town="郑州·新郑", father_name="白季庚", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《旧唐书·白居易传》"),
    dict(surname="沈", clan_name="沈", given_name="括", gender="male", birth_gy=2076,
         home_town="杭州·钱塘", father_name="沈周", tier="crowned", era_tag="tang_song",
         source_kind="official_history", source_ref="《宋史·沈括传》"),
    dict(surname="徐", clan_name="徐", given_name="弘祖", gender="male", birth_gy=2632,
         home_town="常州·江阴", father_name="徐有勉", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《徐霞客游记》"),
])


# ---------------------------------------------------------------------------
# 史实人物池 · 第四批（近代科学家/教育家/实业家，公版史料）
# ---------------------------------------------------------------------------
IDENTITY_SEEDS.extend([
    dict(surname="詹", clan_name="詹", given_name="天佑", gender="male", birth_gy=2906,
         home_town="广州府·南海", father_name="詹兴洪", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《詹天佑评传》（公版史料）"),
    dict(surname="张", clan_name="张", given_name="謇", gender="male", birth_gy=2898,
         home_town="通州·海门", father_name="张彭年", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《张謇日记》（公版）"),
    dict(surname="蔡", clan_name="蔡", given_name="元培", gender="male", birth_gy=2913,
         home_town="绍兴府·山阴", father_name="蔡宝煜", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《蔡元培自述》（公版）"),
    dict(surname="胡", clan_name="胡", given_name="适", gender="male", birth_gy=2936,
         home_town="徽州府·绩溪", father_name="胡传", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="《胡适四十自述》（公版）"),
    dict(surname="钱", clan_name="钱", given_name="学森", gender="male", birth_gy=2956,
         home_town="杭州府·临安", father_name="钱均夫", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="公开传记（公版）"),
    dict(surname="邓", clan_name="邓", given_name="稼先", gender="male", birth_gy=2969,
         home_town="安庆府·怀宁", father_name="邓以蛰", tier="crowned", era_tag="modern",
         source_kind="official_history", source_ref="公开传记（公版）"),
    dict(surname="袁", clan_name="袁", given_name="隆平", gender="male", birth_gy=2975,
         home_town="北京", father_name="袁兴烈", tier="crowned", era_tag="modern",
         source_kind="official_history", source_ref="公开传记（公版）"),
    dict(surname="华", clan_name="华", given_name="罗庚", gender="male", birth_gy=2955,
         home_town="常州府·金坛", father_name="华瑞栋", tier="crowned", era_tag="ming_qing",
         source_kind="official_history", source_ref="公开传记（公版）"),
])

# ---------------------------------------------------------------------------
# 陌生人模板（16.3：NPC 陌生人即时显影）
# ---------------------------------------------------------------------------
STRANGER_TEMPLATES: List[Dict[str, str]] = [
    dict(label="一个挑担的年轻人", label_en="A young porter", hint="麻衣、草鞋，担子里有陶罐相碰的声响", hint_en="Hemp clothes, straw sandals; clay pots clink in his baskets"),
    dict(label="抱着孩子的妇人", label_en="A woman holding a child", hint="鬓边有汗，孩子在她怀里睡着了", hint_en="Sweat at her temples; the child sleeps in her arms"),
    dict(label="赶牛车的老者", label_en="An old man driving an ox cart", hint="车上是新割的粟，牛角上系着红布", hint_en="New-cut millet on the cart; red cloth tied to the ox's horns"),
    dict(label="背弓的猎户", label_en="A hunter with a bow", hint="腰间挂着两只野兔，靴上全是泥", hint_en="Two hares at his waist; mud all over his boots"),
    dict(label="在井边洗衣的少女", label_en="A girl washing clothes by the well", hint="一边捶衣一边哼着不成调的歌", hint_en="She beats the laundry and hums a tuneless song"),
    dict(label="穿短褐的工匠", label_en="A craftsman in a short jacket", hint="手上全是铜锈，袖口有火星烧的洞", hint_en="Copper rust on his hands; burn holes in his cuffs"),
    dict(label="从洛邑来的符节小吏", label_en="A petty officer from Luoyi", hint="腰间有铜符，说话带东都口音", hint_en="A bronze tally at his waist; an eastern-capital accent"),
    dict(label="卖盐的行商", label_en="A salt pedlar", hint="车上盖着席子，一路撒着白色的盐粒", hint_en="Mat-covered cart, white salt scattered along the road"),
    dict(label="扫街的里中老人", label_en="An old sweeper of the ward", hint="扫帚比人还高，见到谁都点头", hint_en="His broom is taller than he is; he nods to everyone"),
    dict(label="赶路的士人", label_en="A scholar on the road", hint="束发、佩剑，竹简从行囊里露出一角", hint_en="Hair bound, sword at his side; bamboo slips peek from his pack"),
    dict(label="牵马的少年", label_en="A boy leading a horse", hint="替主人牵马，眼睛却一直盯着你手里的饼", hint_en="Holds his master's horse, eyes fixed on the cake in your hand"),
    dict(label="避雨的母子", label_en="A mother and child sheltering from rain", hint="缩在屋檐最里侧，母亲把外裳盖在孩子身上", hint_en="Huddled deep under the eaves; the mother covers the child with her coat"),
    dict(label="送信的驿卒", label_en="A courier", hint="背上封泥未干的木牍，急得直跺脚", hint_en="A wooden tablet with wet clay seals on his back; stamping with impatience"),
    dict(label="乞食的流民", label_en="A beggar", hint="瘦得只剩眼睛是亮的，手里攥着一只破陶碗", hint_en="So thin only his eyes are bright; a cracked clay bowl in his hand"),
]

# ---------------------------------------------------------------------------
# 默认卷（P0 只跑第一卷；P1 由卷服务推进）
# ---------------------------------------------------------------------------
DEFAULT_VOLUMES: List[Dict[str, Any]] = [
    dict(
        id="vol_0001",
        seq=1,
        title_zh="成康之治",
        title_en="The Cheng-Kang Peace",
        start_game_year=0,
        end_game_year=6,
        state="live",
        era_label="成王—康王",
    ),
    dict(
        id="vol_0002",
        seq=2,
        title_zh="昭王南征",
        title_en="King Zhao's Southern Campaign",
        start_game_year=7,
        end_game_year=12,
        state="scheduled",
        era_label="昭王",
    ),
    dict(
        id="vol_0003",
        seq=3,
        title_zh="平王东迁",
        title_en="The Eastern Migration",
        start_game_year=275,
        end_game_year=282,
        state="scheduled",
        era_label="幽王—平王",
    ),
    dict(
        id="vol_0004",
        seq=4,
        title_zh="始皇统一",
        title_en="The First Emperor",
        start_game_year=816,
        end_game_year=825,
        state="scheduled",
        era_label="战国末—秦",
    ),
    dict(
        id="vol_0005",
        seq=5,
        title_zh="文景之治",
        title_en="The Rule of Wen and Jing",
        start_game_year=866,
        end_game_year=873,
        state="scheduled",
        era_label="西汉",
    ),
    dict(
        id="vol_0006",
        seq=6,
        title_zh="靖康",
        title_en="The Jingkang Incident",
        start_game_year=2172,
        end_game_year=2179,
        state="scheduled",
        era_label="两宋",
    ),
    dict(
        id="vol_0007",
        seq=7,
        title_zh="辛亥",
        title_en="The Xinhai Revolution",
        start_game_year=2957,
        end_game_year=2964,
        state="scheduled",
        era_label="清末民初",
    ),
    dict(
        id="vol_0008",
        seq=8,
        title_zh="五四",
        title_en="May Fourth",
        start_game_year=2965,
        end_game_year=2974,
        state="scheduled",
        era_label="民国",
    ),
    dict(
        id="vol_0009",
        seq=9,
        title_zh="抗战与内战",
        title_en="War and Civil War",
        start_game_year=2990,
        end_game_year=2999,
        state="scheduled",
        era_label="民国末",
    ),
    dict(
        id="vol_0010",
        seq=10,
        title_zh="当代",
        title_en="Contemporary",
        start_game_year=3023,
        end_game_year=3072,
        state="scheduled",
        era_label="现代",
    ),
]


WORLD_EVENTS = [
    dict(game_year=95, kind="drought", scope="zhouyuan", title_zh="大旱", title_en="Great Drought",
         summary_zh="宗周连月不雨，井泉渐涸，粟价腾贵。", summary_en="No rain for months around Zongzhou; wells dry and grain grows dear.",
         severity=0.5, effects={"wealth": -0.12, "health": -5}, source_ref="西周·推定灾异"),
    dict(game_year=118, kind="locust", scope="zhouyuan", title_zh="蝗灾", title_en="Locust Plague",
         summary_zh="秋蝗蔽野，禾稼被食，里中多有逃荒者。", summary_en="Locusts darken the fields; some households flee.",
         severity=0.35, effects={"wealth": -0.10, "health": -3}, source_ref="西周·推定灾异"),
    dict(game_year=132, kind="tax", scope="zhouyuan", title_zh="籍田之征", title_en="Levy of the Royal Fields",
         summary_zh="王命籍田，里中按户出丁、出粟。", summary_en="A royal levy calls up labour and grain by household.",
         severity=0.3, effects={"wealth": -0.10, "health": -2}, source_ref="西周·推定制度"),
    dict(game_year=145, kind="omen", scope="all", title_zh="孝王即位", title_en="King Xiao Ascends",
         summary_zh="孝王即位，天下更始，里门张了新告示。", summary_en="King Xiao takes the throne; new notices appear at the lane gate.",
         severity=0.1, effects={}, source_ref="《史记·周本纪》推定王年"),
    dict(game_year=150, kind="drought", scope="zhouyuan", title_zh="孝王六年大旱", title_en="Drought in the Sixth Year of King Xiao",
         summary_zh="夏大旱，丰镐之间井水减半，里中分水而饮。", summary_en="A summer drought halves the wells between Feng and Hao; water is rationed.",
         severity=0.55, effects={"wealth": -0.15, "health": -6}, source_ref="西周·推定灾异"),
    dict(game_year=155, kind="war", scope="all", title_zh="戎人来寇", title_en="Rong Raiders",
         summary_zh="西戎犯边，王师征发，畿内震动。", summary_en="Rong raiders strike the frontier; levies are called.",
         severity=0.4, effects={"wealth": -0.12, "health": -7}, source_ref="西周·推定边事"),
    dict(game_year=160, kind="festival", scope="all", title_zh="大有年", title_en="A Year of Plenty",
         summary_zh="秋收大熟，里中酿黍为酒，祭祖酬神。", summary_en="A rich harvest; millet wine and ancestral rites.",
         severity=0.05, effects={"wealth": 0.08, "health": 1}, source_ref="西周·推定年景"),
    dict(game_year=152, kind="tax", scope="zhouyuan", title_zh="籍田再征", title_en="Second Levy of the Royal Fields",
         summary_zh="王畿再征籍田，里中按户出丁，农时被占。", summary_en="A second royal levy takes labour from the fields.",
         severity=0.3, effects={"wealth": -0.08, "health": -2}, source_ref="西周·推定制度"),
    dict(game_year=157, kind="locust", scope="zhouyuan", title_zh="秋蝗", title_en="Autumn Locusts",
         summary_zh="秋蝗自东来，食禾稼，里中妇人持帚驱之。", summary_en="Autumn locusts come from the east; women beat them away with brooms.",
         severity=0.3, effects={"wealth": -0.10, "health": -2}, source_ref="西周·推定灾异"),
    dict(game_year=162, kind="drought", scope="zhouyuan", title_zh="春旱", title_en="Spring Drought",
         summary_zh="春旱不雨，井水浅了，里中相约节水。", summary_en="A dry spring; wells fall and the hamlet rations water.",
         severity=0.35, effects={"wealth": -0.07, "health": -3}, source_ref="西周·推定灾异"),
    dict(game_year=165, kind="war", scope="all", title_zh="王师伐戎", title_en="Royal Campaign against the Rong",
         summary_zh="王师西征，征发丁壮，里门贴出从军名录。", summary_en="A western campaign; levies are posted at the lane gate.",
         severity=0.4, effects={"wealth": -0.10, "health": -6}, source_ref="西周·推定边事"),
    dict(game_year=168, kind="festival", scope="all", title_zh="里社", title_en="Hamlet Earth Rite",
         summary_zh="里中春社，杀鸡为黍，老幼聚于社树之下。", summary_en="A spring earth rite; the hamlet gathers under the sacred tree.",
         severity=0.03, effects={"wealth": 0.03, "health": 2}, source_ref="西周·推定礼俗"),
    dict(game_year=172, kind="plague", scope="zhouyuan", title_zh="时疫", title_en="Seasonal Fever",
         summary_zh="入夏时疫，里中闭户，药肆门前排队。", summary_en="A summer fever; doors close and the apothecary has a queue.",
         severity=0.35, effects={"health": -5, "wealth": -0.05}, source_ref="西周·推定灾异"),
    dict(game_year=175, kind="omen", scope="all", title_zh="王巡西畿", title_en="Royal Progress",
         summary_zh="王巡西畿，沿途修桥补路，里中出丁迎候。", summary_en="A royal progress through the western domain; bridges and roads are repaired.",
         severity=0.1, effects={"wealth": -0.03, "health": -1}, source_ref="西周·推定制度"),
    dict(game_year=178, kind="tax", scope="zhouyuan", title_zh="军赋再增", title_en="War Levy Raised",
         summary_zh="边事未息，里中再增军赋，按户出粟出丁。", summary_en="The frontier persists; another levy of grain and labour.",
         severity=0.3, effects={"wealth": -0.09, "health": -2}, source_ref="西周·推定制度"),
    dict(game_year=181, kind="locust", scope="zhouyuan", title_zh="夏蝗", title_en="Summer Locusts",
         summary_zh="夏蝗蔽日，禾苗被食，里中掘沟焚蝗。", summary_en="Locusts blot the sun; ditches are dug and fires lit.",
         severity=0.4, effects={"wealth": -0.12, "health": -3}, source_ref="西周·推定灾异"),
    dict(game_year=185, kind="drought", scope="zhouyuan", title_zh="大旱", title_en="Great Drought",
         summary_zh="连月不雨，井泉枯竭，里中祷于社。", summary_en="Months without rain; wells fail and prayers are offered at the altar.",
         severity=0.55, effects={"wealth": -0.15, "health": -6}, source_ref="西周·推定灾异"),
    dict(game_year=190, kind="festival", scope="all", title_zh="秋社", title_en="Autumn Earth Rite",
         summary_zh="秋社报成，里中宰羊饮酒，婚聘多在此日。", summary_en="The autumn rite; a sheep is killed and marriages are discussed.",
         severity=0.02, effects={"health": 2, "wealth": 0.02}, source_ref="西周·推定礼俗"),
    dict(game_year=194, kind="war", scope="all", title_zh="王师东征", title_en="Eastern Campaign",
         summary_zh="王师东征，畿内征发，里门贴出从军名册。", summary_en="An eastern campaign; levies posted at the lane gate.",
         severity=0.45, effects={"wealth": -0.12, "health": -7}, source_ref="西周·推定边事"),
    dict(game_year=199, kind="plague", scope="zhouyuan", title_zh="秋疫", title_en="Autumn Fever",
         summary_zh="秋疫流行，里中闭户，死者葬于社外。", summary_en="An autumn fever; the dead are buried beyond the altar.",
         severity=0.4, effects={"health": -6, "wealth": -0.04}, source_ref="西周·推定灾异"),
    dict(game_year=204, kind="festival", scope="all", title_zh="大有年", title_en="Year of Plenty",
         summary_zh="风调雨顺，粟满仓廪，里中宴饮相庆。", summary_en="Good weather and full granaries; the hamlet feasts.",
         severity=0.02, effects={"wealth": 0.10, "health": 2}, source_ref="西周·推定年景"),
    dict(game_year=209, kind="omen", scope="all", title_zh="星孛于东", title_en="A Comet in the East",
         summary_zh="有星孛于东方，里中夜聚观天，老者说主兵。", summary_en="A comet in the east; elders say it portends war.",
         severity=0.15, effects={"health": -1}, source_ref="西周·推定天象"),
    dict(game_year=214, kind="tax", scope="zhouyuan", title_zh="籍田三征", title_en="Third Field Levy",
         summary_zh="王命三籍田，里中丁壮尽出，妇孺送饭。", summary_en="A third field levy; women and children bring food to the fields.",
         severity=0.35, effects={"wealth": -0.10, "health": -3}, source_ref="西周·推定制度"),
    dict(game_year=220, kind="drought", scope="zhouyuan", title_zh="春旱", title_en="Spring Drought",
         summary_zh="春旱不雨，播种失时，里中分水灌田。", summary_en="A dry spring delays sowing; water is shared for the fields.",
         severity=0.35, effects={"wealth": -0.08, "health": -2}, source_ref="西周·推定灾异"),
    dict(game_year=225, kind="war", scope="all", title_zh="西戎再犯", title_en="Rong Raids Again",
         summary_zh="西戎再犯畿西，王师迎战，里中征丁。", summary_en="Rong raiders strike the western marches again; levies are called.",
         severity=0.45, effects={"wealth": -0.12, "health": -6}, source_ref="西周·推定边事"),
    dict(game_year=229, kind="tax", scope="zhouyuan", title_zh="籍田四征", title_en="Fourth Field Levy",
         summary_zh="王命四籍田，里中丁壮疲于路。", summary_en="A fourth field levy; the hamlet's men are worn by the roads.",
         severity=0.35, effects={"wealth": -0.09, "health": -3}, source_ref="西周·推定制度"),
    dict(game_year=233, kind="locust", scope="zhouyuan", title_zh="蝗蝻", title_en="Locust Brood",
         summary_zh="蝗蝻生于野，里中掘沟焚之，烟气数日不散。", summary_en="Locust broods rise in the fields; smoke hangs for days.",
         severity=0.35, effects={"wealth": -0.10, "health": -3}, source_ref="西周·推定灾异"),
    dict(game_year=237, kind="festival", scope="all", title_zh="尝新", title_en="First Harvest",
         summary_zh="新粟登场，里中荐新于祖，先尝后食。", summary_en="New millet is offered to the ancestors before eating.",
         severity=0.02, effects={"health": 2, "wealth": 0.03}, source_ref="西周·推定礼俗"),
    dict(game_year=242, kind="plague", scope="zhouyuan", title_zh="大疫", title_en="Great Fever",
         summary_zh="大疫行于里中，闭户者众，医者不足。", summary_en="A great fever; doors close and physicians are few.",
         severity=0.5, effects={"health": -8, "wealth": -0.06}, source_ref="西周·推定灾异"),
    dict(game_year=247, kind="drought", scope="zhouyuan", title_zh="大旱", title_en="Great Drought",
         summary_zh="连岁少雨，井泉枯，里中祷社求雨。", summary_en="Years of little rain; wells dry and the hamlet prays for rain.",
         severity=0.55, effects={"wealth": -0.15, "health": -6}, source_ref="西周·推定灾异"),
    dict(game_year=252, kind="omen", scope="all", title_zh="王崩", title_en="The King Dies",
         summary_zh="王崩于宫中，举国缟素，里中停乐。", summary_en="The king dies; white mourning and silence in the hamlet.",
         severity=0.15, effects={"health": -1}, source_ref="西周·推定王年"),
    dict(game_year=256, kind="omen", scope="all", title_zh="新王即位", title_en="A New King",
         summary_zh="新王即位，改元，里门张新告示。", summary_en="A new king ascends; new notices at the lane gate.",
         severity=0.1, effects={}, source_ref="西周·推定王年"),
    dict(game_year=261, kind="war", scope="all", title_zh="王师南征", title_en="Southern Campaign",
         summary_zh="王师南征，征发粮秣，里中车马不绝。", summary_en="A southern campaign; grain and carts are levied.",
         severity=0.4, effects={"wealth": -0.11, "health": -5}, source_ref="西周·推定边事"),
    dict(game_year=268, kind="festival", scope="all", title_zh="大有年", title_en="Year of Plenty",
         summary_zh="风调雨顺，里中酿酒，嫁娶者众。", summary_en="Good weather; wine is brewed and many marriages are made.",
         severity=0.02, effects={"wealth": 0.10, "health": 2}, source_ref="西周·推定年景"),
    dict(game_year=276, kind="tax", scope="zhouyuan", title_zh="军赋三增", title_en="Third War Levy",
         summary_zh="军赋三增，里中卖粟以应。", summary_en="A third war levy; households sell grain to pay.",
         severity=0.4, effects={"wealth": -0.12, "health": -3}, source_ref="西周·推定制度"),
    dict(game_year=284, kind="plague", scope="zhouyuan", title_zh="秋疫", title_en="Autumn Fever",
         summary_zh="秋疫再起，里中闭户，社树之下无人。", summary_en="Autumn fever returns; the hamlet closes and the sacred tree stands empty.",
         severity=0.4, effects={"health": -6, "wealth": -0.04}, source_ref="西周·推定灾异"),
    dict(game_year=292, kind="drought", scope="zhouyuan", title_zh="大旱", title_en="Great Drought",
         summary_zh="大旱经年，井泉尽竭，里中流亡。", summary_en="A year of drought; wells fail and families leave.",
         severity=0.6, effects={"wealth": -0.18, "health": -7}, source_ref="西周·推定灾异"),
]


async def ensure_seed_data(session: Any) -> None:
    """幂等灌种子：身份表 + 默认卷 + 默认世界行。

    重复调用（每次启动/每次测试建库）不会重复插入：以主键/quad_hash 去重。
    """
    from sqlalchemy import select, text

    from .models import Identity, Player, ScriptedEvent, Soul, Volume, WorldEvent

    # 多 worker 同时启动时，种子必须串行；PG 下用事务级 advisory lock。
    mysql_lock = False
    try:
        dialect = session.bind.dialect.name if session.bind is not None else ""
        if dialect == "postgresql":
            await session.execute(text("SELECT pg_advisory_xact_lock(73549107)"))
        elif dialect in ("mysql", "mariadb"):
            # MySQL 没有事务级 advisory lock；用命名锁串行化多 worker 种子。
            got = (await session.execute(text("SELECT GET_LOCK('jiazu_seed', 30)"))).scalar_one()
            mysql_lock = bool(got)
    except Exception:
        pass

    # 1) 身份种子
    for seed in IDENTITY_SEEDS:
        name = full_name_of(seed)
        qh = quad_hash(name, seed["home_town"], seed["birth_gy"], seed["father_name"])
        exists = (
            await session.execute(select(Identity.id).where(Identity.quad_hash == qh))
        ).scalar_one_or_none()
        if exists:
            continue
        ident_id = "id_" + qh[:16]
        session.add(
            Identity(
                id=ident_id,
                tier=seed.get("tier", "materialized"),
                surname=seed["surname"],
                clan_name=seed.get("clan_name", ""),
                given_name=seed["given_name"],
                full_name=name,
                gender=seed["gender"],
                birth_gy=int(seed["birth_gy"]),
                home_town=seed["home_town"],
                father_name=seed.get("father_name", ""),
                quad_hash=qh,
                era_tag=seed.get("era_tag", "pre_qin"),
                state="available",
                source_kind=seed.get("source_kind", "bronze_inscription"),
                source_ref=seed.get("source_ref"),
            )
        )
    # 1b) 史实人物卒年（刚性史实）
    for rec in HISTORICAL_DEATHS:
        ident = (
            await session.execute(select(Identity).where(Identity.full_name == rec["name"]))
        ).scalar_one_or_none()
        if ident is None:
            continue
        exists = (
            await session.execute(
                select(ScriptedEvent.id).where(
                    ScriptedEvent.identity_id == ident.id,
                    ScriptedEvent.kind == "death",
                    ScriptedEvent.game_year == int(rec["game_year"]),
                )
            )
        ).scalar_one_or_none()
        if not exists:
            session.add(
                ScriptedEvent(
                    id="se_" + hashlib.sha1((ident.id + rec["name"]).encode("utf-8")).hexdigest()[:16],
                    identity_id=ident.id,
                    era_tag=ident.era_tag,
                    game_year=int(rec["game_year"]),
                    kind="death",
                    title_zh="史载其卒",
                    title_en="Recorded death",
                    source_ref=rec.get("source_ref"),
                )
            )
    # 1c) 史实人物生平事件（刚性史实）
    for rec in HISTORICAL_EVENTS:
        ident = (
            await session.execute(select(Identity).where(Identity.full_name == rec["name"]))
        ).scalar_one_or_none()
        if ident is None:
            continue
        exists = (
            await session.execute(
                select(ScriptedEvent.id).where(
                    ScriptedEvent.identity_id == ident.id,
                    ScriptedEvent.kind == rec["kind"],
                    ScriptedEvent.game_year == int(rec["game_year"]),
                )
            )
        ).scalar_one_or_none()
        if not exists:
            session.add(
                ScriptedEvent(
                    id="se_" + hashlib.sha1((ident.id + rec["title_zh"] + str(rec["game_year"])).encode("utf-8")).hexdigest()[:16],
                    identity_id=ident.id,
                    era_tag=ident.era_tag,
                    game_year=int(rec["game_year"]),
                    kind=rec["kind"],
                    title_zh=rec["title_zh"],
                    title_en=rec.get("title_en", rec["title_zh"]),
                    source_ref=rec.get("source_ref"),
                )
            )
    # 1d) 天下大事（identity_id=NULL，按世界年发生）
    for rec in HISTORICAL_WORLD_EVENTS:
        exists = (
            await session.execute(
                select(ScriptedEvent.id).where(
                    ScriptedEvent.identity_id.is_(None),
                    ScriptedEvent.title_zh == rec["title_zh"],
                )
            )
        ).scalar_one_or_none()
        if not exists:
            session.add(
                ScriptedEvent(
                    id="se_w_" + hashlib.sha1(rec["title_zh"].encode("utf-8")).hexdigest()[:16],
                    identity_id=None,
                    era_tag=rec["era_tag"],
                    game_year=int(rec["game_year"]),
                    kind="world_event",
                    title_zh=rec["title_zh"],
                    title_en=rec.get("title_en", rec["title_zh"]),
                    source_ref=rec.get("source_ref"),
                )
            )
    # 1e) 天下大事（world_events：带影响权重，供历史影响引擎使用）
    for rec in WORLD_EVENTS:
        exists = (
            await session.execute(
                select(WorldEvent.id).where(
                    WorldEvent.game_year == int(rec["game_year"]),
                    WorldEvent.title_zh == rec["title_zh"],
                )
            )
        ).scalar_one_or_none()
        if not exists:
            session.add(
                WorldEvent(
                    id="we_" + hashlib.sha1((str(rec["game_year"]) + rec["title_zh"]).encode("utf-8")).hexdigest()[:16],
                    game_year=int(rec["game_year"]),
                    end_game_year=int(rec.get("end_game_year", rec["game_year"])),
                    kind=rec["kind"],
                    scope=rec["scope"],
                    title_zh=rec["title_zh"],
                    title_en=rec.get("title_en", rec["title_zh"]),
                    summary_zh=rec.get("summary_zh", ""),
                    summary_en=rec.get("summary_en", ""),
                    severity=float(rec.get("severity", 0.3)),
                    effects=dict(rec.get("effects") or {}),
                    source_ref=rec.get("source_ref"),
                )
            )
    # 2) 默认卷
    for vol in DEFAULT_VOLUMES:
        exists = (await session.execute(select(Volume.id).where(Volume.id == vol["id"]))).scalar_one_or_none()
        if not exists:
            session.add(Volume(**vol))
    # 3) 演示账号只在 dev/test 环境使用；生产不自动生成旧测试账号。
    from .config import settings
    if settings.app_env != "prod":
        demo = (await session.execute(select(Player.id).where(Player.id == "p_demo"))).scalar_one_or_none()
        if not demo:
            session.add(Player(id="p_demo", name="演示者", device="web", locale="zh", soul_id="s_demo"))
            session.add(Soul(id="s_demo", player_id="p_demo", incarnation_count=0))
            session.add(Player(id="p_npc", name="NPC", device="terminal", locale="zh", soul_id="s_npc"))
            session.add(Soul(id="s_npc", player_id="p_npc", incarnation_count=0))
    await session.flush()
    if mysql_lock:
        try:
            await session.execute(text("SELECT RELEASE_LOCK('jiazu_seed')"))
        except Exception:
            pass


__all__ = [
    "DEFAULT_VOLUMES",
    "HISTORICAL_DEATHS",
    "HISTORICAL_EVENTS",
    "HISTORICAL_WORLD_EVENTS",
    "WORLD_EVENTS",
    "IDENTITY_SEEDS",
    "STRANGER_TEMPLATES",
    "ensure_seed_data",
    "full_name_of",
    "quad_hash",
]
