#!/usr/bin/env python3
"""人物库验收：阶段覆盖、A+B、待考池。"""
from __future__ import annotations
import os
from sqlalchemy import create_engine, text


def db_url() -> str:
    raw = os.environ.get("DATABASE_URL", "")
    if not raw:
        for line in open(".env", encoding="utf-8"):
            if line.startswith("DATABASE_URL="):
                raw = line.split("=", 1)[1].strip(); break
    return raw.replace("mysql+aiomysql", "mysql+pymysql")


def main() -> None:
    e = create_engine(db_url())
    with e.connect() as c:
        total = c.execute(text("select count(*) from person_record")).scalar()
        x0 = c.execute(text("select count(*) from person_record where stage_primary=:s"), {"s": "X-0"}).scalar()
        stages = c.execute(text("select stage_primary, count(*) n from person_record where stage_primary<>:s group by stage_primary order by n"), {"s": "X-0"}).fetchall()
        qualified = sum(1 for _, n in stages if n >= 3000)
        print("# 人物库验收\n")
        print("总人物：{}（其中待考池 {}）".format(total, x0))
        print("\n阶段数：{}；A+B≥3000：{}；不足：{}".format(len(stages), qualified, len(stages) - qualified))
        print("\n| 阶段 | 人数 | 状态 |\n|---|---:|---|")
        for s, n in stages:
            print("| {} | {} | {} |".format(s, n, "达标" if n >= 3000 else "不足"))


if __name__ == "__main__":
    main()
