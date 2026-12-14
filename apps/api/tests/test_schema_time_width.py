"""回归：游戏时间列必须是 BIGINT。

世界历 game_seconds 在 90 年目标下可达 ~2.9e9，超过 PostgreSQL INTEGER 上限
（2^31-1）；SQLite 不校验宽度，曾在真库暴露 NumericValueOutOfRange。
"""

from __future__ import annotations

import re
from pathlib import Path

from sqlalchemy import BigInteger

from jiazu_api import models

GAME_SECONDS_COLUMNS = {
    "characters": ["birth_game_seconds", "death_game_seconds"],
    "memories": ["game_seconds"],
    "scenes": ["game_seconds"],
    "events": ["game_seconds"],
    "board_posts": ["game_seconds", "expires_game_seconds"],
    "letters": ["game_seconds"],
    "relations": ["last_contact_gs"],
    "bubble_sessions": ["world_game_seconds_at_start", "world_game_seconds_at_end", "debt_game_seconds"],
    "alliances": ["formed_game_seconds", "ended_game_seconds"],
    "sync_frames": ["created_game_seconds", "deadline_game_seconds"],
    "sync_participants": ["joined_game_seconds"],
    "sync_messages": ["game_seconds"],
    "world_state": ["base_game_seconds"],
}


def test_game_second_columns_are_bigint_in_models():
    for table_name, columns in GAME_SECONDS_COLUMNS.items():
        table = models.Base.metadata.tables[table_name]
        for col in columns:
            assert isinstance(table.c[col].type, BigInteger), (table_name, col, table.c[col].type)


def test_game_second_columns_are_bigint_in_migration():
    sql = (Path(__file__).resolve().parents[1] / "migrations" / "001_init.sql").read_text(encoding="utf-8")
    for table_name, columns in GAME_SECONDS_COLUMNS.items():
        for col in columns:
            # 该列定义后必须跟 BIGINT，而不是 INTEGER
            pattern = re.compile(
                r"\b{}\s+(BIGINT|INTEGER)\b".format(re.escape(col)), re.IGNORECASE
            )
            found = pattern.findall(sql)
            assert found, (table_name, col)
            # 表内列名唯一，取最后一处（ALTER 也可能出现）
            assert found[-1].upper() == "BIGINT", (table_name, col, found)
