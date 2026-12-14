"""陌生人社交：萍水相逢 / 搭话 / 榜文 / 信匣 / 关系册（docs/16 §3、docs/07）。

三条硬规则：
1. **未相识前不暴露全名**：``Stranger.display_name`` 在 ``RelationStage.STRANGER``
   阶段恒为 ``None``，对外只给「挑担的年轻人」这类半知占位（``hint``）。
2. **拒绝无惩罚**：搭话被拒不改关系、不记冷却、不扣信誉；可再次尝试。
3. **屏蔽是双向的**：任一方拉黑后不得再互动、不再偶遇、信件不再送达。

本模块纯内存、无 I/O；随机一律通过注入的 ``contracts.Rng``。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from . import balance
from .contracts import (
    BoardPost,
    Letter,
    Locale,
    RelationEdge,
    RelationStage,
    Rng,
    StrangerCard,
    StrangerKind,
)

#: 关系阶段顺序（用于升/降级判定）。
STAGE_ORDER: Dict[str, int] = {
    RelationStage.STRANGER.value: 0,
    RelationStage.ACQUAINTED.value: 1,
    RelationStage.FAMILIAR.value: 2,
    RelationStage.BONDED.value: 3,
}

#: 升级所需「双向交互」次数（每级至少一次双向交互，16.3）。
STAGE_MIN_MUTUAL: Dict[str, int] = {
    RelationStage.ACQUAINTED.value: 1,
    RelationStage.FAMILIAR.value: 2,
    RelationStage.BONDED.value: 3,
}

#: 升级所需综合强度下限。
STAGE_MIN_STRENGTH: Dict[str, float] = {
    RelationStage.ACQUAINTED.value: 0.0,
    RelationStage.FAMILIAR.value: 0.35,
    RelationStage.BONDED.value: 0.60,
}

#: 衰减降级阈值：低于该强度则退回下一级（「淡忘」）。
STAGE_LOSS_STRENGTH: Dict[str, float] = {
    RelationStage.ACQUAINTED.value: 0.05,
    RelationStage.FAMILIAR.value: 0.35,
    RelationStage.BONDED.value: 0.60,
}

#: 每次搭话被婉拒的基础概率（拒绝无惩罚）。
STRANGER_REFUSAL_RATE = 0.15

#: 场所人流权重（07.3.2 base_place 的相对值；里门 = 1.0）。
SPOT_MULTIPLIERS: Dict[str, float] = {
    "里门": 1.0,
    "里": 1.0,
    "市集": 1.8,
    "市": 1.8,
    "社庙": 0.93,
    "宫门": 0.67,
    "驿道": 1.5,
    "驿亭": 1.4,
    "道路": 1.4,
    "战场": 2.5,
    "私宅": 0.13,
    "牢狱": 0.6,
}

GAME_SECONDS_PER_DAY = 86_400.0


# ---------------------------------------------------------------------------
# 错误 / 结果
# ---------------------------------------------------------------------------


class SocialError(Exception):
    """社交领域错误（错误码前缀 ``JZ-SOC-``）。"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__("[{}] {}".format(code, message))
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ApproachResult:
    """搭话结果（拒绝无惩罚，16.3.3）。"""

    allowed: bool
    refusal_reason: Optional[str] = None
    stranger_id: str = ""
    stage: RelationStage = RelationStage.STRANGER

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "refusal_reason": self.refusal_reason,
            "stranger_id": self.stranger_id,
            "stage": self.stage.value,
        }


# ---------------------------------------------------------------------------
# 确定性随机兜底（正式运行必须注入 contracts.Rng；此处只避免 None 崩溃）
# ---------------------------------------------------------------------------


