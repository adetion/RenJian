"""城内/乡里细分区划 API。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, openworld, openworld_map, repositories, sublocations, timeline as timeline_mod
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["districts"])


class DistrictIn(BaseModel):
    districtId: str = Field(min_length=1, max_length=80)
    locale: str = Field(default="zh", pattern="^(zh|en)$")


@router.get("/v1/world/districts")
async def get_districts(
    region_id: str = Query(default="", max_length=48, alias="regionId"),
    locale: str = Query(default="zh", pattern="^(zh|en)$"),
    char: models.Character = Depends(require_character),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    current_node = openworld.current_region(char, gs)
    node = openworld_map.get_region(region_id) if region_id else current_node
    if node is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="无此地方。")
    districts = sublocations.for_region(node)
    visited_ids = set(str(x) for x in ((char.attributes or {}).get("visitedDistricts") or []))
    for d in districts:
        d["ambient"] = sublocations.ambient(node, d, gs, locale)
        d["affair"] = sublocations.affair(node, d, locale)
        d["visited"] = d["districtId"] in visited_ids
    is_current = node["regionId"] == current_node["regionId"]
    current = sublocations.current(char, node) if is_current else None
    return {"region": node.get("nameZh"), "regionId": node["regionId"], "isCurrent": is_current, "current": current.get("districtId") if current else None, "visitedCount": sum(1 for d in districts if d.get("visited")), "districts": districts}


@router.post("/v1/world/districts")
async def set_district(
    body: DistrictIn,
    char: models.Character = Depends(require_character),
    session: AsyncSession = Depends(get_db),
) -> dict:
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    node = openworld.current_region(char, gs)
    try:
        district = sublocations.set_current(char, node, body.districtId)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="此地无此区划。")
    attrs = dict(char.attributes or {})
    visited = [str(x) for x in (attrs.get("visitedDistricts") or [])]
    first_visit = district["districtId"] not in visited
    if first_visit:
        visited.append(district["districtId"])
    attrs["visitedDistricts"] = visited[-40:]
    char.attributes = attrs
    if first_visit:
        session.add(models.Event(
            id=repositories.new_id("ev"),
            character_id=char.id,
            type="world.district_visit",
            payload={"district": district.get("zh"), "districtId": district["districtId"], "regionId": node["regionId"]},
            game_seconds=gs,
        ))
    await session.commit()
    district["visited"] = True
    district["ambient"] = sublocations.ambient(node, district, gs, body.locale)
    district["affair"] = sublocations.affair(node, district, body.locale)
    return {"ok": True, "regionId": node["regionId"], "district": district, "firstVisit": first_visit, "visitedCount": len(visited)}
