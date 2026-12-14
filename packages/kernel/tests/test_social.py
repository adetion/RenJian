"""陌生人社交：相遇 / 搭话 / 榜文 / 信匣 / 关系册（16 §3、07 章）单元测试。"""

from __future__ import annotations

import pytest

from jiazu_kernel import balance
from jiazu_kernel.contracts import RelationStage, StrangerKind
from jiazu_kernel.social import (
    Board,
    EncounterService,
    Letterbox,
    RelationBook,
    SocialError,
    Stranger,
    generate_strangers,
    stranger_to_card,
)

GAME_SECONDS_PER_DAY = 86_400.0


class FixedRng:
    """固定/序列随机源（实现 contracts.Rng 的可测子集）。"""

    def __init__(self, value=0.5, values=None):
        self.value = float(value)
        self.values = [float(v) for v in values] if values is not None else None
        self.index = 0

    def random(self):
        if self.values is None:
            return self.value
        result = self.values[self.index % len(self.values)]
        self.index += 1
        return result

    def randint(self, a, b):
        return a + int(self.random() * (b - a + 1))

    def choice(self, seq):
        return seq[self.randint(0, len(seq) - 1)]

    def fork(self, stream):
        return FixedRng(self.value, self.values)


def make_stranger(**overrides):
    data = {
        "id": "STG-1",
        "kind": StrangerKind.NPC,
        "display_name": None,
        "hint": "挑担的年轻人",
        "location_id": "R1-luoyi-shimen",
        "relation_stage": RelationStage.STRANGER,
        "knownness": 0.0,
        "private_name": "阿禾",
    }
    data.update(overrides)
    return Stranger(**data)


# ---------------------------------------------------------------------------
# 陌生人生成：未相识前不得暴露全名
# ---------------------------------------------------------------------------


def test_generated_strangers_never_expose_full_names():
    strangers = generate_strangers(FixedRng(0.37), "R1-luoyi-shimen", 40, n_player_candidates=5)
    assert len(strangers) == 40
    for stranger in strangers:
        assert stranger.display_name is None
        assert stranger.relation_stage is RelationStage.STRANGER
        assert stranger.to_card().display_name is None
        assert stranger.hint  # 半知占位必须有信息量
        assert stranger.private_name  # 隐藏名存在，但不在展示层
        assert stranger.private_name not in stranger.hint
        assert stranger.private_name not in repr(stranger)
        assert stranger.private_name not in stranger.to_card().hint


def test_generated_strangers_prioritise_player_candidates():
    strangers = generate_strangers(FixedRng(0.6), "市集", 6, n_player_candidates=2)
    assert [s.kind for s in strangers[:2]] == [StrangerKind.PLAYER, StrangerKind.PLAYER]
    assert all(s.kind in (StrangerKind.NPC, StrangerKind.MATERIALIZED) for s in strangers[2:])
    assert len({s.id for s in strangers}) == 6


def test_generate_strangers_clamps_and_handles_zero():
    assert generate_strangers(FixedRng(0.1), "里门", 0) == []
    squeezed = generate_strangers(FixedRng(0.1), "里门", 2, n_player_candidates=99)
    assert [s.kind for s in squeezed] == [StrangerKind.PLAYER, StrangerKind.PLAYER]


def test_stranger_constructor_forces_name_hidden_before_acquaintance():
    stranger = Stranger(
        "STG-2",
        StrangerKind.PLAYER,
        display_name="鲁季",
        hint="与你同路的行人",
        private_name="鲁季",
    )
    assert stranger.display_name is None
    assert stranger.private_name == "鲁季"


def test_become_acquainted_reveals_name():
    stranger = make_stranger()
    stranger.become_acquainted(game_seconds=100)
    assert stranger.relation_stage is RelationStage.ACQUAINTED
    assert stranger.display_name == "阿禾"
    assert stranger.knownness >= 0.5
    assert stranger.to_card().display_name == "阿禾"
    assert stranger.last_met_game_seconds == 100


def test_stranger_card_partial_info():
    card = stranger_to_card(make_stranger(is_minor=True))
    assert card.stranger_id == "STG-1"
    assert card.kind is StrangerKind.NPC
    assert card.display_name is None
    assert card.hint == "挑担的年轻人"
    assert card.relation_stage is RelationStage.STRANGER
    assert card.knownness == 0.0
    assert card.can_approach is True
    assert card.is_minor is True


