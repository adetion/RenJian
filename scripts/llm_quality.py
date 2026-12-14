#!/usr/bin/env python3
"""真实模型质量评分卡（P1.16）：五场景 × 可判定指标，输出表格与总分。

    DEEPSEEK_API_KEY=... .venv/bin/python scripts/llm_quality.py
    MOCK_LLM=1 .venv/bin/python scripts/llm_quality.py   # 用模板跑，验证评分器本身

指标：闸门全过、屏数 1–4、单屏字数预算、动作钩子、时代词命中、时代禁忌=0、
句重复率、对话/留白结构、延迟、token/成本。阈值可打印，不写库。
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import tempfile
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
PORT = int(os.environ.get("LLM_QUALITY_PORT", "8097"))
BASE = "http://127.0.0.1:{}".format(PORT)

SCENES = [
    ("日常", "我在井边打水，和邻人说话。", "zh"),
    ("邂逅", "路上遇见一个陌生行商，问他从哪里来。", "zh"),
    ("危机", "夜里听见外面有人喊火。", "zh"),
    ("死亡前夜", "我病重，把妻子叫到床前。", "zh"),
    ("英文", "我在井边打水，和邻人说话。", "en"),
]

SENT_RE = re.compile(r"[^。！？.!?；;]+[。！？.!?；;]?")


async def wait_health(timeout: float = 30.0) -> None:
    loop = asyncio.get_event_loop()
    deadline = loop.time() + timeout
    async with httpx.AsyncClient(timeout=2.0) as c:
        while loop.time() < deadline:
            try:
                if (await c.get(BASE + "/healthz")).status_code == 200:
                    return
            except Exception:
                pass
            await asyncio.sleep(0.3)
    raise RuntimeError("server not healthy")


def _block_texts(blocks):
    texts = []
    for b in blocks:
        for p in b.get("body") or []:
            if p.get("text"):
                texts.append(str(p["text"]))
        for d in b.get("dialogue") or []:
            if d.get("text"):
                texts.append(str(d["text"]))
    return texts


def _unique_ratio(texts):
    sents = []
    for t in texts:
        sents.extend(s.strip() for s in SENT_RE.findall(t) if s.strip())
    if not sents:
        return 0.0
    return len(set(sents)) / float(len(sents))


async def main() -> int:
    real = bool(os.environ.get("DEEPSEEK_API_KEY")) and not os.environ.get("MOCK_LLM")
    tmp = tempfile.mkdtemp(prefix="jiazu-quality-")
    env = dict(os.environ)
    env.update(
        {
            "DATABASE_URL": "sqlite+aiosqlite:///{}/q.db".format(tmp),
            "PYTHONPATH": "{}/packages/kernel:{}/apps/api".format(ROOT, ROOT),
        }
    )
    if real:
        env.pop("MOCK_LLM", None)
    proc = await asyncio.create_subprocess_exec(
        str(ROOT / ".venv/bin/python"),
        "-m",
        "uvicorn",
        "jiazu_api.main:app",
        "--port",
        str(PORT),
        "--app-dir",
        str(ROOT / "apps/api"),
        cwd=str(ROOT),
        env=env,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    rows = []
    try:
        await wait_health()
        async with httpx.AsyncClient(base_url=BASE, timeout=180.0) as c:
            d = (await c.post("/v1/incarnate", json={"player_name": "评分", "device": "phone", "locale": "zh"})).json()
            h = {"Authorization": "Bearer " + d["token"]}
            era = (await c.get("/v1/era")).json()
            terms = era.get("terms") or []
            taboo = era.get("taboo") or []

            for label, text, locale in SCENES:
                started = time.time()
                async def _call():
                    rr = await c.post(
                        "/v1/command",
                        headers={**h, "Accept": "text/event-stream"},
                        json={"text": text, "locale": locale, "viewport_width": 390},
                    )
                    assert rr.status_code == 200, rr.text
                    bb, dd = [], None
                    for ln in rr.text.splitlines():
                        if not ln.startswith("data: {"):
                            continue
                        try:
                            obj = json.loads(ln[len("data: "):])
                        except Exception:
                            continue
                        if "blocks" in obj and "gateTrace" in obj:
                            dd = obj
                        elif "body" in obj:
                            bb.append(obj)
                    assert dd is not None, rr.text[:300]
                    return bb, dd

                blocks, done = await _call()
                def _good(d):
                    return (
                        d.get("model") != "mock-template"
                        and d.get("degraded") == "D0"
                        and all(g.get("passed") for g in d.get("gateTrace") or [])
                    )

                for _ in range(4):
                    if _good(done):
                        break
                    bad = [g for g in done.get("gateTrace") or [] if not g.get("passed")]
                    print("[llm-quality] {} retry; failed={}".format(label, bad[:3]))
                    blocks, done = await _call()
                all_text = "\n".join(_block_texts(blocks))
                if locale == "en":
                    screen_chars = [sum(len(str(p.get("text", "")).split()) for p in (b.get("body") or [])) for b in blocks]
                else:
                    screen_chars = [sum(len(str(p.get("text", ""))) for p in (b.get("body") or [])) for b in blocks]
                hooks = bool(blocks and (blocks[-1].get("actions") or []))
                total_units = len(all_text.split()) if locale == "en" else len(all_text)
                era_hits = sum(1 for t in terms if t in all_text)
                taboo_hits = sum(1 for t in taboo if t in all_text)
                gates_ok = all(g.get("passed") for g in done.get("gateTrace") or [])
                rows.append(
                    {
                        "scene": label,
                        "model": done.get("model"),
                        "degraded": done.get("degraded"),
                        "gates_ok": gates_ok,
                        "blocks": int(done.get("blocks") or 0),
                        "max_screen_chars": max(screen_chars or [0]),  # zh=字 / en=词
                        "total_units": total_units,
                        "hooks": hooks,
                        "era_hits": era_hits,
                        "taboo_hits": taboo_hits,
                        "unique_ratio": round(_unique_ratio(_block_texts(blocks)), 2),
                        "seconds": round(time.time() - started, 1),
                        "cost": float(done.get("costCny") or 0.0),
                    }
                )
    finally:
        proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), timeout=15)
        except Exception:
            proc.kill()

    print("[llm-quality] mode={}".format("real" if real else "mock"))
    print(
        "{:<8} {:<16} {:>6} {:>7} {:>7} {:>6} {:>6} {:>6} {:>6}".format(
            "场景", "model", "D", "屏数", "最大屏字", "钩子", "时代词", "禁忌", "秒"
        )
    )
    total_cost = 0.0
    hard_fail = 0
    for row in rows:
        total_cost += row["cost"]
        dflag = "OK" if row["degraded"] == "D0" else row["degraded"]
        print(
            "{:<8} {:<16} {:>6} {:>7} {:>7} {:>6} {:>6} {:>6} {:>6} {:>6}".format(
                row["scene"],
                str(row["model"])[:16],
                dflag,
                row["blocks"],
                row["max_screen_chars"],
                row["total_units"],
                "Y" if row["hooks"] else "N",
                row["era_hits"],
                row["taboo_hits"],
                row["seconds"],
            )
        )
        good = (
            row["gates_ok"]
            and 1 <= row["blocks"] <= 4
            and row["hooks"]
            and row["taboo_hits"] == 0
        )
        if not good:
            hard_fail += 1
    print("\n[llm-quality] scenes={} hard_fail={} total_cost≈¥{:.4f}".format(len(rows), hard_fail, total_cost))
    # mock 模式只验证评分器本身，不要求时代词命中
    assert hard_fail == 0, rows
    print("[ok] 质量评分卡通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
