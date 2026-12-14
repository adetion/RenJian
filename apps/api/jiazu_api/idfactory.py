"""P3.2 身份工厂：真实历史身份池耗尽时，按时代生成唯一「群像」身份。

原则：
- 真实历史人物（seed/crowned/materialized）绝不复制；四元组 UNIQUE 由数据库兜底；
- 生成身份 tier=cohort、source_kind=generated，且四元组与全库不重复；
- 30k 在线时按需生成，避免预生成海量死数据；并发冲突用唯一约束 + 重试解决。
"""

from __future__ import annotations

import hashlib
import secrets
from typing import Dict, List, Tuple

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .repositories import new_id

ERA_RANGES = {
    "pre_qin": (0, 824),
    "han_wei": (825, 1465),
    "tang_song": (1466, 2324),
    "ming_qing": (2325, 2957),
    "modern": (2958, models.WORLD_END_GY),
}

PRE_QIN = {
    "surnames": ["姬", "姜", "妫", "姒", "嬴", "妘", "妊", "风", "子", "芈", "曹", "任"],
    "clans": ["周", "鲁", "晋", "卫", "齐", "宋", "陈", "杞", "秦", "郐", "宿", "薛"],
    "towns": ["宗周·镐京·丰里", "鲁·曲阜·阙里", "晋·唐·晋里", "卫·朝歌·东里", "齐·营丘·市里"],
}
LATER = {
    "han_wei": {
        "surnames": ["李", "王", "张", "赵", "刘", "陈", "杨", "黄", "孙", "周"],
        "towns": ["京兆·长安·里坊", "河南·洛阳·南市", "颍川·许县·阳翟里"],
    },
    "tang_song": {
        "surnames": ["李", "王", "张", "崔", "卢", "郑", "裴", "韦", "柳", "白"],
        "towns": ["京兆·长安·崇仁坊", "河南·洛阳·南市", "扬州·江都·市里", "东京·汴梁·州桥"],
    },
    "ming_qing": {
        "surnames": ["张", "王", "李", "刘", "陈", "杨", "徐", "顾", "沈", "周"],
        "towns": ["顺天·北京·前门里", "应天·南京·秦淮里", "苏州·吴县·阊门", "绍兴·山阴·里巷"],
    },
    "modern": {
        "surnames": ["周", "吴", "郑", "孙", "钱", "许", "林", "何", "高", "罗"],
        "towns": ["上海·虹口", "北京·海淀", "广州·越秀", "成都·锦江", "武汉·武昌"],
    },
}
GIVEN = ["安", "宁", "禾", "川", "知", "远", "平", "和", "诚", "朴", "清", "朗", "砚", "溪", "禾", "之"]


def _h(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def build_fields(era_tag: str, salt: str) -> Dict[str, str]:
    era = era_tag if era_tag in ERA_RANGES else "pre_qin"
    if era == "pre_qin":
        surname = PRE_QIN["surnames"][int(_h(salt, "s")[:4], 16) % len(PRE_QIN["surnames"])]
        clan = PRE_QIN["clans"][int(_h(salt, "c")[:4], 16) % len(PRE_QIN["clans"])]
        town = PRE_QIN["towns"][int(_h(salt, "t")[:4], 16) % len(PRE_QIN["towns"])]
        given = GIVEN[int(_h(salt, "g")[:4], 16) % len(GIVEN)]
        full = "{}{}".format(clan, given)
        return {
            "surname": surname,
            "clan_name": clan,
            "given_name": given,
            "full_name": full,
            "home_town": town,
            "father_name": "祖{}".format(_h(salt, "f")[8:12]),
        }
    pool = LATER[era]
    surname = pool["surnames"][int(_h(salt, "s")[:4], 16) % len(pool["surnames"])]
    town = pool["towns"][int(_h(salt, "t")[:4], 16) % len(pool["towns"])]
    given = GIVEN[int(_h(salt, "g")[:4], 16) % len(GIVEN)]
    return {
        "surname": surname,
        "clan_name": surname,
        "given_name": given,
        "full_name": "{}{}".format(surname, given),
        "home_town": town,
        "father_name": "祖{}".format(_h(salt, "f")[8:12]),
    }


async def create_generated_identity(
    session: AsyncSession,
    era_tag: str,
    incarnation_seed: str = "",
    gender: str | None = None,
    now_gy: int | None = None,
) -> models.Identity:
    """生成并落库一个唯一身份（调用方负责事务/重试）。

    出生年取「当前世界年」并钳制在时代范围内，而不是锁死在时代前 60 年或铺满整个时代：
    群像身份是此刻投生的人，应生于当下，避免晚唐角色被配成初唐出生队列、或把世界钟拽到未来。
    """
    from jiazu_kernel.identity import quad_hash as kernel_quad

    era = era_tag if era_tag in ERA_RANGES else "pre_qin"
    start, end = ERA_RANGES[era]
    if now_gy is None:
        from . import worldclock

        now_gy = int(worldclock.now() // 31_556_952)
    salt = _h(incarnation_seed or "", secrets.token_hex(8))
    fields = build_fields(era, salt)
    birth_gy = max(start, min(end, int(now_gy)))
    qh = kernel_quad(fields["full_name"], fields["home_town"], birth_gy, fields["father_name"])
    identity = models.Identity(
        id=new_id("id"),
        tier="cohort",
        surname=fields["surname"],
        clan_name=fields["clan_name"],
        given_name=fields["given_name"],
        full_name=fields["full_name"],
        gender=(gender if gender in ("male", "female") else ("male" if int(_h(salt, "x")[:2], 16) % 2 else "female")),
        birth_gy=birth_gy,
        home_town=fields["home_town"],
        father_name=fields["father_name"],
        quad_hash=qh,
        era_tag=era,
        state="available",
        pending_birth=False,
        source_kind="generated",
        source_ref="cohort-generator",
    )
    session.add(identity)
    await session.flush()
    return identity