class _FallbackRng:
    """splitmix64 兜底随机数：确定性、可复现；不用于生产种子体系。"""

    _MASK = (1 << 64) - 1
    _GOLDEN = 0x9E3779B97F4A7C15

    def __init__(self, seed: int = 0x5EED_1A2B) -> None:
        self._state = int(seed) & self._MASK

    def _next_u64(self) -> int:
        self._state = (self._state + self._GOLDEN) & self._MASK
        z = self._state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & self._MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & self._MASK
        return z ^ (z >> 31)

    def random(self) -> float:
        return (self._next_u64() >> 11) / float(1 << 53)

    def randint(self, a: int, b: int) -> int:
        if b < a:
            raise ValueError("randint 需要 a <= b")
        return a + int(self.random() * (b - a + 1))

    def choice(self, seq: Sequence[Any]) -> Any:
        if not seq:
            raise ValueError("choice 不接受空序列")
        return seq[self.randint(0, len(seq) - 1)]

    def fork(self, stream: str) -> "_FallbackRng":
        digest = hashlib.sha256(str(stream).encode("utf-8")).digest()
        return _FallbackRng(int.from_bytes(digest[:8], "big"))


# ---------------------------------------------------------------------------
# 陌生人
# ---------------------------------------------------------------------------

#: NPC 半知占位（15 个，够一个里门/市集轮换；绝不含全名）。
NPC_HINTS: Tuple[str, ...] = (
    "挑担的年轻人",
    "里门老卒",
    "挎竹篮的妇人",
    "牵牛的汉子",
    "佩玉的少年",
    "背弓的猎户",
    "抱瓮的童子",
    "赶路的行商",
    "拄杖的老妪",
    "执戈的戍卒",
    "蹲在墙根晒太阳的老汉",
    "抱布待售的女子",
    "背着竹简的史官从人",
    "赶车的御者",
    "在井边汲水的少年",
)

#: 显影池路人（史册小人物）的半知占位。
MATERIALIZED_HINTS: Tuple[str, ...] = (
    "衣上沾着铜绿的匠人",
    "从东方来的旅人",
    "口音不像本地人的士",
    "持着符节的使者随从",
    "在社庙前占卜的巫祝",
    "背着族谱箱的族人",
)

#: 玩家候选的半知占位（同地同时的另一个玩家角色；未相识不显示角色名）。
PLAYER_HINTS: Tuple[str, ...] = (
    "与你同路的行人",
    "在里门张望的陌生人",
    "驿亭里歇脚的人",
    "同在井边候水的人",
    "避雨时站在檐下的人",
)

#: 隐藏名池（仅在「相识」后才可显示；未相识前不得出现在任何卡片上）。
PLAYER_PRIVATE_NAMES: Tuple[str, ...] = (
    "鲁季",
    "姬禾",
    "姜午",
    "宋旦",
    "卫良",
    "晋仲",
    "陈叔",
    "蔡牙",
)
MATERIALIZED_PRIVATE_NAMES: Tuple[str, ...] = ("利", "何", "克", "夨", "墙", "卫")
NPC_PRIVATE_NAMES: Tuple[str, ...] = (
    "阿禾",
    "阿粟",
    "阿石",
    "阿土",
    "阿午",
    "阿良",
    "阿辛",
    "阿旦",
)


