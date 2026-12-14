# -*- coding: utf-8 -*-
import re, json, os

from pathlib import Path
base = str(Path(__file__).resolve().parents[2])
txt = open(os.path.join(base, "123-人间·宝藏电子书正式文案100页.md"), encoding="utf-8").read()
pub = open(os.path.join(base, "122-人间·宝藏电子书目录与100藏宝点选目.md"), encoding="utf-8").read()

# ---------- pages ----------
chunks = re.split(r"\n### (P\d{3})｜", txt)
pages = []
for i in range(1, len(chunks), 2):
    pid, rest = chunks[i], chunks[i + 1]
    lines = [l.rstrip() for l in rest.splitlines()]
    title = lines[0].strip()
    module = type_ = ""
    body_lines = []
    fields = {}
    footer = ""
    # find meta line
    meta_idx = None
    for idx, l in enumerate(lines):
        m = re.match(r"^\*\*(.+?)｜(.+?)\*\*$", l.strip())
        if m:
            module, type_ = m.group(1), m.group(2)
            meta_idx = idx
            break
    if meta_idx is None:
        raise SystemExit("meta missing " + pid)
    for l in lines[meta_idx + 1:]:
        ls = l.strip()
        if ls.startswith("〔") and "〕" in ls:
            k, v = ls[1:].split("〕", 1)
            fields[k] = v.strip()
        elif ls.startswith("*《人间·宝藏》"):
            footer = ls.strip("*")
    body = ""
    for l in lines[meta_idx + 1:]:
        if l.strip().startswith("〔"):
            break
        body += l.strip()
    pages.append({
        "id": pid, "title": title, "module": module, "type": type_,
        "body": body, "clue": fields.get("线索", ""), "alt": fields.get("可查", ""),
        "source": fields.get("出处", ""), "rubric": fields.get("书页按", ""),
        "note": fields.get("页注", ""), "footer": footer,
    })
assert len(pages) == 100, len(pages)

# 122 选目 ID -> 123 页码
point_page = {}
for l in pub.splitlines():
    m = re.match(r"^\| ((?:M\d\d|Q\d|X)-\d\d) \| .*? \| (P\d{3}) \|$", l)
    if m:
        point_page[m.group(1)] = m.group(2)
print("point map", len(point_page))


# ---------- maps ----------
maps = []
for l in pub.splitlines():
    m = re.match(r"^\| (M\d\d) (.+?) \| (.+?) \| (.+?) \| (M\d\d-\d\d.*?) \|$", l)
    if m:
        mid, name, mapname, locs, pts = m.groups()
        maps.append({"id": mid, "name": name, "map": mapname, "locations": locs,
                     "points": [point_page[x.strip()] for x in pts.split("、") if x.strip()]})
assert len(maps) == 21, len(maps)

# ---------- questions ----------
questions = []
for l in pub.splitlines():
    m = re.match(r"^\| (问\d) \| (.+?) \| (.+?) \| (.+?) \| (Q\d-\d\d.*?) \|$", l)
    if m:
        qid, phase, q, says, pts = m.groups()
        questions.append({"id": qid, "phase": phase, "question": q, "says": says,
                          "points": [point_page[x.strip()] for x in pts.split("、") if x.strip()]})
assert len(questions) == 7, len(questions)

page_ids = {p["id"] for p in pages}
for mp in maps:
    for p in mp["points"]:
        assert p in page_ids, (mp["id"], p)
for q in questions:
    for p in q["points"]:
        assert p in page_ids, (q["id"], p)

data = {
    "meta": {
        "title": "人间·宝藏",
        "subtitle": "THE TREASURE OF RENJIAN",
        "season": "第一赛季·西周元年",
        "version": "v1.0 · 网页版",
        "ai": "AI 辅助·人工校订",
        "license": "非卖品 · 免费 · 不进入商业发行",
        "codePrefix": "RJ-WEB-2027",
    },
    "pages": pages,
    "maps": maps,
    "questions": questions,
}

out = os.path.join(base, "ebook", "data", "book.js")
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    f.write("window.RJ_BOOK = ")
    json.dump(data, f, ensure_ascii=False, indent=1)
    f.write(";\n")
print("wrote", out, "pages", len(pages), "maps", len(maps), "questions", len(questions))
