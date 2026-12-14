"""史实人物资料补全：优先人物库，字段不全时自动调用 AI 生成“可玩人设”。"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models
from .config import settings
from .llm import DeepSeekClient, LlmUnavailable


def _game_birth(record: models.PersonRecord) -> Optional[int]:
    if record.birth_year is None:
        return None
    try:
        # person_record.birth_year 已是世界历游戏年，不再二次加 1046。
        return int(record.birth_year)
    except Exception:
        return None


def _incomplete(record: models.PersonRecord) -> bool:
    bio = (record.biography_text or "").strip()
    return (
        len(bio) < 80
        or not record.native_place
        or not record.occupation
        or not record.kinship
        or record.source_level == "B"
        or float(record.confidence_score or 0) < 0.8
    )


async def find_person(session: AsyncSession, identity: models.Identity) -> Optional[models.PersonRecord]:
    # 从人物库创建的身份直接用 person_id，避免同名人物串档。
    if identity.source_kind == "person_record" and identity.source_ref:
        hit = await session.get(models.PersonRecord, identity.source_ref)
        if hit is not None:
            return hit
    rows = list((await session.execute(
        select(models.PersonRecord).where(models.PersonRecord.name == identity.full_name).limit(20)
    )).scalars().all())
    if not rows:
        return None
    target = int(identity.birth_gy)
    return min(rows, key=lambda r: abs((_game_birth(r) or target) - target))


def _fallback(record: models.PersonRecord, locale: str) -> dict:
    en = locale == "en"
    return {
        "summary": ("A historical figure known mainly through records: " if en else "史载人物；现存资料有限。") + (record.biography_text or "")[:400],
        "appearance": "" if en else "史书未载其容貌。",
        "temperament": "" if en else "史书未载其性情，只能从行迹推测。",
        "speechStyle": "" if en else "语体依其时代与身份推定为士人/宗室口吻。",
        "dailyLife": "" if en else "日常依其身份与籍贯推定；无直接记载。",
        "socialRole": record.social_status or "",
        "knownRelations": record.kinship or {},
        "historicalConstraints": [] if en else ["不得改变其生卒、亲属、重大史实。"],
        "uncertainties": [] if en else ["以上非直接史料，遇到史实冲突以史源为准。"],
        "generated": False,
        "source": "person_record",
    }


def _prompt(identity: models.Identity, record: models.PersonRecord, locale: str) -> str:
    facts = {
        "name": record.name,
        "birthYear": record.birth_year,
        "deathYear": record.death_year,
        "activePeriod": record.active_period,
        "nativePlace": record.native_place,
        "socialStatus": record.social_status,
        "occupation": record.occupation,
        "kinship": record.kinship,
        "biography": (record.biography_text or "")[:1200],
        "sources": record.source_refs,
    }
    return (
        "You are enriching a historical NPC for a historically strict life-sim game. "
        "Use ONLY the facts below. Do not invent dates, offices, relatives, events, or death causes. "
        "If a field is unknown, say it is unknown; you may infer plausible daily texture and speech style "
        "but mark it as inference. Return a JSON object with keys: summary, appearance, temperament, "
        "speechStyle, dailyLife, socialRole, knownRelations, historicalConstraints (array), uncertainties (array). "
        "Write in %s.\n\nFACTS:\n%s" % ("English" if locale == "en" else "简体中文", json.dumps(facts, ensure_ascii=False))
    )




def _apply_profile(record: models.PersonRecord, profile: dict) -> list[str]:
    """把 AI 补全的可用字段写回 person_record 的真实列，meta 只存推断说明。"""
    filled = []
    summary = str(profile.get("summary") or "").strip()
    if summary and len((record.biography_text or "").strip()) < 80:
        record.biography_text = (record.biography_text or "").strip() + ("\n" if record.biography_text else "") + summary + ("（AI 推断补全）" if "AI" not in summary else "")
        filled.append("biography_text")
    role = str(profile.get("socialRole") or "").strip()
    if role:
        if not record.social_status or record.social_status == "士民":
            record.social_status = role[:60]
            filled.append("social_status")
        occ = list(record.occupation or [])
        if not occ:
            record.occupation = [role[:60]]
            filled.append("occupation")
    rel = profile.get("knownRelations")
    if rel and not record.kinship:
        record.kinship = rel if isinstance(rel, dict) else {"note": rel}
        filled.append("kinship")
    return filled


async def enrich_identity(session: AsyncSession, identity: models.Identity, locale: str = "zh") -> Optional[dict]:
    record = await find_person(session, identity)
    if record is None:
        return None
    meta = dict(record.meta or {})
    cached = meta.get("ai_profile")
    if meta.get("ai_completed") and isinstance(cached, dict) and cached.get("summary"):
        return {"personId": record.person_id, "name": record.name, "cached": True, **cached}
    if not _incomplete(record):
        return {"personId": record.person_id, "name": record.name, "summary": record.biography_text or "", "generated": False}
    profile = _fallback(record, locale)
    try:
        client = DeepSeekClient(settings.deepseek_api_key, settings.deepseek_base_url, settings.deepseek_model,
                               timeout_seconds=25, max_retries=1, temperature=0.25, max_tokens=900,
                               mock=settings.use_mock_llm)
        resp = await client.complete([{"role": "user", "content": _prompt(identity, record, locale)}])
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", resp.text.strip(), flags=re.S)
        obj = json.loads(raw)
        if isinstance(obj, dict):
            profile.update({k: obj.get(k) for k in ("summary", "appearance", "temperament", "speechStyle", "dailyLife", "socialRole", "knownRelations", "historicalConstraints", "uncertainties") if obj.get(k) is not None})
            profile["generated"] = True
            profile["source"] = "person_record + ai_inference"
    except (LlmUnavailable, Exception):
        pass
    filled = _apply_profile(record, profile)
    profile["filled_fields"] = filled
    meta["ai_profile"] = profile
    meta["ai_attempted_at"] = models.utcnow().isoformat() if hasattr(models.utcnow(), "isoformat") else str(models.utcnow())
    if profile.get("generated"):
        meta["ai_completed"] = True
        meta["ai_completed_at"] = meta["ai_attempted_at"]
    record.meta = meta
    await session.flush()
    return {"personId": record.person_id, "name": record.name, "cached": False, **profile}
