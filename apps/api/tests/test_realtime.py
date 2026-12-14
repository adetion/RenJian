"""P2.8 实时总线：Redis 配置下 publish 到频道；订阅消息回投本进程房间。"""

from __future__ import annotations

import json

from jiazu_api import realtime


class FakeRedis:
    def __init__(self) -> None:
        self.published = []

    async def publish(self, channel, data):
        self.published.append((channel, data))


class FakeWS:
    def __init__(self) -> None:
        self.sent = []

    async def send_json(self, payload):
        self.sent.append(payload)


async def test_publish_uses_redis_when_configured():
    fake = FakeRedis()
    realtime.configure_redis(fake)
    try:
        await realtime.publish_room("F1", {"type": "message", "text": "hi"})
        assert len(fake.published) == 1
        channel, data = fake.published[0]
        assert channel == realtime.CHANNEL_PREFIX + "F1"
        assert json.loads(data)["text"] == "hi"
    finally:
        realtime.configure_redis(None)


async def test_dispatch_delivers_to_local_room():
    from jiazu_api.routes.sync import HUB

    ws = FakeWS()
    HUB.join("F2", ws)
    try:
        await realtime.dispatch(realtime.CHANNEL_PREFIX + "F2", json.dumps({"type": "message", "text": "x"}))
        assert ws.sent and ws.sent[0]["text"] == "x"
    finally:
        HUB.leave("F2", ws)


async def test_publish_falls_back_to_memory():
    from jiazu_api.routes.sync import HUB

    realtime.configure_redis(None)
    ws = FakeWS()
    HUB.join("F3", ws)
    try:
        await realtime.publish_room("F3", {"type": "message", "text": "mem"})
        assert ws.sent and ws.sent[0]["text"] == "mem"
    finally:
        HUB.leave("F3", ws)