@dataclass
class Stranger:
    """一个可遇之人（NPC / 显影池 / 真实玩家统一抽象）。"""

    id: str
    kind: StrangerKind
    display_name: Optional[str] = None
    hint: str = ""
    location_id: Optional[str] = None
    relation_stage: RelationStage = RelationStage.STRANGER
    knownness: float = 0.0
    # 隐藏真实名：相识后才能出现在 display_name（防「未相识前暴露全名」）。
    private_name: Optional[str] = None
    gender: Optional[str] = None
    is_minor: bool = False
    can_approach: bool = True
    met_count: int = 0
    last_met_game_seconds: Optional[int] = None
    ref_id: Optional[str] = None
    blocked: bool = False

    def __post_init__(self) -> None:
        self.id = str(self.id or "").strip()
        if not self.id:
            raise SocialError("JZ-SOC-001", "Stranger.id 不能为空")
        if not isinstance(self.kind, StrangerKind):
            try:
                self.kind = StrangerKind(str(self.kind).strip().lower())
            except ValueError:
                raise SocialError("JZ-SOC-001", "非法陌生人类型：{!r}".format(self.kind)) from None
        if not isinstance(self.relation_stage, RelationStage):
            try:
                self.relation_stage = RelationStage(str(self.relation_stage).strip().lower())
            except ValueError:
                raise SocialError("JZ-SOC-001", "非法关系阶段：{!r}".format(self.relation_stage)) from None
        self.hint = str(self.hint or "")
        self.location_id = None if self.location_id is None else str(self.location_id)
        self.knownness = max(0.0, min(1.0, float(self.knownness)))
        if self.private_name is None and self.display_name:
            self.private_name = str(self.display_name)
        elif self.private_name is not None:
            self.private_name = str(self.private_name)
        # 铁律：未相识前 display_name 恒为 None（即使调用方误传）。
        if self.relation_stage is RelationStage.STRANGER:
            self.display_name = None
        elif self.display_name is None and self.private_name is not None:
            self.display_name = self.private_name
        self.gender = None if self.gender is None else str(self.gender).strip().lower()
        self.met_count = int(self.met_count)
        if self.last_met_game_seconds is not None:
            self.last_met_game_seconds = int(self.last_met_game_seconds)
        self.ref_id = None if self.ref_id is None else str(self.ref_id)

    # -- 阶段推进 ---------------------------------------------------------

    def bump_contact(self, game_seconds: Optional[int] = None, *, amount: float = 0.05) -> "Stranger":
        """记一次往来：已知度小幅提升（不改变阶段）。"""
        self.knownness = max(0.0, min(1.0, self.knownness + float(amount)))
        self.met_count += 1
        if game_seconds is not None:
            self.last_met_game_seconds = int(game_seconds)
        return self

    def become_acquainted(self, game_seconds: Optional[int] = None) -> "Stranger":
        """陌生 → 相识：**此刻才允许知道名字与身份**（16.3.3）。"""
        if self.relation_stage is RelationStage.STRANGER:
            self.relation_stage = RelationStage.ACQUAINTED
            self.knownness = max(self.knownness, 0.5)
            if self.private_name is not None:
                self.display_name = self.private_name
        self.bump_contact(game_seconds, amount=0.1)
        return self

    # -- 对外卡片 ---------------------------------------------------------

    def to_card(self) -> StrangerCard:
        """给客户端的卡片：未相识前 ``display_name`` 必为 None。"""
        visible_name = None if self.relation_stage is RelationStage.STRANGER else self.display_name
        return StrangerCard(
            stranger_id=self.id,
            kind=self.kind,
            display_name=visible_name,
            hint=self.hint,
            relation_stage=self.relation_stage,
            knownness=self.knownness,
            location_id=self.location_id,
            can_approach=self.can_approach and not self.blocked,
            is_minor=self.is_minor,
        )

    def __repr__(self) -> str:  # 防止日志/调试意外泄漏隐藏名。
        return "Stranger(id={!r}, kind={!r}, hint={!r}, stage={!r})".format(
            self.id, self.kind.value, self.hint, self.relation_stage.value
        )


def stranger_to_card(stranger: Stranger) -> StrangerCard:
    return stranger.to_card()


def _location_id(location: Any) -> Optional[str]:
    if location is None:
        return None
    location_id = getattr(location, "location_id", None)
    if location_id is not None:
        return str(location_id)
    return str(location)


