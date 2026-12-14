"""异步社交契约：借贷、代役、婚约、族议、交易。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, moderation
from ..repositories import new_id
from .. import timeline as timeline_mod
from . import game_seconds_now, get_db, require_character

router = APIRouter(tags=["contracts"])
KINDS = ("loan", "favor", "service", "marriage", "clan", "trade")


class ContractIn(BaseModel):
    targetId: str = Field(min_length=1, max_length=32)
    kind: str = Field(default="favor", max_length=24)
    terms: str = Field(min_length=1, max_length=300)


class RespondIn(BaseModel):
    accept: bool = True


@router.get("/v1/contracts")
async def list_contracts(char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    from .. import timeline as timeline_mod

    private_realm = timeline_mod.is_private(char)
    rows = list(
        (
            await session.execute(
                select(models.SocialContract)
                .where(or_(models.SocialContract.proposer_character_id == char.id, models.SocialContract.counterparty_character_id == char.id))
                .order_by(models.SocialContract.created_at.desc())
                .limit(40)
            )
        )
        .scalars()
        .all()
    )
    ids = {r.proposer_character_id for r in rows} | {r.counterparty_character_id for r in rows}
    chars = {c.id: c.name for c in (await session.execute(select(models.Character).where(models.Character.id.in_(ids)))).scalars().all()} if ids else {}
    if private_realm:
        allowed = {c.id for c in (await session.execute(select(models.Character).where(models.Character.id.in_(ids)))).scalars().all() if timeline_mod.same_realm(char, c)} if ids else set()
        rows = [r for r in rows if r.proposer_character_id in allowed | {char.id} and r.counterparty_character_id in allowed | {char.id}]
    return {
        "incoming": [{"id": r.id, "from": chars.get(r.proposer_character_id, "某人"), "fromId": r.proposer_character_id, "kind": r.kind, "terms": r.terms, "status": r.status} for r in rows if r.counterparty_character_id == char.id],
        "outgoing": [{"id": r.id, "to": chars.get(r.counterparty_character_id, "某人"), "toId": r.counterparty_character_id, "kind": r.kind, "terms": r.terms, "status": r.status} for r in rows if r.proposer_character_id == char.id],
    }


@router.post("/v1/contracts")
async def create_contract(body: ContractIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    from .. import timeline as timeline_mod

    private_realm = timeline_mod.is_private(char)
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    if body.kind not in KINDS:
        raise HTTPException(status_code=400, detail="没有这种契约。")
    if body.targetId == char.id:
        raise HTTPException(status_code=409, detail="不能与自己立约。")
    target = await session.get(models.Character, body.targetId)
    if target is None or target.is_npc or target.life_state != "alive" or float(target.age_gy or 0) < 15 or float(char.age_gy or 0) < 15:
        raise HTTPException(status_code=409, detail="此人尚不可立约。")
    if target.location_id != char.location_id:
        raise HTTPException(status_code=409, detail="此人不在你当前所在之处。")
    if not timeline_mod.same_realm(char, target):
        raise HTTPException(status_code=409, detail="此人不在此世；穿越只与同朝代玩家立约。")
    try:
        if target.id in await moderation.blocked_ids(session, char):
            raise HTTPException(status_code=409, detail="你已屏蔽此人。")
    except HTTPException:
        raise
    except Exception:
        pass
    existing = (
        await session.execute(
            select(models.SocialContract).where(
                models.SocialContract.status == "pending",
                models.SocialContract.proposer_character_id == char.id,
                models.SocialContract.counterparty_character_id == target.id,
            ).limit(1)
        )
    ).scalar_one_or_none()
    if existing is not None:
        return {"id": existing.id, "status": existing.status, "already": True}
    row = models.SocialContract(id=new_id("ct"), proposer_character_id=char.id, counterparty_character_id=target.id, place_id=char.location_id, kind=body.kind, terms=body.terms.strip())
    session.add(row)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="social.contract.proposed", payload={"contractId": row.id, "to": target.id, "kind": body.kind}, game_seconds=gs))
    try:
        from .. import causality

        await causality.record_major(
            session, char, source_kind="contract", source_id=row.id, code="contract.propose",
            domain="relationship", zh="你与{}立下一份契约：{}".format(target.name, body.terms),
            en="You proposed a contract to {}: {}".format(target.name, body.terms),
            severity=0.35, due_in_days=30,
            effects={"memory": "与{}的契约还悬着。".format(target.name), "status": "contract.pending"},
            game_seconds=gs,
        )
    except Exception:
        pass
    await session.commit()
    return {"id": row.id, "status": row.status, "to": target.name}


@router.post("/v1/contracts/{contract_id}/respond")
async def respond(contract_id: str, body: RespondIn, char: models.Character = Depends(require_character), session: AsyncSession = Depends(get_db)) -> dict:
    row = await session.get(models.SocialContract, contract_id)
    if row is None or row.counterparty_character_id != char.id:
        raise HTTPException(status_code=404, detail="没有这份契约。")
    if row.status != "pending":
        raise HTTPException(status_code=409, detail="这份契约已经了结。")
    gs = timeline_mod.scene_gs(char, game_seconds_now())
    row.status = "accepted" if body.accept else "declined"
    row.resolved_at = datetime.now(timezone.utc)
    proposer = await session.get(models.Character, row.proposer_character_id)
    if body.accept:
        session.add(models.RelationshipLedger(id=new_id("rl"), character_id=row.proposer_character_id, counterparty_name=char.name, counterparty_character_id=char.id, direction="owed", kind=row.kind, amount=1.0, note=row.terms[:240]))
        session.add(models.RelationshipLedger(id=new_id("rl"), character_id=char.id, counterparty_name=proposer.name if proposer else "某人", counterparty_character_id=row.proposer_character_id, direction="owed_by", kind=row.kind, amount=1.0, note=row.terms[:240]))
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="social.contract.responded", payload={"contractId": row.id, "accepted": body.accept}, game_seconds=gs))
    try:
        from .. import causality

        await causality.record_major(
            session, char, source_kind="contract", source_id=row.id,
            code="contract.accepted" if body.accept else "contract.declined",
            domain="relationship",
            zh="你{}了与{}的契约。".format("应下" if body.accept else "回绝", proposer.name if proposer else "某人"),
            en="You {} the contract.".format("accepted" if body.accept else "declined"),
            severity=0.45 if body.accept else 0.2,
            due_in_days=30 if body.accept else None,
            effects={"memory": "一份契约落定。" if body.accept else "你回绝了一份契约。"},
            game_seconds=gs,
        )
    except Exception:
        pass
    await session.commit()
    return {"id": row.id, "status": row.status}
