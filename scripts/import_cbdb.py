#!/usr/bin/env python3
"""批量导入 CBDB 真实人物到人物库。数据来源：CBDB SQLite 快照。"""
from __future__ import annotations
import argparse, json, os, sqlite3
from datetime import datetime, timezone
import pymysql
from sqlalchemy.engine import make_url
from jiazu_api import stages

PREFIX = {
    "western_zhou": "WZ", "spring_autumn": "CQ", "warring_states": "ZG", "qin": "Q",
    "western_han": "XH", "eastern_han": "DH", "three_kingdoms": "SG",
    "western_jin": "XJ", "eastern_jin": "DJ", "northern_southern": "NC",
    "sui": "S", "tang": "T", "five_dynasties": "WD", "northern_song": "BS",
    "southern_song": "NS", "liao_jin_xia": "LJ", "yuan": "Y", "ming": "M",
    "qing": "QING", "republic": "MG",
}


def stage_code(game_year: int) -> str:
    m = stages.module_for(game_year)
    p = PREFIX.get(m["moduleId"], "X")
    idx = int(m.get("stageIndex", -1))
    if idx < 0:
        n = max(1, int(m.get("stageCount") or 1))
        start, end = int(m["startYear"]), int(m["endYear"])
        idx = min(n - 1, int((game_year - start) * n / max(1, end - start + 1)))
    return "{}-{}".format(p, idx + 1)


def year_to_game(y):
    if y in (None, ""):
        return None
    return 1046 + int(y)


def db_url() -> str:
    raw = os.environ.get("DATABASE_URL", "")
    if not raw:
        for line in open(".env", encoding="utf-8"):
            if line.startswith("DATABASE_URL="):
                raw = line.split("=", 1)[1].strip(); break
    return raw.replace("mysql+aiomysql", "mysql+pymysql")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sqlite", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch", type=int, default=250)
    args = ap.parse_args()
    s = sqlite3.connect(args.sqlite)
    addrs = {int(r[0]): (r[1] or "") for r in s.execute("select c_addr_id,c_name_chn from ADDR_CODES")}
    statuses = {int(r[0]): (r[1] or "") for r in s.execute("select c_status_code,c_status_desc_chn from STATUS_CODES")}
    kinlabels = {int(r[0]): (r[1] or "") for r in s.execute("select c_kincode,c_kinrel_chn from KINSHIP_CODES")}
    alts = {}
    for pid, name in s.execute("select c_personid,c_alt_name_chn from ALTNAME_DATA where c_alt_name_chn is not null"):
        if pid not in alts: alts[pid] = []
        if len(alts[pid]) < 5: alts[pid].append(name)
    kins = {}
    for pid, kid, code in s.execute("select c_personid,c_kin_id,c_kin_code from KIN_DATA"):
        if pid not in kins: kins[pid] = []
        if len(kins[pid]) < 12: kins[pid].append((kid, kinlabels.get(code, str(code))))
    addrp = {}
    for pid, aid in s.execute("select c_personid,c_addr_id from BIOG_ADDR_DATA order by c_personid,c_sequence"):
        if pid not in addrp and aid in addrs: addrp[pid] = addrs[aid]
    statp = {}
    for pid, code in s.execute("select c_personid,c_status_code from STATUS_DATA order by c_personid,c_sequence"):
        if pid not in statp: statp[pid] = statuses.get(code, "")
    u = make_url(db_url())
    conn = pymysql.connect(host=u.host, port=u.port or 3306, user=u.username, password=u.password, database=u.database, charset="utf8mb4", autocommit=False)
    cur = conn.cursor()
    rows = []
    index_rows = []
    seen = 0
    now = datetime.now(timezone.utc).isoformat()
    sql = "INSERT IGNORE INTO person_record (person_id,name,alias,gender,birth_year,death_year,active_period,native_place,residence,social_status,occupation,kinship,marriage,career,works,social_network,events,biography_text,source_level,source_refs,reconstruction_basis,confidence_score,stage_primary,stage_related,version,revision_history) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
    if True:
        cur.execute("INSERT IGNORE INTO source_catalog (source_id,source_type,title,volume,entry,url,database_id,license_note) VALUES ('S-CBDB','database','China Biographical Database (CBDB)',%s,%s,%s,'cbdb','CBDB Data Licensing Terms; non-commercial research use; cite CBDB')", ("20261024", "Harvard CBDB SQLite snapshot", "https://cbdb.hsites.harvard.edu/"))
        conn.commit()
        for row in s.execute("select c_personid,c_name_chn,c_index_year,c_birthyear,c_deathyear,c_female,c_notes from BIOG_MAIN"):
            pid, name, index_year, birth, death, female, notes = row
            name = (name or "").strip()
            if not name or name in ("未詳", "不详"):
                continue
            gy = year_to_game(index_year if index_year not in (None, 0) else (birth or death))
            # 无法定年的人物不伪造阶段，统一放入“待考”池。
            if gy is None:
                code = "X-0"
            else:
                code = stage_code(gy)
            klist = [{"personId": "P-CBDB-{}".format(k), "relation": rel} for k, rel in kins.get(pid, [])]
            place = (addrp.get(pid) or "")[:120]
            status = (statp.get(pid) or "")[:60]
            level = "A" if birth not in (None, 0) and death not in (None, 0) else "B"
            conf = 0.95 if level == "A" else 0.55
            bio = ("CBDB #{}。{}".format(pid, (notes or "").strip())).strip()[:4000]
            active_period = "待考" if gy is None else "活动年约 {}".format(gy)
            rows.append((
                "P-CBDB-{}".format(pid), name[:96], json.dumps(alts.get(pid, []), ensure_ascii=False),
                "female" if female == 1 else ("male" if female == 0 else "unknown"),
                int(birth) if birth else None, int(death) if death else None,
                active_period, place, json.dumps([place], ensure_ascii=False) if place else "[]",
                status or "士民", "[]", json.dumps({"kinship": klist}, ensure_ascii=False),
                "[]", "[]", "[]", "[]", "[]", bio, level,
                json.dumps([{"sourceId": "S-CBDB", "cbdbId": pid}], ensure_ascii=False),
                json.dumps({} if level == "A" else {"basis": "CBDB 记录缺生卒或细节，按同期样本待补", "confidence": conf}, ensure_ascii=False),
                conf, code, json.dumps([code]), 1,
                json.dumps([{"version": 1, "at": now, "note": "CBDB snapshot 20261024"}], ensure_ascii=False),
            ))
            index_rows.append((code, "P-CBDB-{}".format(pid), "primary", 0, 0, 0))
            seen += 1
            if args.limit and seen >= args.limit:
                break
            if len(rows) >= args.batch:
                cur.executemany(sql, rows)
                cur.executemany("INSERT IGNORE INTO stage_person_index (stage_code,person_id,relation_type,a_count,b_count,c_count) VALUES (%s,%s,%s,%s,%s,%s)", index_rows)
                conn.commit(); print("inserted", seen, flush=True); rows.clear(); index_rows.clear()
        if rows:
            cur.executemany(sql, rows)
            cur.executemany("INSERT IGNORE INTO stage_person_index (stage_code,person_id,relation_type,a_count,b_count,c_count) VALUES (%s,%s,%s,%s,%s,%s)", index_rows)
            conn.commit()
        conn.close()
    print("done", seen)


if __name__ == "__main__":
    main()