def generate_strangers(
    rng: Rng,
    location: Any,
    count: int,
    n_player_candidates: int = 0,
) -> List[Stranger]:
    """生成当前可遇的陌生人列表：**玩家候选优先**，不足则 NPC/显影池补齐。

    - 未相识前一律 ``display_name=None``，只给 ``hint`` 半知占位。
    - 真实玩家候选的隐藏名只写入 ``private_name``，**不得**提前展示。
    """
    total = int(count)
    if total <= 0:
        return []
    player_count = max(0, min(int(n_player_candidates), total))
    location_id = _location_id(location)
    result: List[Stranger] = []
    for index in range(total):
        if index < player_count:
            kind = StrangerKind.PLAYER
            hint = PLAYER_HINTS[rng.randint(0, len(PLAYER_HINTS) - 1)]
            private_name = PLAYER_PRIVATE_NAMES[rng.randint(0, len(PLAYER_PRIVATE_NAMES) - 1)]
            is_minor = False
        else:
            roll = float(rng.random())
            if roll < 0.20:
                kind = StrangerKind.MATERIALIZED
                hint = MATERIALIZED_HINTS[rng.randint(0, len(MATERIALIZED_HINTS) - 1)]
                private_name = MATERIALIZED_PRIVATE_NAMES[
                    rng.randint(0, len(MATERIALIZED_PRIVATE_NAMES) - 1)
                ]
            else:
                kind = StrangerKind.NPC
                hint = NPC_HINTS[rng.randint(0, len(NPC_HINTS) - 1)]
                private_name = NPC_PRIVATE_NAMES[rng.randint(0, len(NPC_PRIVATE_NAMES) - 1)]
            is_minor = float(rng.random()) < 0.12
        stranger = Stranger(
            id="STG-{}-{:03d}-{:04d}".format(
                location_id or "spot", index + 1, rng.randint(1000, 9999)
            ),
            kind=kind,
            display_name=None,
            hint=hint,
            location_id=location_id,
            relation_stage=RelationStage.STRANGER,
            knownness=0.0,
            private_name=private_name,
            is_minor=is_minor,
            ref_id=None,
        )
        result.append(stranger)
    return result


# ---------------------------------------------------------------------------
# 偶遇
# ---------------------------------------------------------------------------


class EncounterService:
    """偶遇判定 + 搭话（07.3.2 / 16.3.3）。"""

    def __init__(
        self,
        rng: Optional[Rng] = None,
        *,
        base_rate: Optional[float] = None,
        daily_max: Optional[int] = None,
        max_probability: Optional[float] = None,
    ) -> None:
        self.rng = rng if rng is not None else _FallbackRng()
        self.base_rate = (
            float(balance.ENCOUNTER_BASE_RATE) if base_rate is None else float(base_rate)
        )
        self.daily_max = (
            int(balance.ENCOUNTERS_PER_GAME_DAY_MAX) if daily_max is None else int(daily_max)
        )
        self.max_probability = self.base_rate if max_probability is None else float(max_probability)
        self._daily_counts: Dict[Tuple[str, int], int] = {}
        self._encounters: List[Dict[str, Any]] = []
        self._approaches: List[Dict[str, Any]] = []

    # -- 概率与上限 -------------------------------------------------------

    def probability(
        self,
        spot: Any = "里门",
        *,
        activity_affinity: float = 1.0,
        relation_bias: float = 1.0,
        crowd: int = 0,
        isolation_penalty: float = 1.0,
        anti_abuse_factor: float = 1.0,
    ) -> float:
        """单次「在场」判定的偶遇概率（clamp 到 ``[0, max_probability]``）。"""
        spot_key = str(spot)
        spot_weight = SPOT_MULTIPLIERS.get(spot_key, 1.0)
        crowding_factor = 1.0 / (1.0 + 0.01 * max(0, int(crowd)))
        value = (
            self.base_rate
            * spot_weight
            * float(activity_affinity)
            * float(relation_bias)
            * crowding_factor
            * float(isolation_penalty)
            * float(anti_abuse_factor)
        )
        return max(0.0, min(self.max_probability, value))

    def count_today(self, who: Any = "self", game_day: int = 0) -> int:
        return int(self._daily_counts.get((str(who), int(game_day)), 0))

    def can_meet(
        self,
        spot: Any = "里门",
        *,
        who: Any = "self",
        game_day: int = 0,
        activity_affinity: float = 1.0,
        relation_bias: float = 1.0,
        crowd: int = 0,
        isolation_penalty: float = 1.0,
        anti_abuse_factor: float = 1.0,
    ) -> bool:
        """掷一次偶遇：命中且未超当日上限则 True（并计入上限）。"""
        key = (str(who), int(game_day))
        used = self._daily_counts.get(key, 0)
        if used >= self.daily_max:
            return False
        probability = self.probability(
            spot,
            activity_affinity=activity_affinity,
            relation_bias=relation_bias,
            crowd=crowd,
            isolation_penalty=isolation_penalty,
            anti_abuse_factor=anti_abuse_factor,
        )
        if probability <= 0.0:
            return False
        if float(self.rng.random()) >= probability:
            return False
        self._daily_counts[key] = used + 1
        self._encounters.append(
            {
                "who": str(who),
                "game_day": int(game_day),
                "spot": str(spot),
                "probability": probability,
            }
        )
        return True

    @property
    def encounters(self) -> Tuple[Dict[str, Any], ...]:
        return tuple(self._encounters)

    # -- 搭话 -------------------------------------------------------------

    def approach(
        self,
        stranger: Stranger,
        *,
        caller_id: Any = "self",
        game_seconds: Optional[int] = None,
    ) -> ApproachResult:
        """搭话：陌生 → 相识；对方可婉拒，**拒绝无惩罚**。"""
        caller = str(caller_id)
        if stranger.blocked:
            return ApproachResult(False, "blocked", stranger.id, stranger.relation_stage)
        if not stranger.can_approach:
            return ApproachResult(False, "unavailable", stranger.id, stranger.relation_stage)
        if stranger.relation_stage is RelationStage.STRANGER:
            if float(self.rng.random()) < STRANGER_REFUSAL_RATE:
                # 拒绝无惩罚：不改阶段、不记冷却、不扣信誉。
                self._approaches.append(
                    {"caller": caller, "stranger": stranger.id, "allowed": False, "reason": "declined"}
                )
                return ApproachResult(False, "declined", stranger.id, stranger.relation_stage)
            stranger.become_acquainted(game_seconds)
            self._approaches.append(
                {"caller": caller, "stranger": stranger.id, "allowed": True, "reason": None}
            )
            return ApproachResult(True, None, stranger.id, stranger.relation_stage)
        stranger.bump_contact(game_seconds, amount=0.03)
        self._approaches.append(
            {"caller": caller, "stranger": stranger.id, "allowed": True, "reason": None}
        )
        return ApproachResult(True, None, stranger.id, stranger.relation_stage)

    @property
    def approaches(self) -> Tuple[Dict[str, Any], ...]:
        return tuple(self._approaches)


