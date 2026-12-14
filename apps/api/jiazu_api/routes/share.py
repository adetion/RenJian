"""分享页与 OG 图卡：为列传/功业/纪元生成可转发、可索引的 HTML 与 SVG 卡。"""

from __future__ import annotations

import json
from html import escape

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models
from . import get_db

router = APIRouter(tags=["share"])

_BASE = "https://renjian.wop.cc"


def _js_string(s: str) -> str:
    """把文本塞进 <script> 的 JS 字符串字面量：JSON 转义，再把 < 转成 \\u003c 防止 </script> 逃逸。"""
    return json.dumps(str(s or ""), ensure_ascii=False).replace("<", "\\u003c")


def _svg_card(title: str, desc: str, footer: str = "人间 · The Mortal World") -> Response:
    def wrap(s: str, n: int, max_lines: int):
        s = " ".join(str(s or "").split())
        return [s[i : i + n] for i in range(0, len(s), n)][:max_lines] or [""]

    tlines = wrap(title, 11, 3)
    dlines = wrap(desc, 17, 4)
    esc = lambda x: escape(str(x or ""))
    tspans = "".join(
        '<text x="60" y="%d" font-size="56" fill="#2b2b2b" font-family="serif">%s</text>' % (150 + i * 70, esc(line))
        for i, line in enumerate(tlines)
    )
    dspans = "".join(
        '<text x="62" y="%d" font-size="30" fill="#5a5148" font-family="serif">%s</text>' % (150 + len(tlines) * 70 + 50 + i * 44, esc(line))
        for i, line in enumerate(dlines)
    )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">'
        '<rect width="1200" height="630" fill="#f4efe6"/>'
        '<rect x="30" y="30" width="1140" height="570" fill="none" stroke="#b85a4b" stroke-width="3" opacity="0.5"/>'
        + tspans
        + dspans
        + '<text x="60" y="590" font-size="24" fill="#9a8f80" font-family="serif">%s</text>' % esc(footer)
        + "</svg>"
    )
    return Response(content=svg, media_type="image/svg+xml")


def _page(title: str, desc: str, url: str, lines: list, image: str = "") -> HTMLResponse:
    esc = lambda s: escape(str(s or ""))
    metas = [("title", title), ("description", desc), ("type", "article"), ("url", url)]
    if image:
        metas.append(("image", image))
    og = "".join('<meta property="og:%s" content="%s" />' % (k, esc(v)) for k, v in metas)
    body = "".join("<p>%s</p>" % esc(x) for x in lines if x)
    html = (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8" />'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />'
        "<title>%s</title>%s</head>"
        '<body style="font-family:serif;max-width:640px;margin:2rem auto;padding:0 1rem;line-height:1.9">'
        "<h1>%s</h1>%s"
        '<p><a href="%s/">人间 · The Mortal World</a></p></body></html>'
    ) % (esc(title), og, esc(title), body, _BASE)
    return HTMLResponse(html)


@router.get("/og/archive/{archive_id}.svg")
async def og_archive(archive_id: str, session: AsyncSession = Depends(get_db)) -> Response:
    a = await session.get(models.LifeArchive, archive_id)
    if a is None or a.visibility != "public":
        return Response(status_code=404)
    return _svg_card(a.title_zh or ("列传·" + (a.name_zh or "")), a.epitaph_zh or a.biography_zh or "")


@router.get("/og/honor/{honor_id}.svg")
async def og_honor(honor_id: str, session: AsyncSession = Depends(get_db)) -> Response:
    h = await session.get(models.HonorRecord, honor_id)
    if h is None:
        return Response(status_code=404)
    return _svg_card(h.title or "功业", h.text or "")


@router.get("/og/era/{season_id}.svg")
async def og_era(season_id: str, session: AsyncSession = Depends(get_db)) -> Response:
    season = await session.get(models.Season, season_id)
    if season is None:
        return Response(status_code=404)
    return _svg_card(season.title_zh or "纪元志", "本纪元列传与乡贤，皆在此卷。")


