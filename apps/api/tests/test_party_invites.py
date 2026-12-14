"""同行邀请：队长邀请同地真实玩家、应允入队、谢绝/重复。"""

from __future__ import annotations

from conftest import incarnate


async def test_party_invite_accept(client):
    a = await incarnate(client, "邀队甲", age=20.0)
    b = await incarnate(client, "受邀乙", age=20.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    made = await client.post("/v1/world/parties", json={"name": "邀请队"}, headers=ha)
    pid = made.json()["party"]["partyId"]
    inv = await client.post(f"/v1/world/parties/{pid}/invite", json={"targetCharacterId": b["character"]["characterId"]}, headers=ha)
    assert inv.status_code == 200, inv.text
    iid = inv.json()["inviteId"]
    inbox = (await client.get("/v1/world/parties/invites", headers=hb)).json()["invites"]
    assert any(x["inviteId"] == iid for x in inbox), inbox
    accepted = await client.post(f"/v1/world/parties/invites/{iid}/respond", json={"accept": True}, headers=hb)
    assert accepted.status_code == 200, accepted.text
    party = (await client.get("/v1/world/parties/mine", headers=hb)).json()["party"]
    assert party and any(m["characterId"] == b["character"]["characterId"] for m in party["members"])


async def test_party_invite_decline_and_duplicate(client):
    a = await incarnate(client, "邀队丙", age=20.0)
    b = await incarnate(client, "受邀丁", age=20.0)
    ha = {"Authorization": "Bearer " + a["token"]}
    hb = {"Authorization": "Bearer " + b["token"]}
    pid = (await client.post("/v1/world/parties", json={"name": "谢绝队"}, headers=ha)).json()["party"]["partyId"]
    iid = (await client.post(f"/v1/world/parties/{pid}/invite", json={"targetCharacterId": b["character"]["characterId"]}, headers=ha)).json()["inviteId"]
    dup = await client.post(f"/v1/world/parties/{pid}/invite", json={"targetCharacterId": b["character"]["characterId"]}, headers=ha)
    assert dup.status_code == 409, dup.text
    declined = await client.post(f"/v1/world/parties/invites/{iid}/respond", json={"accept": False}, headers=hb)
    assert declined.status_code == 200, declined.text
    assert (await client.get("/v1/world/parties/mine", headers=hb)).json()["party"] is None