# ---------------------------------------------------------------------------
# 榜文
# ---------------------------------------------------------------------------


class Board:
    """榜文 / 招贴（本地公共板，07.11）。"""

    def __init__(self, *, max_hanzi: Optional[int] = None) -> None:
        self.max_hanzi = (
            int(balance.BOARD_POST_MAX_HANZI) if max_hanzi is None else int(max_hanzi)
        )
        self._posts: List[BoardPost] = []
        self._seq = 0

    def post(
        self,
        board_id: str,
        author_label: str,
        text: str,
        game_seconds: int,
        *,
        expires_game_seconds: Optional[int] = None,
        tags: Sequence[str] = (),
        post_id: Optional[str] = None,
    ) -> BoardPost:
        body = str(text or "").strip()
        if not body:
            raise SocialError("JZ-SOC-001", "榜文内容不能为空")
        if len(body) > self.max_hanzi:
            raise SocialError(
                "JZ-SOC-001",
                "榜文超长：{} 字 > 上限 {} 字".format(len(body), self.max_hanzi),
            )
        self._seq += 1
        post = BoardPost(
            post_id=str(post_id) if post_id is not None else "BP-{:06d}".format(self._seq),
            board_id=str(board_id),
            author_label=str(author_label),
            text=body,
            game_seconds=int(game_seconds),
            expires_game_seconds=None
            if expires_game_seconds is None
            else int(expires_game_seconds),
            tags=tuple(str(tag) for tag in tags or ()),
        )
        self._posts.append(post)
        return post

    @staticmethod
    def _expired(post: BoardPost, now_seconds: int) -> bool:
        return (
            post.expires_game_seconds is not None
            and int(now_seconds) >= post.expires_game_seconds
        )

    def read(self, board_id: str, now_seconds: int) -> List[BoardPost]:
        """读取某板未过期榜文（按张贴时间/编号升序）。"""
        now = int(now_seconds)
        return [
            post
            for post in sorted(self._posts, key=lambda p: (p.game_seconds, p.post_id))
            if post.board_id == str(board_id) and not self._expired(post, now)
        ]

    def expire(self, now_seconds: int) -> List[BoardPost]:
        """清理过期榜文并返回被清理项。"""
        now = int(now_seconds)
        expired = [post for post in self._posts if self._expired(post, now)]
        if expired:
            expired_ids = {post.post_id for post in expired}
            self._posts = [post for post in self._posts if post.post_id not in expired_ids]
        return sorted(expired, key=lambda p: (p.game_seconds, p.post_id))

    @property
    def posts(self) -> Tuple[BoardPost, ...]:
        return tuple(self._posts)