# ---------------------------------------------------------------------------
# 搭话：允许 / 婉拒（无惩罚）/ 屏蔽
# ---------------------------------------------------------------------------


def test_approach_allowed_reveals_name():
    service = EncounterService(FixedRng(0.5))  # 0.5 > 0.15 → 不拒绝
    stranger = make_stranger()
    result = service.approach(stranger, caller_id="C-1", game_seconds=10)
    assert result.allowed is True
    assert result.refusal_reason is None
    assert result.stage is RelationStage.ACQUAINTED
    assert stranger.display_name == "阿禾"


def test_approach_declined_has_no_penalty_and_can_retry():
    service = EncounterService(FixedRng(0.0))  # < 0.15 → 婉拒
    stranger = make_stranger()
    first = service.approach(stranger, caller_id="C-1")
    second = service.approach(stranger, caller_id="C-1")
    assert first.allowed is False and first.refusal_reason == "declined"
    assert second.allowed is False and second.refusal_reason == "declined"
    assert stranger.relation_stage is RelationStage.STRANGER
    assert stranger.display_name is None
    assert len(service.approaches) == 2  # 无冷却、无信誉惩罚，仅记录


def test_approach_blocked_or_unavailable():
    service = EncounterService(FixedRng(0.5))
    blocked = make_stranger(blocked=True)
    assert service.approach(blocked).refusal_reason == "blocked"
    unavailable = make_stranger(can_approach=False)
    assert service.approach(unavailable).refusal_reason == "unavailable"


# ---------------------------------------------------------------------------
# 偶遇概率 / 每日上限
# ---------------------------------------------------------------------------


def test_encounter_probability_orders_spots_and_clamps():
    service = EncounterService(FixedRng(0.5), base_rate=0.05, max_probability=0.5)
    assert service.probability("市集") > service.probability("里门") > service.probability("私宅")
    assert service.probability("私宅", isolation_penalty=0.0) == 0.0
    assert service.probability("市集", anti_abuse_factor=0.0) == 0.0
    assert service.probability("战场", relation_bias=10.0) <= 0.5

    default_service = EncounterService(FixedRng(0.5))
    assert default_service.probability("战场") <= balance.ENCOUNTER_BASE_RATE


def test_can_meet_respects_daily_limit():
    service = EncounterService(FixedRng(0.0))
    results = [service.can_meet("里门", who="C-1", game_day=0) for _ in range(5)]
    assert results == [True, True, True, False, False]
    assert service.count_today("C-1", 0) == balance.ENCOUNTERS_PER_GAME_DAY_MAX
    assert len(service.encounters) == balance.ENCOUNTERS_PER_GAME_DAY_MAX
    # 下一天额度重置
    assert service.can_meet("里门", who="C-1", game_day=1) is True


def test_can_meet_returns_false_when_roll_misses():
    service = EncounterService(FixedRng(0.99))
    assert service.can_meet("私宅", who="C-1", game_day=0) is False
    assert service.count_today("C-1", 0) == 0


# ---------------------------------------------------------------------------
# 榜文
# ---------------------------------------------------------------------------


def test_board_post_read_expire():
    board = Board()
    first = board.post("里门", "里正", "募人修渠", 10)
    second = board.post("里门", "旅人", "寻失牛", 20, expires_game_seconds=100)
    board.post("市集", "商贾", "鬻布", 30)
    assert [post.post_id for post in board.read("里门", 50)] == ["BP-000001", "BP-000002"]
    assert [post.post_id for post in board.read("里门", 100)] == ["BP-000001"]
    assert first.text == "募人修渠" and second.expires_game_seconds == 100
    expired = board.expire(100)
    assert [post.post_id for post in expired] == ["BP-000002"]
    assert [post.post_id for post in board.posts] == ["BP-000001", "BP-000003"]


def test_board_validates_length_and_content():
    board = Board(max_hanzi=5)
    with pytest.raises(SocialError):
        board.post("里门", "里正", "   ", 0)
    with pytest.raises(SocialError):
        board.post("里门", "里正", "一" * 6, 0)
    assert board.post("里门", "里正", "一" * 5, 0).text == "一" * 5


# ---------------------------------------------------------------------------
# 信匣
# ---------------------------------------------------------------------------


