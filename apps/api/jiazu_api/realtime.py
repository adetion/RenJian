"""实时广播总线（P2.8）：单进程用内存 SyncHub；多 worker 用 Redis pub/sub。

设计：
- ``publish_room(frame_id, payload)`` 是对外唯一入口；
- 配置了 Redis 时只 publish，各 worker 的订阅循环把消息再投递给本进程的 WebSocket 房间；
- 未配置 Redis（开发/测试）时直接走进程内 ``SyncHub``，行为与 P2.3 完全一致。

多 worker 部署：每个 uvicorn worker 都会启动一个订阅任务（``start`` 在 startup 调用）。
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Optional

logger = logging.getLogger("jiazu_api.realtime")

_redis: Optional[Any] = None
_listen_task: Optional[asyncio.Task] = None
_cache_stats: dict = {"hits": 0, "misses": 0, "errors": 0}
CHANNEL_PREFIX = "jiazu:sync:"


def configure_redis(client: Optional[Any]) -> None:
    """测试/运维注入 Redis 客户端；None 表示回退进程内。"""
    global _redis
    _redis = client


async def start(redis_url: str) -> None:
    """startup 调用：有 URL 时连接 Redis 并起订阅循环。"""
    global _redis, _listen_task
    if not redis_url:
        return
    try:
        import redis.asyncio as aioredis
    except ImportError:  # pragma: no cover - 缺依赖时退化为单进程
        logger.warning("REDIS_URL set but redis package missing; falling back to in-process rooms")
        return
    try:
        client = aioredis.from_url(redis_url, decode_responses=True)
        await client.ping()
    except Exception as exc:  # pragma: no cover - 连不上时不应阻塞启动
        logger.warning("Redis unavailable (%s); falling back to in-process rooms", exc)
        return
    _redis = client
    _listen_task = asyncio.create_task(_listen(), name="jiazu-realtime-subscriber")
    logger.info("realtime: Redis pub/sub enabled")


async def stop() -> None:
    global _redis, _listen_task
    if _listen_task is not None:
        _listen_task.cancel()
        try:
            await _listen_task
        except (asyncio.CancelledError, Exception):
            pass
        _listen_task = None
    if _redis is not None:
        try:
            await _redis.close()
        except Exception:
            pass
        _redis = None


def status() -> dict:
    """运维观测：不暴露 Redis URL，只报是否启用/订阅循环是否在跑。"""
    from .routes.sync import HUB
    return {
        "redis": _redis is not None,
        "subscriber": bool(_listen_task is not None and not _listen_task.done()),
        "rooms": len(getattr(HUB, "rooms", {}) or {}),
        "cache": dict(_cache_stats),
    }


async def dispatch(channel: str, data: str) -> None:
    """收到 pub/sub 消息 → 本进程房间广播。也供测试直接调用。"""
    from .routes.sync import HUB

    frame_id = channel[len(CHANNEL_PREFIX):] if channel.startswith(CHANNEL_PREFIX) else channel.rsplit(":", 1)[-1]
    try:
        payload = json.loads(data)
    except Exception:
        return
    await HUB.broadcast(frame_id, payload)


async def _listen() -> None:  # pragma: no cover - 需要真实 Redis
    """订阅循环：Redis 重启/抖动时自动重建 pubsub，而不是让 worker 永久失聪。"""
    assert _redis is not None
    backoff = 0.5
    while True:
        pubsub = None
        try:
            pubsub = _redis.pubsub()
            await pubsub.psubscribe(CHANNEL_PREFIX + "*")
            backoff = 0.5
            logger.info("realtime: Redis pub/sub subscriber ready")
            async for message in pubsub.listen():
                if message.get("type") != "pmessage":
                    continue
                await dispatch(str(message.get("channel", "")), str(message.get("data", "")))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("realtime subscriber interrupted (%s); reconnecting", exc)
            try:
                await asyncio.sleep(backoff)
            except asyncio.CancelledError:
                raise
            backoff = min(5.0, backoff * 2)
        finally:
            if pubsub is not None:
                try:
                    await pubsub.aclose()
                except Exception:
                    pass


async def publish_room(frame_id: str, payload: dict) -> None:
    """广播到某同席：配了 Redis 走 pub/sub，否则走进程内房间。"""
    if _redis is not None:
        try:
            await _redis.publish(CHANNEL_PREFIX + frame_id, json.dumps(payload, ensure_ascii=False))
            return
        except Exception as exc:  # Redis 抖动时退化为本地广播，不丢本进程用户
            logger.warning("realtime publish failed (%s); local fallback", exc)
    from .routes.sync import HUB

    await HUB.broadcast(frame_id, payload)


async def cache_get(key: str) -> Optional[str]:
    """只读短缓存；未配置 Redis 时返回 None，调用方自行回源。"""
    if _redis is None:
        return None
    try:
        value = await _redis.get("jiazu:cache:" + key)
        if isinstance(value, str):
            _cache_stats["hits"] += 1
            return value
        _cache_stats["misses"] += 1
        return None
    except Exception:
        _cache_stats["errors"] += 1
        return None


async def cache_set(key: str, value: str, ttl: int = 3) -> None:
    if _redis is None:
        return
    try:
        await _redis.set("jiazu:cache:" + key, value, ex=max(1, int(ttl)))
    except Exception:
        _cache_stats["errors"] += 1


async def cache_delete(key: str) -> None:
    if _redis is None:
        return
    try:
        await _redis.delete("jiazu:cache:" + key)
    except Exception:
        pass


async def live_status() -> dict:
    """运维观测：实际 ping Redis，区分“已配置”和“现在可用”。"""
    base = status()
    if _redis is None:
        return {**base, "reachable": False, "error": "not_configured"}
    try:
        pong = await _redis.ping()
        return {**base, "reachable": bool(pong)}
    except Exception as exc:
        return {**base, "reachable": False, "error": type(exc).__name__}
