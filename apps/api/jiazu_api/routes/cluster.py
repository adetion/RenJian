"""集群/服务器状态 API。"""

from __future__ import annotations

from fastapi import APIRouter

from .. import cluster as cluster_mod

router = APIRouter(tags=["cluster"])


@router.get("/v1/world/cluster")
async def get_cluster() -> dict:
    return cluster_mod.status()