def test_letterbox_send_inbox_read():
    box = Letterbox()
    letter = box.send("C-A", "C-B", "见字如面", 0, sender_label="鲁季")
    assert box.unread_count("C-B") == 1
    assert [item.letter_id for item in box.inbox("C-B")] == [letter.letter_id]
    assert [item.letter_id for item in box.inbox("C-B", unread_only=True)] == [letter.letter_id]
    read = box.read(letter.letter_id, character_id="C-B")
    assert read.read is True
    assert box.inbox("C-B", unread_only=True) == []
    assert box.read(letter.letter_id, character_id="C-B").read is True  # 幂等
    assert [item.letter_id for item in box.outbox("C-A")] == [letter.letter_id]
    assert box.unread_count("C-B") == 0


def test_letterbox_block_prevents_delivery_and_hides_inbox():
    box = Letterbox()
    box.send("C-A", "C-B", "初信", 0)
    box.block("C-B", "C-A")
    assert box.is_blocked("C-B", "C-A") is True
    with pytest.raises(SocialError) as excinfo:
        box.send("C-A", "C-B", "再启", 1)
    assert excinfo.value.code == "JZ-SOC-403"
    assert box.inbox("C-B") == []           # 屏蔽后旧信也不出现在收件匣
    box.unblock("C-B", "C-A")
    again = box.send("C-A", "C-B", "解禁后的信", 2)
    assert [item.letter_id for item in box.inbox("C-B")] == ["LTR-000001", again.letter_id]


def test_letterbox_validation():
    box = Letterbox(max_hanzi=5)
    with pytest.raises(SocialError):
        box.send("A", "B", "", 0)
    with pytest.raises(SocialError):
        box.send("A", "B", "一" * 6, 0)
    with pytest.raises(SocialError):
        box.send("A", "A", "自寄", 0)
    letter = box.send("A", "B", "短信", 0)
    with pytest.raises(SocialError):
        box.read(letter.letter_id, character_id="A")
    with pytest.raises(SocialError) as excinfo:
        box.read("LTR-不存在")
    assert excinfo.value.code == "JZ-SOC-404"


# ---------------------------------------------------------------------------
# 关系册：四级升级 / 衰减
# ---------------------------------------------------------------------------


def test_relation_book_requires_mutual_interaction_for_upgrade():
    book = RelationBook()
    for _ in range(3):
        book.record_contact("A", "B", game_seconds=0)
    assert book.stage_of("A", "B") is RelationStage.STRANGER  # 只有单向交互

    book.record_contact("B", "A", game_seconds=0)
    assert book.mutual_contacts("A", "B") == 1
    assert book.stage_of("A", "B") is RelationStage.ACQUAINTED
    assert book.stage_of("B", "A") is RelationStage.ACQUAINTED

    for _ in range(3):
        book.record_contact("A", "B", game_seconds=0)
    assert book.stage_of("A", "B") is RelationStage.ACQUAINTED  # 双向不足

    for _ in range(3):
        book.record_contact("B", "A", game_seconds=0)
    assert book.mutual_contacts("A", "B") == 4
    assert book.stage_of("A", "B") is RelationStage.BONDED
    assert book.edge("A", "B").strength >= 0.6


def test_relation_book_negative_contact_and_obligation():
    book = RelationBook()
    for _ in range(5):
        book.record_contact("A", "B", game_seconds=0)
    positive = book.edge("A", "B").strength
    updated = book.record_contact("A", "B", game_seconds=1, negative=True)
    assert updated.strength < positive
    assert updated.enmity > 0.0

    owing = book.add_obligation("A", "B", 0.4, game_seconds=2)
    assert owing.obligation == pytest.approx(0.4)
    assert book.neighbours("A") == ["B"]
    assert book.stage_of("A", "C") is RelationStage.STRANGER


def test_relation_book_decay_downgrades_and_is_idempotent():
    book = RelationBook()
    for _ in range(6):
        book.record_contact("A", "B", game_seconds=0)
    for _ in range(3):
        book.record_contact("B", "A", game_seconds=0)
    assert book.stage_of("A", "B") is RelationStage.BONDED
    before = book.edge("A", "B").strength

    now = int(10 * 365.2425 * GAME_SECONDS_PER_DAY)
    changed = book.decay(now)
    assert len(changed) == 2
    after = book.edge("A", "B")
    assert after.strength < before
    assert after.stage in (RelationStage.ACQUAINTED, RelationStage.FAMILIAR, RelationStage.STRANGER)
    assert book.decay(now) == []  # 同一时刻重复结算不重复衰减


def test_relation_book_rejects_self_edge():
    with pytest.raises(SocialError):
        RelationBook().record_contact("A", "A")
