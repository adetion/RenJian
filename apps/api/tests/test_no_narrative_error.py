"""叙事失败不得把 error 事件丢给玩家；必须重试并降级。"""

from __future__ import annotations

from conftest import adult_headers


class BoomNarrator:
    def __init__(self, exc=None):
        self.exc = exc or RuntimeError("boom")
        self.calls = 0

    async def generate(self, req):
        self.calls += 1
        raise self.exc

    async def generate_stream(self, req, on_delta):
        self.calls += 1
        raise self.exc


async def test_command_retries_and_falls_back_without_error_event(client, monkeypatch):
    from jiazu_api.routes import command as command_mod

    boom = BoomNarrator(RecursionError("maximum recursion depth exceeded"))
    monkeypatch.setattr(command_mod, "get_narrator", lambda: boom)
    headers = await adult_headers(client, "重试")
    r = await client.post(
        "/v1/command",
        headers={**headers, "Accept": "text/event-stream"},
        json={"text": "看", "actionId": "look", "locale": "zh", "viewport_width": 390, "clientCommandId": "retry-1"},
    )
    assert r.status_code == 200, r.text
    assert "event: error" not in r.text
    assert "event: done" in r.text
    assert "safe-fallback" in r.text or "mock" in r.text
    assert boom.calls >= 3
