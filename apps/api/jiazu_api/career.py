"""官阶与军功：不是点击升级，而是从军、操练、战功、名望与族望共同决定。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society as society_mod
from .repositories import new_id

OFFICES = [
    {"key": "none", "zh": "无", "en": "none", "merit": 0, "local": 0, "clan": 0, "age": 0},
    {"key": "xiashi", "zh": "下士", "en": "lower knight", "merit": 3, "local": 55, "clan": 50, "age": 18},
    {"key": "zhongshi", "zh": "中士", "en": "middle knight", "merit": 7, "local": 60, "clan": 55, "age": 20},
    {"key": "shangshi", "zh": "上士", "en": "upper knight", "merit": 12, "local": 65, "clan": 60, "age": 22},
    {"key": "daifu", "zh": "大夫", "en": "grand officer", "merit": 20, "local": 70, "clan": 65, "age": 25},
]


def _soc(char: models.Character) -> Dict[str, Any]:
    attrs = dict(char.attributes or {})
    return dict(attrs.get("society") or {})


def _save(char: models.Character, soc: Dict[str, Any]) -> None:
    attrs = dict(char.attributes or {})
    attrs["society"] = soc
    char.attributes = attrs


def _office_for(key: str) -> Dict[str, Any]:
    return next((o for o in OFFICES if o["key"] == key), OFFICES[0])


def _module_id(char: models.Character, gs: int) -> str:
    try:
        from . import openworld
        return str((openworld.era_context(char, int(gs)) or {}).get("moduleId") or "")
    except Exception:
        return ""


def ladder_for(char: models.Character, gs: int, locale: str = "zh") -> List[Dict[str, Any]]:
    """当前朝代四级官阶；门槛沿用统一数字，只换官名。"""
    from . import era_career

    labels = era_career.for_module(_module_id(char, gs))
    out: List[Dict[str, Any]] = []
    for i, base in enumerate(OFFICES[1:], start=1):
        lab = labels[i - 1] if i - 1 < len(labels) else {"zh": base["zh"], "en": base["en"]}
        out.append({
            "key": "tier{}".format(i),
            "zh": lab.get("zh", base["zh"]),
            "en": lab.get("en", base["en"]),
            "merit": base["merit"], "local": base["local"], "clan": base["clan"], "age": base["age"],
        })
    return out


def _office_index(soc: Dict[str, Any], ladder: List[Dict[str, Any]]) -> int:
    key = str(soc.get("office") or "none")
    if key == "none":
        return 0
    if key.startswith("tier"):
        try:
            return max(0, min(len(ladder), int(key[4:])))
        except Exception:
            return 0
    old = next((i for i, o in enumerate(OFFICES) if o["key"] == key), 0)
    return max(0, min(len(ladder), old))


async def state(session: AsyncSession, char: models.Character, locale: str = "zh", gs: int = 0) -> Dict[str, Any]:
    en = locale == "en"
    soc = _soc(char)
    merit = int(soc.get("merit") or 0)
    ladder = ladder_for(char, int(gs or 0), locale)
    idx = _office_index(soc, ladder)
    office = ladder[idx - 1] if idx > 0 else {"key": "none", "zh": "无", "en": "none", "merit": 0}
    military = str(soc.get("military") or ("not serving" if en else "未役"))
    next_office = None
    for i, o in enumerate(ladder):
        if i + 1 > idx and merit < o["merit"] and float(char.age_gy or 0) >= o["age"]:
            next_office = o
            break
    return {
        "merit": merit,
        "serviceYears": round(float(soc.get("serviceYears") or 0), 1),
        "military": military,
        "office": office["key"],
        "officeLabel": office["en" if en else "zh"],
        "canDrill": military in ("服役", "serving", "service"),
        "nextOffice": (
            {"key": next_office["key"], "label": next_office["en" if en else "zh"], "needsMerit": next_office["merit"], "needsLocal": next_office["local"], "needsClan": next_office["clan"]}
            if next_office else None
        ),
        "ladder": [
            {"key": o["key"], "label": o["en" if en else "zh"], "merit": o["merit"], "age": o["age"], "local": o["local"], "clan": o["clan"]}
            for o in ladder
        ],
        "note": "军功与族望、乡评共同决定官阶；不是点击升级；官名随朝代变化。" if not en else "Merit, local and clan standing decide office; titles vary by dynasty.",
    }


async def drill(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    soc = _soc(char)
    if float(char.age_gy or 0) < 15 or char.gender != "male":
        raise ValueError("NOT_ALLOWED")
    if str(soc.get("military") or "") not in ("服役", "serving"):
        raise ValueError("NOT_SERVING")
    soc["merit"] = int(soc.get("merit") or 0) + 1
    soc["serviceYears"] = round(float(soc.get("serviceYears") or 0) + 0.1, 1)
    _save(char, soc)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="career.drill",
                             payload={"merit": soc["merit"]}, game_seconds=int(gs)))
    return await state(session, char, locale, int(gs))


async def apply_office(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    soc = _soc(char)
    merit = int(soc.get("merit") or 0)
    age = float(char.age_gy or 0.0)
    rep = dict(soc.get("reputation") or {})
    ladder = ladder_for(char, int(gs), locale)
    target: Optional[Dict[str, Any]] = None
    for o in ladder:
        if merit >= o["merit"] and age >= o["age"] and int(rep.get("local", 50)) >= o["local"] and int(rep.get("clan", 50)) >= o["clan"]:
            target = o
    if target is None:
        raise ValueError("NOT_QUALIFIED")
    soc["office"] = target["key"]
    _save(char, soc)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="career.appointed",
                             payload={"office": target["key"], "label": target["zh"], "merit": merit}, game_seconds=int(gs)))
    await society_mod.add_reputation(session, char, clan=1, honor=1)
    try:
        from . import honor as honor_mod

        await honor_mod.inscribe(
            session, char, code="career.office", title="入仕·" + str(target.get("zh", "")),
            text="你被除为{}，从此有了官身。".format(target.get("zh", "")),
            source_kind="career", source_id=str(int(gs)), witness="里中长者", game_seconds=int(gs),
        )
    except Exception:
        pass
    return await state(session, char, locale, int(gs))


async def record_war_merit(session: AsyncSession, char: models.Character, gs: int, amount: int = 2) -> None:
    soc = _soc(char)
    if float(char.age_gy or 0.0) < 15 or char.gender != "male":
        return
    soc["merit"] = int(soc.get("merit") or 0) + max(0, amount)
    soc["serviceYears"] = round(float(soc.get("serviceYears") or 0) + 0.5, 1)
    _save(char, soc)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="career.war_merit",
                             payload={"merit": soc["merit"], "amount": amount}, game_seconds=int(gs)))
