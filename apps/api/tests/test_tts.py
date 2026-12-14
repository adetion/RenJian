"""朗读：服务端 TTS 路由与中文切片。"""

from __future__ import annotations

from pathlib import Path


def test_tts_chunks_are_bounded():
    from jiazu_api.routes import tts

    text = "人间一世，草木一秋。" * 80
    chunks = tts._chunks(text)
    assert chunks
    assert all(len(x) <= tts.MAX_CHUNK for x in chunks)
    assert len(chunks) <= 8


async def test_tts_endpoint_returns_audio(client, monkeypatch, tmp_path):
    from conftest import incarnate
    from jiazu_api.routes import tts

    async def fake(text: str, lang: str, voice_key: str = "male") -> Path:
        p = tmp_path / "fake.mp3"
        p.write_bytes(b"ID3" + b"\x00" * 800)
        return p

    monkeypatch.setattr(tts, "_synthesize", fake)
    data = await incarnate(client, name="朗读者")
    token = data["token"]
    r = await client.get("/v1/tts", params={"text": "人间一世。", "lang": "zh", "token": token})
    assert r.status_code == 200, r.text
    assert r.headers.get("content-type", "").startswith("audio/mpeg")
    assert len(r.content) > 500


async def test_tts_endpoint_requires_auth(client):
    r = await client.get("/v1/tts", params={"text": "人间一世。", "lang": "zh"})
    assert r.status_code == 401, r.text