def _archive_page(a: models.LifeArchive) -> HTMLResponse:
    esc = lambda s: escape(str(s or ""))
    legacy = a.legacy if isinstance(a.legacy, dict) else {}
    posthumous = legacy.get("posthumous")
    theme = str(legacy.get("storyTheme") or "")
    chapters = legacy.get("chapters") or []
    digest = legacy.get("digest") if isinstance(legacy.get("digest"), dict) else {}
    places = legacy.get("places") or digest.get("places") or []
    title = a.title_zh or ("列传·" + (a.name_zh or ""))
    chapter_html = ""
    for c in chapters:
        if not isinstance(c, dict):
            continue
        beats = [b.get("text") if isinstance(b, dict) else b for b in (c.get("beats") or [])]
        if not beats:
            continue
        chapter_html += '<section class="chapter"><h2>%s</h2>%s</section>' % (
            esc(c.get("titleZh") or c.get("title") or ""),
            "".join("<p>%s</p>" % esc(b) for b in beats if b),
        )
    places_html = ""
    if places:
        places_html = '<div class="places"><h2>行 迹</h2>%s</div>' % "".join(
            "<span>%s<i>%s</i></span>" % (esc(p.get("label") if isinstance(p, dict) else p), esc((p or {}).get("visits") if isinstance(p, dict) else ""))
            for p in places[:8]
        )
    body = (chapter_html + places_html) or "<p>%s</p>" % esc((a.biography_zh or "")[:1600]).replace("\n", "</p><p>")
    narration = " ".join([str(a.epitaph_zh or ""), theme] + [str(p.get("label") if isinstance(p, dict) else p) for p in places[:8]] + [str(b) for c in chapters if isinstance(c, dict) for b in (c.get("beats") or []) if isinstance(b, (str, dict))])[:4000]
    html = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>%s</title>
