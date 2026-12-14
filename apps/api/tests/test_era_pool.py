"""P1.7 多时代身份池 + 按时代认领。"""

from __future__ import annotations

from sqlalchemy import func, select

from jiazu_api import models


async def test_era_seed_pools_exist(session):
    rows = (
        await session.execute(
            select(models.Identity.era_tag, func.count()).group_by(models.Identity.era_tag)
        )
    ).all()
    counts = dict(rows)
    assert counts.get("pre_qin", 0) >= 36
    for era in ("han_wei", "tang_song", "ming_qing", "modern"):
        assert counts.get(era, 0) >= 6, counts


async def test_claim_identity_filters_by_era(session):
    from jiazu_api.repositories import IdentityRepo

    repo = IdentityRepo(session)
    ident = await repo.claim_identity("p_demo", era_tag="tang_song")
    assert ident.era_tag == "tang_song"
    assert ident.state == "active"
    assert ident.clan_name == ident.surname  # 非先秦姓=氏（DDL CHECK）

    ident2 = await repo.claim_identity("p_demo", era_tag="modern")
    assert ident2.era_tag == "modern"


async def test_historical_idl_entries_present(session):
    """IDL 史实校订：第一批真实人物在池中且时代正确。"""
    from sqlalchemy import select

    expected = {
        "刘彻": "han_wei",
        "司马迁": "han_wei",
        "李白": "tang_song",
        "杜甫": "tang_song",
        "苏轼": "tang_song",
        "王守仁": "ming_qing",
        "李时珍": "ming_qing",
        "周树人": "ming_qing",
    }
    for name, era in expected.items():
        row = (
            await session.execute(select(models.Identity).where(models.Identity.full_name == name))
        ).scalar_one_or_none()
        assert row is not None, name
        assert row.era_tag == era, (name, row.era_tag)
        assert row.source_kind == "official_history"
        assert row.clan_name == row.surname  # 非先秦姓=氏


async def test_historical_idl_batch2_present(session):
    """第二批：女性/工匠/医者等非帝王将相。"""
    from sqlalchemy import select

    names = {
        "班昭": "han_wei",
        "蔡琰": "han_wei",
        "华佗": "han_wei",
        "张机": "han_wei",
        "孙思邈": "tang_song",
        "武曌": "tang_song",
        "黄道婆": "ming_qing",
        "谈允贤": "ming_qing",
        "宋应星": "ming_qing",
        "秋瑾": "ming_qing",
    }
    for name, era in names.items():
        row = (
            await session.execute(select(models.Identity).where(models.Identity.full_name == name))
        ).scalar_one_or_none()
        assert row is not None, name
        assert row.era_tag == era, (name, row.era_tag)
        assert row.source_ref
