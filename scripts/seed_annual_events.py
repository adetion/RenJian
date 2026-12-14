#!/usr/bin/env python3
"""大规模年度仿真事件：天气/农事/节令；不冒充具体史实。"""
from __future__ import annotations
import json, os
from sqlalchemy import create_engine, text


def url() -> str:
    raw = os.environ.get("DATABASE_URL", "")
    if not raw:
        for line in open(".env", encoding="utf-8"):
            if line.startswith("DATABASE_URL="):
                raw = line.split("=", 1)[1].strip(); break
    return raw.replace("mysql+aiomysql", "mysql+pymysql")


KINDS = [
    ("春", "rain", "春·雨水", "Spring · Rain", "春雨偏多，乡里按旧例修渠。", "Spring rain is heavy; villages repair channels as custom.", {"harvest": 0.04}),
    ("春", "drought", "春·旱", "Spring · Drought", "春旱，井水下降，农人改种耐旱作物。", "A dry spring; wells fall and farmers sow hardy grain.", {"harvest": -0.06}),
    ("夏", "heat", "夏·暑", "Summer · Heat", "暑气早至，市集改在清晨。", "Heat arrives early; the market moves to dawn.", {"health": -1}),
    ("夏", "locust", "夏·蝗", "Summer · Locusts", "夏蝗自东来，田中有捕蝗声。", "Locusts come from the east; fields fill with catching teams.", {"harvest": -0.12}),
    ("秋", "harvest", "秋·收", "Autumn · Harvest", "秋收平顺，里中按旧例分粮。", "The autumn harvest is even; grain is divided by custom.", {"harvest": 0.08}),
    ("秋", "flood", "秋·霖", "Autumn · Flood", "秋雨连旬，低田被淹，粮价微涨。", "Autumn rain lasts for days; low fields flood and grain rises.", {"harvest": -0.1}),
    ("冬", "cold", "冬·寒", "Winter · Cold", "冬寒早至，柴价上涨，老人闭门。", "Cold comes early; firewood rises and elders stay indoors.", {"health": -1}),
    ("冬", "snow", "冬·雪", "Winter · Snow", "大雪封路，行旅暂歇，里中互借柴米。", "Snow closes roads; travellers rest and neighbours lend fuel.", {"travel": -0.1}),
]


def main() -> None:
    e = create_engine(url())
    rows = []
    for year in range(0, 2996):
        # 每年四季，用年份决定一种天气；另有丰年/灾年偏置
        for si, (season, kind, tzh, ten, szh, sen, eff) in enumerate(KINDS):
            k = KINDS[(year * 3 + si) % len(KINDS)]
            season, kind, tzh, ten, szh, sen, eff = k
            rows.append(("%d-%02d" % (year, si + 1), year, year, "simulation", "all", tzh, ten, szh, sen, 0.2, json.dumps(eff, ensure_ascii=False), "simulation"))
    with e.begin() as c:
        for i in range(0, len(rows), 500):
            batch = rows[i:i + 500]
            c.execute(text("""INSERT IGNORE INTO world_events
                (id,game_year,end_game_year,kind,scope,title_zh,title_en,summary_zh,summary_en,severity,effects,source_ref)
                VALUES (:id,:gy,:egy,:kind,:scope,:tzh,:ten,:szh,:sen,:sev,:eff,:src)"""), [
                {"id": r[0], "gy": r[1], "egy": r[2], "kind": r[3], "scope": r[4], "tzh": r[5], "ten": r[6],
                 "szh": r[7], "sen": r[8], "sev": r[9], "eff": r[10], "src": r[11]} for r in batch
            ])
    print("annual events done", len(rows))


if __name__ == "__main__":
    main()