# ---------------------------------------------------------------------------
# 信匣
# ---------------------------------------------------------------------------


class Letterbox:
    """信匣：异步私人信件 + 屏蔽（07.11）。"""

    def __init__(self, *, max_hanzi: Optional[int] = None) -> None:
        self.max_hanzi = (
            int(balance.LETTER_MAX_HANZI) if max_hanzi is None else int(max_hanzi)
        )
        self._letters: List[Letter] = []
        self._blocks: Dict[str, Set[str]] = {}
        self._seq = 0

    # -- 屏蔽 -------------------------------------------------------------

    def block(self, character_id: Any, blocked_character_id: Any) -> None:
        self._blocks.setdefault(str(character_id), set()).add(str(blocked_character_id))

    def unblock(self, character_id: Any, blocked_character_id: Any) -> None:
        self._blocks.get(str(character_id), set()).discard(str(blocked_character_id))

    def is_blocked(self, character_id: Any, other_character_id: Any) -> bool:
        return str(other_character_id) in self._blocks.get(str(character_id), set())

    def can_send(self, from_character_id: Any, to_character_id: Any) -> bool:
        sender, recipient = str(from_character_id), str(to_character_id)
        if sender == recipient:
            return False
        return not (self.is_blocked(sender, recipient) or self.is_blocked(recipient, sender))

    # -- 发信 / 收信 ------------------------------------------------------

    def send(
        self,
        from_character_id: Any,
        to_character_id: Any,
        body: str,
        game_seconds: int,
        *,
        sender_label: str = "",
        locale: Locale = Locale.ZH,
        letter_id: Optional[str] = None,
    ) -> Letter:
        sender, recipient = str(from_character_id), str(to_character_id)
        text = str(body or "").strip()
        if not text:
            raise SocialError("JZ-SOC-001", "信件内容不能为空")
        if len(text) > self.max_hanzi:
            raise SocialError(
                "JZ-SOC-001",
                "信件超长：{} 字 > 上限 {} 字".format(len(text), self.max_hanzi),
            )
        if not self.can_send(sender, recipient):
            raise SocialError("JZ-SOC-403", "信件被拒收：双方存在屏蔽关系或收信人不存在")
        self._seq += 1
        if not isinstance(locale, Locale):
            locale = Locale(str(locale).strip().lower())
        letter = Letter(
            letter_id=str(letter_id) if letter_id is not None else "LTR-{:06d}".format(self._seq),
            from_character_id=sender,
            to_character_id=recipient,
            sender_label=str(sender_label),
            body=text,
            game_seconds=int(game_seconds),
            read=False,
            locale=locale,
        )
        self._letters.append(letter)
        return letter

    def inbox(self, character_id: Any, *, unread_only: bool = False) -> List[Letter]:
        """收信（按到达顺序）；已被本方屏蔽者的来信不再出现。"""
        who = str(character_id)
        blocked = self._blocks.get(who, set())
        return [
            letter
            for letter in self._letters
            if letter.to_character_id == who
            and letter.from_character_id not in blocked
            and (letter.read is False if unread_only else True)
        ]

    def outbox(self, character_id: Any) -> List[Letter]:
        who = str(character_id)
        return [letter for letter in self._letters if letter.from_character_id == who]

    def read(self, letter_id: Any, *, character_id: Any = None) -> Letter:
        """读信并置 ``read=True``（幂等）。"""
        target_id = str(letter_id)
        for index, letter in enumerate(self._letters):
            if letter.letter_id != target_id:
                continue
            if character_id is not None and letter.to_character_id != str(character_id):
                raise SocialError("JZ-SOC-403", "只能阅读寄给自己的信件")
            if letter.read:
                return letter
            updated = replace(letter, read=True)
            self._letters[index] = updated
            return updated
        raise SocialError("JZ-SOC-404", "信件不存在：{}".format(target_id))

    def unread_count(self, character_id: Any) -> int:
        return len(self.inbox(character_id, unread_only=True))

    @property
    def letters(self) -> Tuple[Letter, ...]:
        return tuple(self._letters)


