"""自动翻译：把非当前语言的界面/叙事文本批量译为目标语言，并缓存。"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import defaultdict
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models
from ..config import settings
from ..llm import DeepSeekClient, LlmUnavailable
from . import get_db

router = APIRouter(tags=["translate"])
_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_MAX_ITEMS = 24
_MAX_CHARS = 2400
_HITS: dict[str, list[float]] = defaultdict(list)


def _allow(ip: str, limit: int = 40, window: float = 60.0) -> bool:
    now = time.time()
    rows = [t for t in _HITS[ip] if now - t < window]
    if len(rows) >= limit:
        _HITS[ip] = rows
        return False
    rows.append(now)
    _HITS[ip] = rows
    return True


class TranslateIn(BaseModel):
    texts: List[str] = Field(min_length=1, max_length=_MAX_ITEMS)
    target: str = Field(pattern="^(zh|en)$")
    context: str = Field(default="", max_length=160)


def _key(target: str, text: str) -> str:
    return hashlib.sha256(("translate:%s:%s" % (target, text)).encode("utf-8")).hexdigest()


def _needs(text: str, target: str) -> bool:
    if target == "en":
        return bool(_CJK.search(text))
    return bool(re.search(r"[A-Za-z]{3,}", text))


def _clean_json(raw: str) -> list:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.S)
    try:
        data = json.loads(raw)
    except Exception:
        m = re.search(r"\[[\s\S]*\]", raw)
        if not m:
            return []
        data = json.loads(m.group(0))
    return data if isinstance(data, list) else []


@router.post("/v1/translate")
async def translate(body: TranslateIn, request: Request, session: AsyncSession = Depends(get_db)) -> dict:
    ip = (request.client.host if request.client else "unknown") or "unknown"
    if not _allow(ip):
        raise HTTPException(status_code=429, detail="翻译请求过于频繁，请稍后再试", headers={"Retry-After": "60"})
    texts = [str(t)[:1200] for t in body.texts]
    if sum(len(t) for t in texts) > _MAX_CHARS:
        raise HTTPException(status_code=413, detail="批量文本过长")
    results = [""] * len(texts)
    missing: list[tuple[int, str]] = []
    for i, text in enumerate(texts):
        if not text.strip() or not _needs(text, body.target):
            results[i] = text
            continue
        key = _key(body.target, text)
        row = await session.get(models.TranslationCache, key)
        if row is not None:
            row.hits = int(row.hits or 0) + 1
            results[i] = row.translated_text
            continue
        missing.append((i, text))
    if missing:
        target_name = "English" if body.target == "en" else "简体中文"
        numbered = "\n".join("%d. %s" % (j + 1, t) for j, (_, t) in enumerate(missing))
        prompt = (
            "Translate every numbered line into %s. Preserve line count, numbering, proper names, "
            "and classical Chinese terms. Do not explain. Output ONLY a JSON array of strings, one per line.\n\n%s"
            % (target_name, numbered)
        )
        client = DeepSeekClient(settings.deepseek_api_key, settings.deepseek_base_url, settings.deepseek_model,
                               timeout_seconds=30, max_retries=1, temperature=0.1, max_tokens=1600,
                               mock=settings.use_mock_llm)
        try:
            resp = await client.complete([{"role": "user", "content": prompt}])
            translated = _clean_json(resp.text)
        except (LlmUnavailable, Exception):
            translated = []
        for j, (i, text) in enumerate(missing):
            out = str(translated[j]).strip() if j < len(translated) and translated[j] is not None else text
            # 模型有时会把编号带进译文；编号属于批处理，不属于正文。
            out = re.sub(r"^\s*\d+[.)、]\s*", "", out).strip()
            results[i] = out
            if out != text:
                session.add(models.TranslationCache(
                    cache_key=_key(body.target, text), target_lang=body.target,
                    source_text=text, translated_text=out, provider="deepseek",
                ))
        await session.commit()
    await session.commit()
    return {"target": body.target, "texts": results,
            "translated": sum(1 for i, t in enumerate(texts) if results[i] != t)}
