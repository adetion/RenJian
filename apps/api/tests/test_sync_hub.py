"""P2.3 WebSocket 房间（SyncHub）单元测试，不启动服务器。"""

from __future__ import annotations

import pytest

from jiazu_api.routes.sync import SyncHub


class FakeWS:
    def __init__(self, fail: bool = False) -> None:
        self.sent = []
        self.fail = fail

    async def send_json(self, payload):
        if self.fail:
            raise RuntimeError("closed")
        self.sent.append(payload)


async def test_hub_join_broadcast_leave():
    hub = SyncHub()
    a, b = FakeWS(), FakeWS()
    hub.join("F1", a)
    hub.join("F1", b)
    assert hub.count("F1") == 2
    await hub.broadcast("F1", {"type": "message", "text": "x"})
    assert len(a.sent) == 1 and len(b.sent) == 1
    hub.leave("F1", a)
    assert hub.count("F1") == 1
    hub.leave("F1", b)
    assert hub.count("F1") == 0
    assert "F1" not in hub.rooms


async def test_hub_drops_dead_connections():
    hub = SyncHub()
    good, dead = FakeWS(), FakeWS(fail=True)
    hub.join("F2", good)
    hub.join("F2", dead)
    await hub.broadcast("F2", {"type": "message"})
    assert hub.count("F2") == 1
    assert len(good.sent) == 1
