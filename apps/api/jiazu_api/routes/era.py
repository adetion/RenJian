"""P1.8 时代档位卡：当前世界时代、年标签、本时代可用词/禁忌词。"""

from __future__ import annotations

from fastapi import APIRouter

from . import game_seconds_now

router = APIRouter(tags=["era"])


@router.get("/v1/era")
async def current_era() -> dict:
    from jiazu_kernel.calendar import dynasty_label, era_tag_of, year_label
    from jiazu_kernel.narrative import era_card

    gs = game_seconds_now()
    tag = era_tag_of(gs)
    card = era_card(tag)
    return {
        "eraTag": tag,
        "eraName": card.get("name_zh"),
        "dynastyLabel": dynasty_label(gs),
        "yearLabel": year_label(gs),
        "terms": list(card.get("terms_zh") or ()),
        "taboo": list(card.get("taboo_zh") or ()),
        "dress": card.get("dress_zh"),
        "address": card.get("address_zh"),
        "money": card.get("money_zh"),
        "measures": card.get("measures_zh"),
        "gameSeconds": gs,
    }
