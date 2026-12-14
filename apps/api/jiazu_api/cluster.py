"""集群/合服就绪信息：当前是单大区 + 分线，跨服尚未启用。"""

from __future__ import annotations

from typing import Any, Dict

from .config import settings


def status() -> Dict[str, Any]:
    return {
        "shardId": int(settings.shard_id),
        "shardCount": 1,
        "lineMax": 3,
        "crossServer": False,
        "mergeEnabled": False,
        "protocol": "v1",
        "mergeDrill": "scripts/merge_shards_dryrun.py",
        "mergeSchemaDrill": "scripts/merge_schema_drill.py",
        "snapshotTool": "scripts/export_shard_snapshot.py",
        "notes": [
            "当前为单大区；同区内支持 1-3 条分线。",
            "跨服务器/合服尚未启用；ID 采用前缀随机 ID，设计上可合并。",
            "合服前需跑合并预检：玩家标识、角色名、宗族 code、赛季 index 冲突。",
            "两库只读比对工具：scripts/merge_shards_dryrun.py；详见 MERGE_DRILL.md。",
        ],
        "notesEn": [
            "Single realm; 1-3 lines within the realm.",
            "Cross-server and shard merge are not enabled yet.",
            "Pre-merge checks: player identifiers, character names, clan codes, season indexes.",
        ],
    }
