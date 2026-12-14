#!/usr/bin/env python3
"""批量扩充上一纪元（杜撰）仿真数据；幂等。"""
from __future__ import annotations
import json, os
from datetime import datetime, timezone
import pymysql
from sqlalchemy.engine import make_url
from jiazu_api.preheat_data import STAGES, FAMILIES
from jiazu_api.preheat_text import artifact_body

SURNAMES = ["风", "云", "姜", "玄", "燧", "涂", "共", "巫", "巴", "蜀", "羌", "狄", "戎", "夷", "越", "濮", "庸", "卢", "彭", "豕"]
GIVEN = ["砚", "禾", "宁", "安", "石", "知", "微", "秀", "鸾", "清", "和", "远", "川", "岳", "秋", "白", "青", "临", "望", "归", "素", "问", "舟", "亭", "南", "朔", "既", "明", "晏", "照"]
PLACES = ["北原·风谷", "西水·云台", "南泽·姜原", "东林·玄谷", "中土·燧野", "旧水·渡口", "陶丘·火塘", "星台·石室"]
CARRIERS = ["rubbing", "record", "letter", "inscription", "oral", "contract"]


def url() -> str:
    raw = os.environ.get("DATABASE_URL", "")
    if not raw:
        for line in open(".env", encoding="utf-8"):
            if line.startswith("DATABASE_URL="):
                raw = line.split("=", 1)[1].strip(); break
    return raw.replace("mysql+aiomysql", "mysql+pymysql")


def main() -> None:
    u = make_url(url())
    conn = pymysql.connect(host=u.host, port=u.port or 3306, user=u.username, password=u.password, database=u.database, charset="utf8mb4")
    cur = conn.cursor()
    # 20 条额外家族线
    fam_rows = []
    for i in range(20):
        fid = "EF-B-{:02d}".format(i + 1)
        fam_rows.append((fid, "era_prev_001", SURNAMES[i] + "氏", "PRE-0{}".format(i % 7 + 1), json.dumps({"home": PLACES[i % len(PLACES)], "fictional": True}, ensure_ascii=False)))
    cur.executemany("INSERT IGNORE INTO epoch_family (id,epoch_id,line_name,main_stage,meta) VALUES (%s,%s,%s,%s,%s)", fam_rows)
    # 3000 人
    people = []
    for i in range(3000):
        st = STAGES[i % len(STAGES)][0]
        fid = ("EF-B-{:02d}".format(i % 20 + 1) if i % 3 else "EF-0{}".format(i % 5 + 1))
        name = SURNAMES[i % len(SURNAMES)] + GIVEN[(i // 7) % len(GIVEN)] + GIVEN[(i // 11 + 3) % len(GIVEN)]
        by = i % 8
        people.append(("EP-B-{:05d}".format(i + 1), "era_prev_001", fid, name, by, by + 30 + i % 40, st,
                       "守火者" if i % 5 else ["结绳者", "铸鼎人", "观星者", "迁徙者", "抄铭者"][i % 5], "上古纪元杜撰人物；用于跨纪元残留与家族树占位。",
                       json.dumps({"fictional": True, "seed": "bulk"}, ensure_ascii=False)))
    cur.executemany("INSERT IGNORE INTO epoch_person (id,epoch_id,family_id,name,birth_year,death_year,stage_code,role,bio,meta) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", people)
    # 6000 件残卷/碑刻/口述
    arts = []
    for i in range(6000):
        st = STAGES[i % len(STAGES)][0]
        fid = ("EF-B-{:02d}".format(i % 20 + 1) if i % 4 else "EF-0{}".format(i % 5 + 1))
        title = "{}氏{}·{:04d}".format(SURNAMES[i % len(SURNAMES)], ["鼎铭", "龟甲", "结绳", "陶片", "星图", "口述"][i % 6], i + 1)
        body = artifact_body(
            i, title=title, stage=STAGES[i % len(STAGES)][1] + "·" + STAGES[i % len(STAGES)][2],
            place=PLACES[i % len(PLACES)], family=SURNAMES[i % len(SURNAMES)] + "氏",
            carrier=CARRIERS[i % len(CARRIERS)],
        )
        vis = "public" if i % 10 < 7 else ("family" if i % 10 < 9 else "private")
        arts.append(("EA-B-{:05d}".format(i + 1), "era_prev_001", st, fid, CARRIERS[i % len(CARRIERS)], title, body, vis, 1 if i % 17 == 0 else 0, "上古纪元杜撰残卷", json.dumps({"fictional": True, "seed": "bulk"}, ensure_ascii=False)))
    cur.executemany("INSERT IGNORE INTO epoch_artifact (id,epoch_id,stage_code,family_id,carrier,title,body,visibility,residue_candidate,source,meta) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", arts)
    # 1500 个事件
    events = []
    for i in range(1500):
        st = STAGES[i % len(STAGES)][0]
        events.append(("EE-B-{:05d}".format(i + 1), "era_prev_001", st, i % 8, ["无", "春", "夏", "秋", "冬"][i % 5],
                       "{}·{}".format(STAGES[i % len(STAGES)][1], ["天火", "洪水", "铸鼎", "失星", "断绳", "迁徙", "余烬"][i % 7]),
                       "上古纪元杜撰事件；细节残缺，允许互相矛盾。", "bulk", json.dumps({"fictional": True}, ensure_ascii=False)))
    cur.executemany("INSERT IGNORE INTO epoch_event (id,epoch_id,stage_code,game_year,season,title,body,kind,meta) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", events)
    conn.commit()
    print("bulk preheat done: families20 people3000 artifacts6000 events1500")
    conn.close()

if __name__ == "__main__":
    main()