<meta property="og:title" content="%s" /><meta property="og:description" content="%s" /><meta property="og:image" content="%s" /><meta name="twitter:card" content="summary_large_image" />
<style>
:root{--paper:#f2eadb;--ink:#2d261d;--soft:#6f6252;--gold:#a07a45;--zhu:#8d3b2e}
*{box-sizing:border-box}body{margin:0;background:#14100b;color:var(--ink);font-family:"Songti SC","Noto Serif CJK SC",serif}
.scroll{max-width:760px;margin:28px auto;padding:38px 26px 48px;background:linear-gradient(160deg,#f6efe2,#e8dcc6);border:1px solid #b99a62;box-shadow:0 24px 80px rgba(0,0,0,.5);position:relative}
.scroll:before{content:"";position:absolute;inset:10px;border:1px solid rgba(141,59,46,.28);pointer-events:none}
.kicker{letter-spacing:.35em;color:var(--gold);font-size:12px;text-align:center}
h1{font-size:34px;letter-spacing:.18em;text-align:center;margin:10px 0 4px}
.meta{text-align:center;color:var(--soft);font-size:12px;margin-bottom:18px}
.seal{position:absolute;right:26px;top:28px;width:46px;height:46px;border:2px solid var(--zhu);color:var(--zhu);display:grid;place-items:center;font-size:12px;letter-spacing:.1em;opacity:.8}
.epitaph{border-left:3px solid var(--zhu);padding:8px 12px;background:rgba(141,59,46,.06);font-size:14px;line-height:1.8;margin:16px 0}
.chapter{margin:20px 0;padding-top:8px;border-top:1px dashed rgba(160,122,69,.45)}
.chapter h2{font-size:18px;letter-spacing:.12em;color:var(--zhu);margin:0 0 6px}
.chapter p{font-size:14px;line-height:1.95;margin:6px 0;color:#3b3328}
.places{margin:18px 0;padding-top:10px;border-top:1px dashed rgba(160,122,69,.45)}
.places h2{font-size:16px;letter-spacing:.14em;color:var(--zhu);margin:0 0 8px}
.places span{display:inline-flex;align-items:baseline;gap:6px;margin:0 6px 6px 0;padding:4px 9px;border:1px solid rgba(160,122,69,.35);font-size:12px;color:#4a3828;background:rgba(255,252,245,.55)}
.places i{font-style:normal;color:var(--zhu);font-size:10px}
.actions{text-align:center;margin-top:22px}.actions button{font:inherit;padding:8px 18px;border:1px solid var(--gold);background:transparent;color:var(--zhu);cursor:pointer;letter-spacing:.12em}
.footer{text-align:center;color:var(--soft);font-size:11px;margin-top:22px}.footer a{color:var(--gold)}
</style></head><body><main class="scroll">
<div class="seal">%s</div><div class="kicker">人 间 · 列 传</div><h1>%s</h1>
<div class="meta">%s — %s · %s</div>
<div class="epitaph">%s</div>%s
<div class="actions"><button id="readAloud">朗 读</button></div>
<div class="footer"><a href="/">人间 · The Mortal World</a></div>
</main><script>
const text = %s;
document.getElementById("readAloud").addEventListener("click", () => {
  if (!("speechSynthesis" in window)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "zh-CN"; u.rate = .9; speechSynthesis.speak(u);
});
</script></body></html>""" % (
        esc(title), esc(title), esc((a.epitaph_zh or "")[:120]),
        _BASE + "/og/archive/" + a.id + ".svg",
        esc(posthumous or "列传"), esc(title), esc(a.birth_gy), esc(a.death_gy), esc(a.death_cause or ""),
        esc(a.epitaph_zh or ""), body, _js_string(narration),
    )
    return HTMLResponse(html)


@router.get("/share/archive/{archive_id}", response_class=HTMLResponse)
async def share_archive(archive_id: str, session: AsyncSession = Depends(get_db)) -> HTMLResponse:
    a = await session.get(models.LifeArchive, archive_id)
    if a is None or a.visibility != "public":
        return HTMLResponse("<h1>此列传不在公共史册中</h1>", status_code=404)
    return _archive_page(a)


@router.get("/share/honor/{honor_id}", response_class=HTMLResponse)
async def share_honor(honor_id: str, session: AsyncSession = Depends(get_db)) -> HTMLResponse:
    h = await session.get(models.HonorRecord, honor_id)
    if h is None:
        return HTMLResponse("<h1>没有这条记述</h1>", status_code=404)
    lines = [h.text, ("代价：" + h.cost) if h.cost else "", ("见证：" + h.witness) if h.witness else ""]
    return _page(h.title or "功业", h.text or "", _BASE + "/share/honor/" + honor_id, lines, _BASE + "/og/honor/" + honor_id + ".svg")


@router.get("/share/era/{season_id}", response_class=HTMLResponse)
async def share_era(season_id: str, session: AsyncSession = Depends(get_db)) -> HTMLResponse:
    season = await session.get(models.Season, season_id)
    if season is None:
        return HTMLResponse("<h1>没有这个纪元</h1>", status_code=404)
    archives = list(
        (
            await session.execute(
                select(models.LifeArchive)
                .where(models.LifeArchive.season_id == season_id, models.LifeArchive.visibility == "public")
                .order_by(models.LifeArchive.created_at.desc())
                .limit(60)
            )
        )
        .scalars()
        .all()
    )
    worthies = list(
        (
            await session.execute(
                select(models.HonorRecord)
                .where(models.HonorRecord.scope == "locality", models.HonorRecord.era_tag == season.era_tag)
                .limit(40)
            )
        )
        .scalars()
        .all()
    )
    title = season.title_zh or "纪元志"
    lines = [season.title_zh] + ["列传：" + (a.title_zh or a.name_zh) for a in archives][:30] + ["乡贤：" + w.title for w in worthies][:20]
    desc = "本纪元共{}篇列传、{}位乡贤".format(len(archives), len(worthies))
    return _page(title, desc, _BASE + "/share/era/" + season_id, lines, _BASE + "/og/era/" + season_id + ".svg")
