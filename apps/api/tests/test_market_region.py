"""区域丰歉/治安影响本地市价。"""

from __future__ import annotations

from sqlalchemy import select

from jiazu_api import models
from conftest import adult_headers


async def test_region_state_changes_local_market_factor(client, session):
    h = await adult_headers(client, "地价")
    first = (await client.get("/v1/market", headers=h)).json()
    assert "localFactor" in first and first["region"]["regionId"]
    row = (
        await session.execute(
            select(models.WorldRegionState).where(models.WorldRegionState.region_id == first["region"]["regionId"]).limit(1)
        )
    ).scalars().first()
    if row is None:
        row = models.WorldRegionState(
            id="wrs_test_region", module_id="western_zhou", region_id=first["region"]["regionId"],
            era_tag="pre_qin", prosperity=0.5, security=0.5, mood=0.5, population=100, resources={},
        )
        session.add(row)
        await session.flush()
    row.prosperity = 1.0
    row.security = 1.0
    await session.commit()
    rich = (await client.get("/v1/market", headers=h)).json()
    row.prosperity = 0.0
    row.security = 0.0
    await session.commit()
    poor = (await client.get("/v1/market", headers=h)).json()
    assert poor["localFactor"] >= rich["localFactor"]
    assert poor["priceFactor"] >= rich["priceFactor"]