# ---------------------------------------------------------------------------
# 关系册
# ---------------------------------------------------------------------------


class RelationBook:
    """关系册：有向边 + 五轴 + 阶段升级 + 半衰期衰减（04.4.2 / 04.4.3）。"""

    def __init__(self) -> None:
        self._edges: Dict[Tuple[str, str], RelationEdge] = {}
        self._contacts: Dict[Tuple[str, str], int] = {}
        self._decayed_at: Dict[Tuple[str, str], int] = {}

    # -- 查询 -------------------------------------------------------------

    def edge(self, from_id: Any, to_id: Any) -> Optional[RelationEdge]:
        return self._edges.get((str(from_id), str(to_id)))

    def stage_of(self, from_id: Any, to_id: Any) -> RelationStage:
        edge = self.edge(from_id, to_id)
        return edge.stage if edge is not None else RelationStage.STRANGER

    def neighbours(self, character_id: Any) -> List[str]:
        who = str(character_id)
        return sorted(to_id for (from_id, to_id) in self._edges if from_id == who)

    def mutual_contacts(self, a: Any, b: Any) -> int:
        """双向交互次数（取两个方向中较少者）。"""
        return min(
            int(self._contacts.get((str(a), str(b)), 0)),
            int(self._contacts.get((str(b), str(a)), 0)),
        )

    @property
    def edges(self) -> Tuple[RelationEdge, ...]:
        return tuple(self._edges[key] for key in sorted(self._edges))

    # -- 升级 / 接触 ------------------------------------------------------

    @staticmethod
    def _upgraded_stage(
        current: RelationStage,
        strength: float,
        mutual: int,
    ) -> RelationStage:
        """按「双向交互次数 + 强度」给出可达到的最高阶段（不降级）。"""
        target = current
        for stage in (RelationStage.BONDED, RelationStage.FAMILIAR, RelationStage.ACQUAINTED):
            if mutual < STAGE_MIN_MUTUAL[stage.value]:
                continue
            if strength < STAGE_MIN_STRENGTH[stage.value]:
                continue
            if STAGE_ORDER[stage.value] > STAGE_ORDER[target.value]:
                target = stage
            break
        return target

    def record_contact(
        self,
        from_id: Any,
        to_id: Any,
        *,
        game_seconds: int = 0,
        contact_weight: float = 1.0,
        negative: bool = False,
    ) -> RelationEdge:
        """记一次往来：更新有向边强度/信任/敌意，并按双向交互升级阶段。"""
        a, b = str(from_id), str(to_id)
        if a == b:
            raise SocialError("JZ-SOC-001", "不能与自己建立关系边")
        weight = max(0.0, float(contact_weight))
        edge = self._edges.get((a, b))
        if edge is None:
            edge = RelationEdge(
                from_character_id=a, to_character_id=b, stage=RelationStage.STRANGER
            )
        strength = float(edge.strength)
        trust = float(edge.trust)
        enmity = float(edge.enmity)
        obligation = float(edge.obligation)
        if negative:
            strength = max(0.0, strength - 0.20 * weight)
            trust = max(-1.0, trust - 0.10 * weight)
            enmity = min(1.0, enmity + 0.15 * weight * (1.0 - enmity))
        else:
            strength = min(1.0, strength + 0.15 * weight * (1.0 - strength))
            trust = min(1.0, trust + 0.05 * weight * (1.0 - trust))
        self._contacts[(a, b)] = int(self._contacts.get((a, b), 0)) + 1
        mutual = self.mutual_contacts(a, b)
        stage = self._upgraded_stage(edge.stage, strength, mutual)
        history = edge.history + (
            "{}:{}:{}".format(int(game_seconds), "negative" if negative else "contact", round(strength, 3)),
        )
        updated = replace(
            edge,
            stage=stage,
            strength=round(strength, 6),
            trust=round(trust, 6),
            enmity=round(enmity, 6),
            obligation=round(obligation, 6),
            last_contact_game_seconds=int(game_seconds),
            history=history[-32:],
        )
        self._edges[(a, b)] = updated
        self._decayed_at.pop((a, b), None)
        # 反向边同样可能因「达成双向交互」而升级（强度不变）。
        reverse = self._edges.get((b, a))
        if reverse is not None:
            reverse_stage = self._upgraded_stage(reverse.stage, float(reverse.strength), mutual)
            if reverse_stage is not reverse.stage:
                self._edges[(b, a)] = replace(reverse, stage=reverse_stage)
        return updated

    # -- 衰减 -------------------------------------------------------------

    @staticmethod
    def _half_life_days(stage: RelationStage) -> float:
        return float(balance.RELATION_DECAY_HALF_LIFE_GAME_DAYS.get(stage.value, 180.0))

    def decay(self, now_game_seconds: int) -> List[RelationEdge]:
        """按半衰期衰减所有有向边（幂等：同一时刻重复调用不再变化）。"""
        now = int(now_game_seconds)
        changed: List[RelationEdge] = []
        for key in sorted(self._edges):
            edge = self._edges[key]
            base = self._decayed_at.get(key, edge.last_contact_game_seconds)
            if base is None:
                continue
            delta_days = (now - int(base)) / GAME_SECONDS_PER_DAY
            if delta_days <= 0.0:
                continue
            half_life = self._half_life_days(edge.stage)
            strength = float(edge.strength) * (0.5 ** (delta_days / half_life))
            obligation = float(edge.obligation) * (0.5 ** (delta_days / (half_life * 3.0)))
            enmity = float(edge.enmity) * (0.5 ** (delta_days / (half_life * 6.0)))
            stage = edge.stage
            while stage is not RelationStage.STRANGER:
                if strength >= STAGE_LOSS_STRENGTH[stage.value]:
                    break
                stage = RelationStage(next(
                    name
                    for name, order in STAGE_ORDER.items()
                    if order == STAGE_ORDER[stage.value] - 1
                ))
            updated = replace(
                edge,
                stage=stage,
                strength=round(strength, 6),
                obligation=round(obligation, 6),
                enmity=round(enmity, 6),
            )
            self._edges[key] = updated
            self._decayed_at[key] = now
            changed.append(updated)
        return changed

    # -- 恩怨 -------------------------------------------------------------

    def add_obligation(self, from_id: Any, to_id: Any, amount: float, *, game_seconds: int = 0) -> RelationEdge:
        """记一笔人情债（我欠他）；不改变阶段。"""
        a, b = str(from_id), str(to_id)
        edge = self._edges.get((a, b))
        if edge is None:
            edge = self.record_contact(a, b, game_seconds=game_seconds, contact_weight=0.0)
        obligation = min(1.0, float(edge.obligation) + max(0.0, float(amount)))
        updated = replace(edge, obligation=round(obligation, 6))
        self._edges[(a, b)] = updated
        return updated


__all__ = [
    "ApproachResult",
    "Board",
    "EncounterService",
    "GAME_SECONDS_PER_DAY",
    "Letterbox",
    "MATERIALIZED_HINTS",
    "NPC_HINTS",
    "PLAYER_HINTS",
    "RelationBook",
    "SPOT_MULTIPLIERS",
    "STAGE_MIN_MUTUAL",
    "STAGE_MIN_STRENGTH",
    "STAGE_ORDER",
    "STRANGER_REFUSAL_RATE",
    "SocialError",
    "Stranger",
    "generate_strangers",
    "stranger_to_card",
]
