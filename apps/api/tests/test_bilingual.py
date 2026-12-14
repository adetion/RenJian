"""C14 双语链路：locale=en 必须返回英文正文、事实包 hash 存在、闸门通过。"""

from __future__ import annotations

import json
import re

from conftest import auth_headers, incarnate


def _parse_sse(raw: str) -> list[dict]:
    out = []
    for block in raw.split("\n\n"):
        data = [ln[5:].strip() for ln in block.splitlines() if ln.startswith("data:")]
        if not data:
            continue
        try:
            out.append(json.loads("\n".join(data)))
        except json.JSONDecodeError:
            continue
    return out


async def _command(client, headers, text: str, locale: str) -> str:
    resp = await client.post(
        "/v1/command",
        headers={**headers, "Accept": "text/event-stream"},
        json={"text": text, "locale": locale, "viewport_width": 390},
    )
    assert resp.status_code == 200, resp.text
    return resp.text


async def test_english_command_is_english(client):
    data = await incarnate(client, "双语者", locale="en")
    headers = {"Authorization": "Bearer " + data["token"]}
    raw = await _command(client, headers, "look", "en")
    blocks = [b for b in _parse_sse(raw) if "body" in b]
    assert blocks, raw[:400]
    text = " ".join(p.get("text", "") for b in blocks for p in b.get("body", []))
    assert text.strip()
    zh_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    en_chars = len(re.findall(r"[A-Za-z]", text))
    assert en_chars > 20, text
    assert zh_chars == 0, "英文 locale 不应出现中文正文: " + text
    for b in blocks:
        assert b.get("locale") == "en"
        assert b.get("fact_pack_hash")
        gates = (b.get("meta") or {}).get("gates") or []
        assert all(g.get("passed") for g in gates), gates


async def test_zh_en_share_factpack_structure(client):
    headers = await auth_headers(client, "对照者")
    zh = [b for b in _parse_sse(await _command(client, headers, "看", "zh")) if "body" in b]
    en_data = await incarnate(client, "对照者2", locale="en")
    en_headers = {"Authorization": "Bearer " + en_data["token"]}
    en = [b for b in _parse_sse(await _command(client, en_headers, "look", "en")) if "body" in b]
    assert zh and en
    # 两侧都必须带 fact_pack_hash、locale 正确、分屏块数 ≥1
    assert all(b.get("fact_pack_hash") for b in zh + en)
    assert zh[0]["locale"] == "zh" and en[0]["locale"] == "en"
    assert len(zh) >= 1 and len(en) >= 1
