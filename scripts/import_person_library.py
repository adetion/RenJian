#!/usr/bin/env python3
"""人物库导入：A/B 真实人物 + C 背景角色；不生成、不伪造，只校验并入库。

用法：
  PYTHONPATH=... python scripts/import_person_library.py \
    --sources sources.jsonl --persons persons.jsonl [--background background.jsonl]
每行一个 JSON。
"""
from __future__ import annotations
import argparse, asyncio, json
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from jiazu_api import models
from jiazu_api.config import settings

REQUIRED = ("person_id", "name", "gender", "active_period", "social_status", "biography_text", "source_level", "source_refs", "stage_primary", "confidence_score")

def rows(path: str) -> Iterable[Dict[str, Any]]:
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)

def validate(p: Dict[str, Any], source_ids: set[str]) -> None:
    for key in REQUIRED:
        if p.get(key) in (None, "", []):
            raise ValueError("missing " + key)
    if p["source_level"] not in ("A", "B"):
        raise ValueError("source_level must be A/B")
    if p["source_level"] == "B" and not p.get("reconstruction_basis"):
        raise ValueError("B requires reconstruction_basis")
    if not (0.0 <= float(p["confidence_score"]) <= 1.0):
        raise ValueError("bad confidence")
    for ref in p["source_refs"]:
        sid = ref.get("sourceId") if isinstance(ref, dict) else ref
        if sid not in source_ids:
            raise ValueError("unknown source_ref " + str(sid))
    b, d = p.get("birth_year"), p.get("death_year")
    if b is not None and d is not None and int(b) >= int(d):
        raise ValueError("birth >= death")
    for rel in (p.get("kinship") or {}).values():
        pass  # 关系年龄完整性由报告/人工抽检继续核验
    p["person_id"] = str(p["person_id"])
    if not p["person_id"].startswith("P-"):
        raise ValueError("A/B person_id must start P-")

async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", required=True)
    ap.add_argument("--persons", required=True)
    ap.add_argument("--background")
    args = ap.parse_args()
    engine = create_async_engine(settings.database_url)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        source_ids = set()
        for s in rows(args.sources):
            sid = s.get("sourceId") or s.get("source_id")
            if not sid:
                continue
            source_ids.add(str(sid))
            if await session.get(models.SourceCatalog, str(sid)) is None:
                session.add(models.SourceCatalog(
                    source_id=str(sid), source_type=str(s.get("sourceType") or s.get("source_type") or "text"),
                    title=str(s.get("title") or "未题"), volume=s.get("volume"), entry=s.get("entry"),
                    url=s.get("url"), database_id=s.get("databaseId") or s.get("database_id"),
                    license_note=s.get("licenseNote") or s.get("license_note"),
                ))
        await session.flush()
        ok = bad = 0
        for p in rows(args.persons):
            try:
                validate(p, source_ids)
                pid = str(p["person_id"])
                existing = await session.get(models.PersonRecord, pid)
                if existing is None:
                    session.add(models.PersonRecord(
                        person_id=pid, name=str(p["name"]), alias=p.get("alias") or [],
                        gender=str(p["gender"]), birth_year=p.get("birth_year"), death_year=p.get("death_year"),
                        active_period=str(p["active_period"]), native_place=p.get("native_place"),
                        residence=p.get("residence") or [], social_status=str(p["social_status"]),
                        occupation=p.get("occupation") or [], kinship=p.get("kinship") or {},
                        marriage=p.get("marriage") or [], career=p.get("career") or [],
                        works=p.get("works") or [], social_network=p.get("social_network") or [],
                        events=p.get("events") or [], biography_text=str(p["biography_text"]),
                        source_level=str(p["source_level"]), source_refs=p["source_refs"],
                        reconstruction_basis=p.get("reconstruction_basis") or {},
                        confidence_score=float(p["confidence_score"]), stage_primary=str(p["stage_primary"]),
                        stage_related=p.get("stage_related") or [], version=int(p.get("version") or 1),
                        revision_history=p.get("revision_history") or [],
                    ))
                else:
                    existing.version = int(existing.version or 1) + 1
                    history = list(existing.revision_history or [])
                    history.append({"version": existing.version, "at": datetime.now(timezone.utc).isoformat(), "note": "reimport"})
                    existing.revision_history = history
                idx = await session.get(models.StagePersonIndex, (str(p["stage_primary"]), pid))
                if idx is None:
                    session.add(models.StagePersonIndex(stage_code=str(p["stage_primary"]), person_id=pid, relation_type="primary"))
                ok += 1
            except Exception as exc:
                bad += 1
                print("REJECT", p.get("person_id"), exc)
        if args.background:
            for p in rows(args.background):
                if not str(p.get("person_id", "")).startswith("PC-"):
                    print("REJECT background id", p.get("person_id")); continue
                if await session.get(models.BackgroundPerson, str(p["person_id"])) is None:
                    session.add(models.BackgroundPerson(
                        person_id=str(p["person_id"]), stage_code=str(p["stage_code"]),
                        label=str(p.get("label") or "某里某姓"), gender=str(p.get("gender") or "unknown"),
                        social_status=str(p.get("social_status") or "庶人"),
                        age_min=p.get("age_min"), age_max=p.get("age_max"), household_type=p.get("household_type"),
                    ))
        await session.commit()
        print("imported", ok, "rejected", bad)
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())
