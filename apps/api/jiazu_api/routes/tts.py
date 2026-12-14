"""朗读：优先用 Edge Neural TTS（男女声可选、古风语速），失败退回百度 TTS。

Web Speech API 在微信、部分安卓 WebView 上不可用；服务端 MP3 由普通 <audio> 播放。
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import shutil
import subprocess
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from . import get_db

router = APIRouter(tags=["tts"])

_TTS_HITS: dict[str, list[float]] = defaultdict(list)


def _allow(ip: str, limit: int = 40, window: float = 60.0) -> bool:
    now = time.time()
    rows = [t for t in _TTS_HITS[ip] if now - t < window]
    if len(rows) >= limit:
        _TTS_HITS[ip] = rows
        return False
    rows.append(now)
    _TTS_HITS[ip] = rows
    return True

CACHE_DIR = Path(os.getenv("TTS_CACHE_DIR", "/tmp/renjian_tts"))
MAX_TEXT = 600
MAX_CHUNK = 180

# 声音选择：两个女声、两个男声。默认男声「沉雅」，像说书人。
VOICES: dict[str, Tuple[str, str]] = {
    "female": ("zh-CN-XiaoxiaoNeural", "en-US-AriaNeural"),
    "female_clear": ("zh-CN-XiaoyiNeural", "en-US-JennyNeural"),
    "male": ("zh-CN-YunjianNeural", "en-US-GuyNeural"),
    "male_clear": ("zh-CN-YunxiNeural", "en-US-AndrewNeural"),
}
VOICE_LABELS = {
    "female": ("女声·温婉", "female · warm"),
    "female_clear": ("女声·清越", "female · clear"),
    "male": ("男声·沉雅", "male · deep"),
    "male_clear": ("男声·清朗", "male · bright"),
}
DEFAULT_VOICE = "male"


def _chunks(text: str) -> List[str]:
    text = " ".join(str(text or "").split())
    if len(text) <= MAX_CHUNK:
        return [text] if text else []
    out: List[str] = []
    buf = ""
    for ch in text:
        buf += ch
        if len(buf) >= MAX_CHUNK and ch in "。！？!?；;，,、\n ":
            out.append(buf.strip())
            buf = ""
    if buf.strip():
        out.append(buf.strip())
    final: List[str] = []
    for part in out:
        while len(part) > MAX_CHUNK:
            final.append(part[:MAX_CHUNK])
            part = part[MAX_CHUNK:]
        if part:
            final.append(part)
    return final[:8]


async def _edge_synthesize(text: str, voice_key: str, lang: str, out: Path) -> None:
    import edge_tts  # type: ignore

    zh_voice, en_voice = VOICES.get(voice_key, VOICES[DEFAULT_VOICE])
    voice = en_voice if lang == "en" else zh_voice
    communicate = edge_tts.Communicate(
        text,
        voice,
        rate="-12%",   # 古风叙述：慢一点，给句子留气口
        pitch="-2Hz",
        volume="+0%",
    )
    await asyncio.wait_for(communicate.save(str(out)), timeout=30)
    if not out.exists() or out.stat().st_size < 500:
        raise RuntimeError("edge tts empty")


async def _fetch_baidu_chunk(client: httpx.AsyncClient, text: str, lang: str) -> bytes:
    url = (
        "https://fanyi.baidu.com/gettts?lan={}&text={}&spd=4&source=web".format(
            "en" if lang == "en" else "zh", quote(text[:MAX_CHUNK], safe="")
        )
    )
    last: Optional[Exception] = None
    for _ in range(2):
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200 and len(resp.content) > 500:
                return resp.content
            last = RuntimeError("tts http {}".format(resp.status_code))
        except Exception as exc:  # pragma: no cover - network
            last = exc
        await asyncio.sleep(0.35)
    raise RuntimeError(str(last or "tts failed"))


async def _concat(chunk_paths: List[Path], out: Path) -> None:
    if len(chunk_paths) == 1:
        shutil.copyfile(chunk_paths[0], out)
        return
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg missing")
    lst = out.with_suffix(".txt")
    lst.write_text("\n".join("file '{}'".format(str(p)) for p in chunk_paths), encoding="utf-8")
    try:
        proc = await asyncio.create_subprocess_exec(
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(lst),
            "-c", "copy", str(out),
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
        )
        _, err = await asyncio.wait_for(proc.communicate(), timeout=30)
        if proc.returncode != 0:
            raise RuntimeError((err or b"").decode("utf-8", "replace")[:300])
    finally:
        try:
            lst.unlink()
        except Exception:
            pass


async def _baidu_synthesize(text: str, lang: str, out: Path) -> None:
    parts = _chunks(text)
    if not parts:
        raise ValueError("empty")
    tmpdir = Path(tempfile.mkdtemp(prefix="rjtts_", dir=str(CACHE_DIR)))
    paths: List[Path] = []
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=8.0)) as client:
            for i, part in enumerate(parts):
                data = await _fetch_baidu_chunk(client, part, lang)
                p = tmpdir / ("{:02d}.mp3".format(i))
                p.write_bytes(data)
                paths.append(p)
        await _concat(paths, out)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


async def _synthesize(text: str, lang: str, voice_key: str = DEFAULT_VOICE) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    voice_key = voice_key if voice_key in VOICES else DEFAULT_VOICE
    key = hashlib.sha256(
        ("edge-v2|{}|{}|{}".format(lang, voice_key, text)).encode("utf-8")
    ).hexdigest()[:32]
    out = CACHE_DIR / ("tts_{}.mp3".format(key))
    if out.exists() and out.stat().st_size > 500:
        return out
    tmp = out.with_suffix(".tmp.mp3")
    try:
        await _edge_synthesize(text, voice_key, lang, tmp)
        tmp.replace(out)
        return out
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except Exception:
            pass
    # 网络/语音服务失败时退回百度；不能因为 TTS 故障阻塞阅读。
    await _baidu_synthesize(text, lang, out)
    return out


@router.get("/v1/tts")
async def tts(
    request: Request,
    text: str = Query(min_length=1, max_length=MAX_TEXT),
    lang: str = Query(default="zh", pattern="^(zh|en)$"),
    voice: str = Query(default=DEFAULT_VOICE),
    token: str = Query(default=""),
    session: AsyncSession = Depends(get_db),
) -> FileResponse:
    # <audio src> 无法携带 Authorization 头，改用 query token 鉴权；仍校验随机会话。
    from .. import auth as auth_mod

    player = await auth_mod.resolve(session, token or "")
    if player is None:
        raise HTTPException(status_code=401, detail="请先登录")
    ip = request.client.host if request.client else "unknown"
    if settings.app_env != "test" and not _allow(ip):
        raise HTTPException(status_code=429, detail="语音合成过于频繁，请稍后再试", headers={"Retry-After": "60"})
    try:
        path = await _synthesize(text, lang, voice)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail="语音合成暂不可用") from exc
    return FileResponse(
        path,
        media_type="audio/mpeg",
        headers={"Cache-Control": "public, max-age=86400, immutable"},
    )
