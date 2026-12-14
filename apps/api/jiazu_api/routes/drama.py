"""命途、戏剧合同、命簿、人情账。"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import timeline as timeline_mod, drama as drama_mod, models
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["drama"])


class ChooseIn(BaseModel):
    contractId: str = Field(min_length=1, max_length=32)
    choiceId: str = Field(min_length=1, max_length=32)


class SettleIn(BaseModel):
    action: str = Field(default="repay", max_length=16)


class CeremonyIn(BaseModel):
    choice: str = Field(default="self", max_length=16)


class PromiseIn(BaseModel):
    text: str = Field(min_length=1, max_length=300)


@router.get("/v1/drama")
async def get_drama(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    await drama_mod.ensure_lore(session, char)
    await drama_mod.ensure_contract(session, char, timeline_mod.scene_gs(char, game_seconds_now()))
    data = await drama_mod.state(session, char)
    await session.commit()
    return data


@router.post("/v1/drama/choose")
async def choose(body: ChooseIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    try:
        result = await drama_mod.apply_choice(session, char, body.contractId, body.choiceId, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        if str(exc) == "TOO_YOUNG":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="尚在年少，不能独立作此人生抉择。")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="这个选择已经不能做了。" if str(exc) == "CONTRACT_CLOSED" else "没有这个选择。")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="drama", source_id=body.contractId, code="drama.choose", domain="inner", zh="你在命途上选择了「{}」。这个选择会改变之后的人生。".format(body.choiceId), en="You chose a fate thread: {}.".format(body.choiceId), severity=0.6, due_in_days=20, effects={"memory": "你做过一个命途选择。"}, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    result["state"] = await drama_mod.state(session, char)
    try:
        from .. import stage_directive

        gs = timeline_mod.scene_gs(char, game_seconds_now())
        _eff = result.get("effects") if isinstance(result.get("effects"), dict) else {}
        _stage_effects = []
        if "wealth" in _eff:
            _stage_effects.append({"kind": "wealth"})
        if "local" in _eff or "honor" in _eff or "family_trust" in _eff:
            _stage_effects.append({"kind": "relation"})
        result["stage"] = stage_directive.build_stage(
            char, gs, effects=_stage_effects,
            focus_label=str(result.get("message") or "")[:32],
        )
    except Exception:
        pass
    await session.commit()
    return result


@router.post("/v1/drama/volume/ceremony")
async def volume_ceremony(body: CeremonyIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    try:
        result = await drama_mod.close_volume(session, char, body.choice, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        if str(exc) == "TOO_YOUNG":
            raise HTTPException(status_code=409, detail="尚在年少，卷末由长辈主持。")
        raise HTTPException(status_code=409, detail="这一卷还没有到收束的时候。")
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="drama", source_id=body.choice, code="drama.volume.ceremony", domain="inner", zh="你以「{}」收束了这一卷。这一卷的因果会留下。".format(body.choice), en="You closed a volume.", severity=0.5, due_in_days=30, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return result


@router.post("/v1/drama/promise")
async def add_promise(body: PromiseIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    if float(char.age_gy or 0.0) < 7.0:
        raise HTTPException(status_code=409, detail="尚在襁褓，不能立下承诺。")
    row = models.Promise(id=__import__("jiazu_api.repositories", fromlist=["new_id"]).new_id("pr"), character_id=char.id, text=body.text.strip())
    session.add(row)
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="drama", source_id=row.id, code="drama.promise", domain="inner", zh="你立下承诺：{}。未了之诺会跟着你。".format(body.text.strip()), en="You made a promise.", severity=0.4, due_in_days=30, effects={"memory": "你立下了一个承诺。"}, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return {"id": row.id, "text": row.text}


@router.get("/v1/drama/motifs")
async def motifs(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    data = await drama_mod.motif_report(session, char)
    await session.commit()
    return data


@router.post("/v1/drama/ledger/{ledger_id}/settle")
async def settle_ledger(ledger_id: str, body: SettleIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    try:
        data = await drama_mod.settle_ledger(session, char, ledger_id, body.action, timeline_mod.scene_gs(char, game_seconds_now()))
    except ValueError as exc:
        if str(exc) == "TOO_YOUNG":
            raise HTTPException(status_code=409, detail="尚在年少，人情账由长辈处理。")
        raise HTTPException(status_code=409, detail="这笔账现在不能了结：{}".format(exc))
    try:
        from .. import causality
        await causality.record_major(session, char, source_kind="drama", source_id=ledger_id, code="drama.ledger.{}".format(body.action), domain="relationship", zh="你{}了一笔人情账。".format("了结" if body.action == "repay" else body.action), en="You settled a debt.", severity=0.3, due_in_days=7, game_seconds=timeline_mod.scene_gs(char, game_seconds_now()))
    except Exception: pass
    await session.commit()
    return data


@router.get("/v1/drama/ledger")
async def ledger(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    rows = list((await session.execute(select(models.RelationshipLedger).where(models.RelationshipLedger.character_id == char.id).order_by(models.RelationshipLedger.created_at.desc()).limit(30))).scalars().all())
    return {"ledger": [{"id": x.id, "name": x.counterparty_name, "direction": x.direction, "kind": x.kind, "note": x.note, "status": x.status, "due": x.due_label} for x in rows]}
