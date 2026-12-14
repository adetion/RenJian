"""SQLAlchemy 2.0 模型（MVP 精简版；完整字段见 docs/08 §8.8）。

约定：
- 主键一律字符串（``p_`` / ``id_`` / ``ch_`` / ``sc_`` 前缀），便于跨端与日志追踪。
- 时间列存 UTC；游戏时间列一律存**世界历游戏秒** ``game_seconds``（int）。
- 唯一性靠 DB 约束兜底（identities.quad_hash、claims 部分唯一索引、characters.identity_id）。
- 与 ``migrations/001_init.sql`` 必须保持对齐；改这里必须同步改 SQL。
"""

from __future__ import annotations

import datetime as _dt
from sqlalchemy import (
    BigInteger,
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase


def utcnow() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


# 世界末日（含端点）：民国止于 gy 2995，之后无剧本年。
WORLD_END_GY = 2995


class Base(DeclarativeBase):
    """声明式基类（SQLAlchemy 2.0 风格）。"""


# ---------------------------------------------------------------------------
# 账号 / 魂 / 身份登记册
# ---------------------------------------------------------------------------


class Player(Base):
    __tablename__ = "players"

    id = Column(String(32), primary_key=True)
    name = Column(String(64), nullable=False)
    device = Column(String(16), nullable=False, default="web")
    locale = Column(String(8), nullable=False, default="zh")
    soul_id = Column(String(32), nullable=True)
    recovery_hash = Column(String(64), nullable=True, unique=True)
    recovery_created_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("name", name="uq_players_name"),
        Index("ix_players_soul", "soul_id"),
    )


class CharacterDNA(Base):
    __tablename__ = "character_dna"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, unique=True)
    origin = Column(String(120), nullable=False, default="")
    body = Column(JSON, nullable=False, default=dict)
    temperament = Column(JSON, nullable=False, default=dict)
    talents = Column(JSON, nullable=False, default=dict)
    secret = Column(JSON, nullable=False, default=dict)
    omen = Column(String(120), nullable=False, default="")
    first_impression = Column(String(160), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class DramaThread(Base):
    __tablename__ = "drama_threads"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    domain = Column(String(24), nullable=False, default="human_nature")
    title = Column(String(120), nullable=False, default="")
    stakes = Column(String(240), nullable=False, default="")
    actors = Column(JSON, nullable=False, default=list)
    clock = Column(String(80), nullable=False, default="")
    clues = Column(JSON, nullable=False, default=list)
    outcomes = Column(JSON, nullable=False, default=list)
    status = Column(String(16), nullable=False, default="active")
    step = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (Index("ix_threads_character_status", "character_id", "status"),)


class SceneContract(Base):
    __tablename__ = "scene_contracts"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    scene_id = Column(String(32), nullable=True)
    thread_id = Column(String(32), nullable=True)
    question = Column(String(240), nullable=False, default="")
    domain = Column(JSON, nullable=False, default=list)
    stakes = Column(String(240), nullable=False, default="")
    present = Column(JSON, nullable=False, default=list)
    forbidden = Column(JSON, nullable=False, default=list)
    choices = Column(JSON, nullable=False, default=list)
    hook = Column(String(240), nullable=False, default="")
    resolved = Column(Boolean, nullable=False, default=False)
    chosen = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_contracts_character_created", "character_id", "created_at"),)


class ChoiceRecord(Base):
    __tablename__ = "choice_records"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    contract_id = Column(String(32), nullable=True)
    choice_id = Column(String(32), nullable=False, default="")
    choice_label = Column(String(80), nullable=False, default="")
    domain = Column(String(24), nullable=False, default="")
    effects = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class RelationshipLedger(Base):
    __tablename__ = "relationship_ledger"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    counterparty_name = Column(String(80), nullable=False, default="")
    counterparty_character_id = Column(String(32), nullable=True)
    direction = Column(String(16), nullable=False, default="owed")  # owed=我欠人，owed_by=人欠我
    kind = Column(String(24), nullable=False, default="favor")
    amount = Column(Float, nullable=False, default=1.0)
    due_label = Column(String(80), nullable=False, default="")
    status = Column(String(16), nullable=False, default="open")
    note = Column(String(240), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Promise(Base):
    __tablename__ = "promises"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    text = Column(String(300), nullable=False)
    thread_id = Column(String(32), nullable=True)
    status = Column(String(16), nullable=False, default="open")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class WorldRipple(Base):
    __tablename__ = "world_ripples"

    id = Column(String(32), primary_key=True)
    actor_character_id = Column(String(32), nullable=True)
    place_id = Column(String(32), nullable=False, default="li_feng")
    action = Column(String(120), nullable=False, default="")
    visibility = Column(String(16), nullable=False, default="rumor")
    effects = Column(JSON, nullable=False, default=dict)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ChronicleEntry(Base):
    __tablename__ = "chronicle_entries"

    id = Column(String(32), primary_key=True)
    scope = Column(String(16), nullable=False, default="locality")
    place_id = Column(String(32), nullable=True)
    character_id = Column(String(32), nullable=True)
    title = Column(String(120), nullable=False, default="")
    body = Column(Text, nullable=False, default="")
    game_year = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class MotifFingerprint(Base):
    __tablename__ = "motif_fingerprints"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), nullable=False, unique=True)
    motifs = Column(JSON, nullable=False, default=list)
    recent_domains = Column(JSON, nullable=False, default=list)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class LifeVolume(Base):
    __tablename__ = "life_volumes"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)
    volume_index = Column(Integer, nullable=False, default=1)
    theme = Column(String(120), nullable=False, default="")
    status = Column(String(16), nullable=False, default="open")
    summary = Column(Text, nullable=False, default="")
    started_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    ended_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (UniqueConstraint("character_id", "volume_index", name="uq_life_volume"),)


class Heirloom(Base):
    """多世遗物：死亡时留下一件，下一世可领取。"""

    __tablename__ = "heirlooms"

    id = Column(String(32), primary_key=True)
    soul_id = Column(String(32), nullable=False)
    from_character_id = Column(String(32), nullable=True)
    from_name = Column(String(80), nullable=False, default="")
    item_name = Column(String(80), nullable=False, default="")
    kind = Column(String(16), nullable=False, default="keepsake")
    story = Column(Text, nullable=False, default="")
    status = Column(String(16), nullable=False, default="waiting")
    claimed_by_character_id = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class CommunityEvent(Base):
    """同地公共事件：旱、兵、疫、渠、盗。玩家各自出一份力，结果写进里志。"""

    __tablename__ = "community_events"

    id = Column(String(32), primary_key=True)
    place_id = Column(String(32), nullable=False, default="li_feng")
    kind = Column(String(24), nullable=False, default="crisis")
    title = Column(String(120), nullable=False, default="")
    body = Column(Text, nullable=False, default="")
    status = Column(String(16), nullable=False, default="open")
    contributions = Column(JSON, nullable=False, default=dict)
    result = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class CultMembership(Base):
    __tablename__ = "cult_memberships"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    cult_id = Column(String(32), nullable=False)
    rank = Column(String(16), nullable=False, default="lay")
    offer_count = Column(Integer, nullable=False, default=0)
    favor = Column(Integer, nullable=False, default=0)
    status = Column(String(16), nullable=False, default="member")
    joined_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (UniqueConstraint("character_id", "cult_id", name="uq_cult_member"),)


class Omen(Base):
    __tablename__ = "omens"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    text = Column(String(240), nullable=False)
    source = Column(String(80), nullable=False, default="祖灵")
    status = Column(String(16), nullable=False, default="unread")
    interpretation = Column(String(80), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class SocialContract(Base):
    """异步社交契约：借贷、代役、婚约、族议、交易。低 CCU 下也能互相留下承诺。"""

    __tablename__ = "social_contracts"

    id = Column(String(32), primary_key=True)
    proposer_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    counterparty_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    place_id = Column(String(32), nullable=False, default="li_feng")
    kind = Column(String(24), nullable=False, default="favor")
    terms = Column(String(300), nullable=False, default="")
    status = Column(String(16), nullable=False, default="pending")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (Index("ix_contracts_counterparty_status", "counterparty_character_id", "status"),)


class UserBlock(Base):
    """玩家屏蔽：低密度多人世界的安全底线。"""

    __tablename__ = "user_blocks"

    id = Column(String(32), primary_key=True)
    blocker_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    blocked_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (UniqueConstraint("blocker_character_id", "blocked_character_id", name="uq_block_pair"),)


class ModerationReport(Base):
    __tablename__ = "moderation_reports"

    id = Column(String(32), primary_key=True)
    reporter_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    target_character_id = Column(String(32), nullable=True)
    category = Column(String(24), nullable=False, default="other")
    text = Column(Text, nullable=False, default="")
    status = Column(String(16), nullable=False, default="open")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Session(Base):
    """服务端会话：前端只持有随机 token，不在 token 中暴露 player_id。"""

    __tablename__ = "sessions"

    id = Column(String(32), primary_key=True)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(String(64), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    revoked = Column(Boolean, nullable=False, default=False)
    user_agent = Column(String(160), nullable=False, default="")

    __table_args__ = (Index("ix_sessions_player", "player_id", "revoked"),)


class ShopOrder(Base):
    """一次性商品/预售订单；支付确认后授予权益，不在代码里伪造“已支付”。"""

    __tablename__ = "shop_orders"

    id = Column(String(32), primary_key=True)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    sku = Column(String(32), nullable=False)
    amount_cents = Column(Integer, nullable=False, default=0)
    status = Column(String(16), nullable=False, default="pending")  # pending/paid/refunded/cancelled
    contact = Column(String(160), nullable=False, default="")
    provider = Column(String(24), nullable=False, default="manual")
    payment_ref = Column(String(128), nullable=False, default="")
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    paid_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (Index("ix_orders_player", "player_id", "created_at"),)


class Entitlement(Base):
    """已购买权益：founder/patron/subscription/tickets/archive。"""

    __tablename__ = "entitlements"

    id = Column(String(32), primary_key=True)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    kind = Column(String(24), nullable=False)
    value = Column(JSON, nullable=False, default=dict)
    active = Column(Boolean, nullable=False, default=True)
    starts_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    ends_at = Column(DateTime(timezone=True), nullable=True)
    source_order_id = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_entitlements_player", "player_id", "kind", "active"),)


class RedeemCode(Base):
    """运营发放的兑换码：开卷者/守卷人/补偿；服务端只存哈希。"""

    __tablename__ = "redeem_codes"

    id = Column(String(32), primary_key=True)
    code_hash = Column(String(64), nullable=False, unique=True)
    sku = Column(String(32), nullable=False)
    max_uses = Column(Integer, nullable=False, default=1)
    used_count = Column(Integer, nullable=False, default=0)
    active = Column(Boolean, nullable=False, default=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class AnalyticsEvent(Base):
    """最小埋点：付费漏斗与留存所需，不采集正文/敏感信息。"""

    __tablename__ = "analytics_events"

    id = Column(String(32), primary_key=True)
    player_id = Column(String(32), nullable=True)
    name = Column(String(64), nullable=False)
    props = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_analytics_name", "name", "created_at"),)


class Soul(Base):
    __tablename__ = "souls"

    id = Column(String(32), primary_key=True)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    incarnation_count = Column(Integer, nullable=False, default=0)
    innate_wisdom = Column(Boolean, nullable=False, default=False)
    memory_retention = Column(Float, nullable=False, default=0.70)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (UniqueConstraint("player_id", name="uq_souls_player"),)


class Identity(Base):
    """身份登记册（IDL）：四元组唯一 + 六态。"""

    __tablename__ = "identities"

    id = Column(String(32), primary_key=True)
    tier = Column(String(16), nullable=False, default="crowned")  # crowned/materialized/presumed/inferred/cohort
    surname = Column(String(32), nullable=False)          # 姓（别婚姻）
    clan_name = Column(String(32), nullable=False, default="")  # 氏（别贵贱）
    given_name = Column(String(32), nullable=False)
    full_name = Column(String(64), nullable=False)
    gender = Column(String(8), nullable=False, default="male")
    birth_gy = Column(Integer, nullable=False, default=0)  # 世界历游戏年（西周元年=0）
    home_town = Column(String(64), nullable=False)
    father_name = Column(String(64), nullable=False, default="")
    # 四元组哈希：name|home_town|birth_gy|father_name，UNIQUE 兜底防重
    quad_hash = Column(String(64), nullable=False)
    era_tag = Column(String(16), nullable=False, default="pre_qin")
    state = Column(String(16), nullable=False, default="available")  # 六态
    pending_birth = Column(Boolean, nullable=False, default=False)
    source_kind = Column(String(32), nullable=False, default="bronze_inscription")
    source_ref = Column(String(128), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("quad_hash", name="uq_identities_quad_hash"),
        Index("ix_identities_state", "state", "birth_gy"),
        Index("ix_identities_name", "full_name"),
        Index("ix_identities_claim", "state", "era_tag", "id"),
    )


class Claim(Base):
    """认领记录（三态；同身份至多一条活认领）。"""

    __tablename__ = "claims"

    id = Column(String(32), primary_key=True)
    identity_id = Column(String(32), ForeignKey("identities.id", ondelete="RESTRICT"), nullable=False)
    character_id = Column(String(32), nullable=True)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    claim_kind = Column(String(16), nullable=False, default="player")
    state = Column(String(16), nullable=False, default="reserved")  # reserved/active/sealed
    reserved_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    activated_at = Column(DateTime(timezone=True), nullable=True)
    sealed_at = Column(DateTime(timezone=True), nullable=True)
    fencing = Column(Integer, nullable=False, default=0)
    reason = Column(String(128), nullable=True)

    __table_args__ = (
        # 部分唯一索引：PG 与 SQLite 写法不同，用方言参数同时声明
        Index(
            "uq_claims_identity_live",
            "identity_id",
            unique=True,
            sqlite_where=text("state IN ('reserved','active')"),
            postgresql_where=text("state IN ('reserved','active')"),
        ),
        Index("ix_claims_player", "player_id", "state"),
    )


# ---------------------------------------------------------------------------
# 人物 / 记忆
# ---------------------------------------------------------------------------


class Character(Base):
    __tablename__ = "characters"

    id = Column(String(32), primary_key=True)
    identity_id = Column(
        String(32), ForeignKey("identities.id", ondelete="RESTRICT"), nullable=False
    )
    soul_id = Column(String(32), ForeignKey("souls.id", ondelete="CASCADE"), nullable=True)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=True)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)
    incarnation_index = Column(Integer, nullable=False, default=1)
    name = Column(String(64), nullable=False)
    gender = Column(String(8), nullable=False, default="male")
    birth_gy = Column(Integer, nullable=False, default=0)
    birth_game_seconds = Column(BigInteger, nullable=False, default=0)
    death_game_seconds = Column(BigInteger, nullable=True)
    life_state = Column(String(16), nullable=False, default="alive")  # unborn/alive/dying/dead/sealed
    age_gy = Column(Float, nullable=False, default=0.0)
    # 人生时钟（P1.35）：童年/少年加速；锚点为「真实时刻 + 当时年龄」
    life_anchor_real_ts = Column(DateTime(timezone=True), nullable=True)
    life_anchor_age_gy = Column(Float, nullable=True)
    location_id = Column(String(32), nullable=False, default="li_feng")
    household_id = Column(String(32), nullable=True)  # P1 接 households
    family_id = Column(String(32), nullable=True)     # P1 接 families(族)
    zong_id = Column(String(32), nullable=True)       # P1 接 zong(宗)
    attributes = Column(JSON, nullable=False, default=dict)
    status_flags = Column(JSON, nullable=False, default=list)
    is_first_life = Column(Boolean, nullable=False, default=True)
    is_npc = Column(Boolean, nullable=False, default=False)
    spouse_character_id = Column(String(32), nullable=True)
    biography = Column(Text, nullable=True)
    death_cause = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("identity_id", name="uq_characters_identity"),
        UniqueConstraint("name", name="uq_characters_name"),
        Index("ix_characters_player", "player_id", "life_state"),
        Index("ix_characters_soul", "soul_id", "incarnation_index"),
    )


class Persona(Base):
    """独立人格（P3.1）：每个角色 1:1 唯一人格档案。

    - ``character_id`` UNIQUE：一角色一人格；
    - ``fingerprint`` UNIQUE：全局不允许两个人格相同（30k 在线也成立）；
    - profile 存性情/说话方式/所重/习惯/所惧/所愿等，供叙事与互动使用。
    """

    __tablename__ = "personas"

    id = Column(String(32), primary_key=True)
    character_id = Column(
        String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False
    )
    fingerprint = Column(String(64), nullable=False)
    seed = Column(BigInteger, nullable=False, default=0)
    profile = Column(JSON, nullable=False, default=dict)
    era_tag = Column(String(16), nullable=False, default="pre_qin")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("character_id", name="uq_personas_character"),
        UniqueConstraint("fingerprint", name="uq_personas_fingerprint"),
    )


class Memory(Base):
    __tablename__ = "memories"

    id = Column(String(32), primary_key=True)
    character_id = Column(
        String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False
    )
    soul_id = Column(String(32), ForeignKey("souls.id", ondelete="CASCADE"), nullable=True)
    kind = Column(String(16), nullable=False, default="this_life")  # this_life/past_life/innate
    summary = Column(Text, nullable=False)
    clarity = Column(Float, nullable=False, default=1.0)
    seal_state = Column(String(16), nullable=False, default="fresh")  # fresh/faded/sealed
    game_seconds = Column(BigInteger, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_memories_character", "character_id", "kind"),)


# ---------------------------------------------------------------------------
# 场景 / 事件 / LLM 记账
# ---------------------------------------------------------------------------


class Scene(Base):
    __tablename__ = "scenes"

    id = Column(String(32), primary_key=True)
    character_id = Column(
        String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False
    )
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    kind = Column(String(24), nullable=False, default="daily")
    locale = Column(String(8), nullable=False, default="zh")
    game_seconds = Column(BigInteger, nullable=False, default=0)
    place_label = Column(String(96), nullable=False, default="")
    command_text = Column(Text, nullable=True)
    client_command_id = Column(String(64), nullable=True)
    blocks = Column(JSON, nullable=False, default=list)  # [SceneBlock...]
    fact_pack_hash = Column(String(64), nullable=True)
    viewport_width = Column(Integer, nullable=False, default=390)
    degraded = Column(String(8), nullable=True)  # D0..D5
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_scenes_character", "character_id", "game_seconds"),)


class Event(Base):
    __tablename__ = "events"

    id = Column(String(32), primary_key=True)
    scene_id = Column(String(32), ForeignKey("scenes.id", ondelete="CASCADE"), nullable=True)
    character_id = Column(String(32), nullable=True)
    type = Column(String(48), nullable=False)
    payload = Column(JSON, nullable=False, default=dict)
    game_seconds = Column(BigInteger, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_events_type", "type", "game_seconds"),)


class LlmCall(Base):
    __tablename__ = "llm_calls"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scene_id = Column(String(32), nullable=True)
    player_id = Column(String(32), nullable=True)
    character_id = Column(String(32), nullable=True)
    tier = Column(String(4), nullable=False, default="B")
    model = Column(String(64), nullable=False, default="")
    locale = Column(String(8), nullable=False, default="zh")
    purpose = Column(String(32), nullable=False, default="scene_generate")
    prompt_tokens = Column(Integer, nullable=False, default=0)
    completion_tokens = Column(Integer, nullable=False, default=0)
    cost_cny = Column(Float, nullable=False, default=0.0)
    latency_ms = Column(Integer, nullable=False, default=0)
    mock = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_llm_calls_player", "player_id", "created_at"),)


# ---------------------------------------------------------------------------
# 社交：榜文 / 信匣 / 关系
# ---------------------------------------------------------------------------


class BoardPost(Base):
    __tablename__ = "board_posts"

    id = Column(String(32), primary_key=True)
    board_id = Column(String(32), nullable=False, default="li_feng")   # 里门/市/驿/县衙
    location_id = Column(String(32), nullable=False, default="li_feng")
    author_character_id = Column(String(32), nullable=True)
    author_label = Column(String(64), nullable=False, default="无名氏")
    text = Column(Text, nullable=False)
    game_seconds = Column(BigInteger, nullable=False, default=0)
    expires_game_seconds = Column(BigInteger, nullable=True)
    tags = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_board_location", "location_id", "game_seconds"),)


class Letter(Base):
    __tablename__ = "letters"

    id = Column(String(32), primary_key=True)
    from_character_id = Column(String(32), nullable=True)
    to_character_id = Column(String(32), nullable=True)  # NULL = 公开张贴
    sender_label = Column(String(64), nullable=False, default="")
    from_location_id = Column(String(32), nullable=True)
    from_transit = Column(Boolean, nullable=False, default=False)
    replied_to = Column(String(32), nullable=True)
    body = Column(Text, nullable=False)
    locale = Column(String(8), nullable=False, default="zh")
    game_seconds = Column(BigInteger, nullable=False, default=0)
    read = Column(Boolean, nullable=False, default=False)
    read_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        Index("ix_letters_to", "to_character_id", "created_at"),
        Index("ix_letters_from_to", "from_character_id", "to_character_id", "game_seconds"),
    )


class Relation(Base):
    __tablename__ = "relations"

    id = Column(String(32), primary_key=True)
    from_character_id = Column(String(32), nullable=False)
    to_character_id = Column(String(32), nullable=False)
    stage = Column(String(16), nullable=False, default="stranger")  # 16.3.3 四级
    strength = Column(Float, nullable=False, default=0.0)
    trust = Column(Float, nullable=False, default=0.0)
    enmity = Column(Float, nullable=False, default=0.0)
    obligation = Column(Float, nullable=False, default=0.0)
    last_contact_gs = Column(BigInteger, nullable=True)
    history = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("from_character_id", "to_character_id", name="uq_relations_pair"),
        Index("ix_relations_to", "to_character_id"),
    )


# ---------------------------------------------------------------------------
# 世界：卷
# ---------------------------------------------------------------------------


class Volume(Base):
    __tablename__ = "volumes"

    id = Column(String(32), primary_key=True)
    seq = Column(Integer, nullable=False)
    title_zh = Column(String(64), nullable=False)
    title_en = Column(String(96), nullable=False)
    start_game_year = Column(Integer, nullable=False)
    end_game_year = Column(Integer, nullable=False)
    state = Column(String(24), nullable=False, default="live")
    era_label = Column(String(32), nullable=False, default="成康之治")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (UniqueConstraint("seq", name="uq_volumes_seq"),)


class BubbleSession(Base):
    """时泡：入戏时的局部定帧；结束结算时间债（09/16 章）。"""

    __tablename__ = "bubble_sessions"

    id = Column(String(32), primary_key=True)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    kind = Column(String(24), nullable=False, default="scene")
    started_real_ts = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    ended_real_ts = Column(DateTime(timezone=True), nullable=True)
    world_game_seconds_at_start = Column(BigInteger, nullable=False, default=0)
    world_game_seconds_at_end = Column(BigInteger, nullable=True)
    debt_game_seconds = Column(BigInteger, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_bubble_session_player", "player_id", "ended_real_ts"),)


class BirthOffer(Base):
    """待产空位：新玩家或续世玩家可认领，成为该户的孩子。"""

    __tablename__ = "birth_offers"

    id = Column(String(32), primary_key=True)
    invite_code = Column(String(32), nullable=True, unique=True)
    visibility = Column(String(12), nullable=False, default="open")  # directed/open
    status = Column(String(12), nullable=False, default="open")  # open/born/cancelled/expired
    father_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    mother_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    household_id = Column(String(32), ForeignKey("households.id", ondelete="CASCADE"), nullable=False)
    family_id = Column(String(32), ForeignKey("families.id", ondelete="CASCADE"), nullable=False)
    zong_id = Column(String(32), ForeignKey("zong.id", ondelete="CASCADE"), nullable=False)
    location_id = Column(String(32), nullable=False, default="li_feng")
    home_town = Column(String(64), nullable=False, default="")
    surname = Column(String(32), nullable=False, default="")
    clan_name = Column(String(64), nullable=False, default="")
    expires_at = Column(DateTime(timezone=True), nullable=True)
    claimed_player_id = Column(String(32), ForeignKey("players.id", ondelete="SET NULL"), nullable=True)
    claimed_character_id = Column(String(32), nullable=True, unique=True)
    gender = Column(String(8), nullable=True)
    given_name = Column(String(32), nullable=True)
    full_name = Column(String(64), nullable=True)
    birth_gy = Column(Integer, nullable=True)
    birth_game_seconds = Column(BigInteger, nullable=True)
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        Index("ix_birth_offers_pool", "visibility", "status", "expires_at"),
        Index("ix_birth_offers_household", "household_id", "status"),
        Index("ix_birth_offers_player", "claimed_player_id"),
    )


class HonorRecord(Base):
    """功业刻辞 / 乡贤记述：只增不改、定性、无排名、无分数。"""

    __tablename__ = "honor_records"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    identity_id = Column(String(32), nullable=True)
    scope = Column(String(16), nullable=False, default="personal")  # personal/locality/lineage
    code = Column(String(48), nullable=False, default="")
    title = Column(String(48), nullable=False, default="")
    text = Column(Text, nullable=False, default="")
    place_id = Column(String(32), nullable=True)
    source_kind = Column(String(24), nullable=False, default="")
    source_id = Column(String(64), nullable=False, default="")
    cost = Column(Text, nullable=False, default="")
    witness = Column(String(80), nullable=False, default="")
    consequence_ref = Column(String(64), nullable=True)
    game_seconds = Column(BigInteger, nullable=False, default=0)
    era_tag = Column(String(16), nullable=False, default="pre_qin")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("character_id", "source_kind", "source_id", "code", name="uq_honor_source"),
        Index("ix_honor_char", "character_id", "game_seconds"),
        Index("ix_honor_place", "place_id", "scope"),
    )


class Zong(Base):
    """宗（四层第一层）：别子为祖，百世不迁。"""

    __tablename__ = "zong"

    id = Column(String(32), primary_key=True)
    code = Column(String(48), nullable=False, unique=True)
    surname = Column(String(32), nullable=False)
    clan_name = Column(String(32), nullable=False, default="")
    name_zh = Column(String(64), nullable=False)
    zong_rank = Column(String(16), nullable=False, default="shi")  # king/state/minister/daifu/shi
    ancestor_identity_id = Column(String(32), nullable=True)
    home_town = Column(String(64), nullable=False, default="")
    status = Column(String(16), nullable=False, default="active")
    era_tag = Column(String(16), nullable=False, default="pre_qin")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ClanEstate(Base):
    """宗族义庄/族田：族内公产，用于赈济、助学、祭祀。"""

    __tablename__ = "clan_estates"

    id = Column(String(32), primary_key=True)
    zong_id = Column(String(32), ForeignKey("zong.id", ondelete="CASCADE"), nullable=False, unique=True)
    name_zh = Column(String(64), nullable=False, default="义庄")
    land_mu = Column(Float, nullable=False, default=0.0)
    fund_bei = Column(Float, nullable=False, default=0.0)
    rules = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Family(Base):
    """族/房支（四层第二层）。"""

    __tablename__ = "families"

    id = Column(String(32), primary_key=True)
    zong_id = Column(String(32), ForeignKey("zong.id", ondelete="CASCADE"), nullable=False)
    name_zh = Column(String(64), nullable=False)
    branch_rank = Column(String(16), nullable=False, default="xiaozong")  # dazong/xiaozong
    ancestor_identity_id = Column(String(32), nullable=True)
    status = Column(String(16), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (UniqueConstraint("zong_id", "name_zh", name="uq_families_name"),)


class Household(Base):
    """家（四层第三层）：共炊共财单位。"""

    __tablename__ = "households"

    id = Column(String(32), primary_key=True)
    family_id = Column(String(32), ForeignKey("families.id", ondelete="CASCADE"), nullable=False)
    zong_id = Column(String(32), ForeignKey("zong.id", ondelete="CASCADE"), nullable=False)
    head_character_id = Column(String(32), nullable=True)
    location_id = Column(String(32), nullable=False, default="li_feng")
    register_kind = Column(String(16), nullable=False, default="civil")
    wealth_bei = Column(Float, nullable=False, default=0.0)
    # 家族接力托管：户主死亡/长期离线时，由托管人按遗嘱与家规继续维持门户。
    steward_character_id = Column(String(32), nullable=True)
    trust_policy = Column(JSON, nullable=False, default=dict)
    steward_last_gs = Column(BigInteger, nullable=False, default=0)
    # 农桑、商业与金融
    land_mu = Column(Float, nullable=False, default=5.0)
    grain_dou = Column(Float, nullable=False, default=10.0)
    debt_bei = Column(Float, nullable=False, default=0.0)
    credit_score = Column(Float, nullable=False, default=0.5)
    finance = Column(JSON, nullable=False, default=dict)
    status = Column(String(16), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class LineageEdge(Base):
    """谱系边：父/母/过继/收养 → 子（节点用 identity，与 08.8.5 一致）。"""

    __tablename__ = "lineage_edges"

    id = Column(String(32), primary_key=True)
    parent_identity_id = Column(String(32), ForeignKey("identities.id", ondelete="CASCADE"), nullable=False)
    child_identity_id = Column(String(32), ForeignKey("identities.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(16), nullable=False, default="father")  # father/mother/adopt/...
    certainty = Column(String(16), nullable=False, default="certain")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_lineage_child", "child_identity_id", "role"),)


class Item(Base):
    """随身物品（P2.18）：行囊与赠物。

    数量用 qty；同角色不合并同类（P1 简化），一件一行便于赠予。
    """

    __tablename__ = "items"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    name_zh = Column(String(64), nullable=False)
    name_en = Column(String(64), nullable=False, default="")
    kind = Column(String(16), nullable=False, default="misc")  # tool/cloth/money/food/keepsake
    qty = Column(Integer, nullable=False, default=1)
    era_tag = Column(String(16), nullable=False, default="pre_qin")
    source = Column(String(32), nullable=False, default="starter")
    # 行囊深度：品相、来历、随身故事
    condition = Column(Float, nullable=False, default=1.0)
    provenance = Column(String(128), nullable=False, default="starter")
    story = Column(Text, nullable=False, default="")
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_items_character", "character_id"),)


class KarmaThread(Base):
    """宿忆因果谱：一世结束时留下的未了之缘，跨世可查。"""

    __tablename__ = "karma_threads"

    id = Column(String(32), primary_key=True)
    soul_id = Column(String(32), ForeignKey("souls.id", ondelete="CASCADE"), nullable=False)
    from_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    to_character_id = Column(String(32), nullable=True)
    to_identity_id = Column(String(32), nullable=True)
    kind = Column(String(16), nullable=False, default="tie")  # enmity/debt/grace/tie/wish
    summary = Column(Text, nullable=False, default="")
    state = Column(String(16), nullable=False, default="open")  # open/settled/missed
    weight = Column(Float, nullable=False, default=0.5)
    created_game_seconds = Column(BigInteger, nullable=False, default=0)
    settled_game_seconds = Column(BigInteger, nullable=True)
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_karma_soul", "soul_id", "state"),)


class WorldEvent(Base):
    """刚性/半刚性天下大事：按世界年发生，对全服或地域内的角色产生不同影响。"""

    __tablename__ = "world_events"

    id = Column(String(32), primary_key=True)
    game_year = Column(Integer, nullable=False)
    end_game_year = Column(Integer, nullable=False, default=0)
    kind = Column(String(24), nullable=False, default="event")  # drought/war/tax/plague/omen/festival
    scope = Column(String(24), nullable=False, default="all")  # all / zhouyuan
    title_zh = Column(String(96), nullable=False, default="")
    title_en = Column(String(96), nullable=False, default="")
    summary_zh = Column(Text, nullable=False, default="")
    summary_en = Column(Text, nullable=False, default="")
    severity = Column(Float, nullable=False, default=0.3)
    effects = Column(JSON, nullable=False, default=dict)
    source_ref = Column(String(160), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_world_events_year", "game_year"),)


class ScriptedEvent(Base):
    """刚性史实：绑定历史身份的必然事件（当前用于「史载卒年」，P1 扩即位/流放等）。"""

    __tablename__ = "scripted_events"

    id = Column(String(32), primary_key=True)
    identity_id = Column(String(32), ForeignKey("identities.id", ondelete="CASCADE"), nullable=True)
    era_tag = Column(String(16), nullable=False, default="pre_qin")
    game_year = Column(Integer, nullable=False)
    kind = Column(String(16), nullable=False, default="death")  # death/ascend/exile
    title_zh = Column(String(64), nullable=False, default="")
    title_en = Column(String(64), nullable=False, default="")
    source_ref = Column(String(128), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_scripted_events_identity", "identity_id", "kind"),)


class Alliance(Base):
    """P2.5 家族盟约：两个宗（zong）之间的结盟，由同席「结盟」动作形成。"""

    __tablename__ = "alliances"

    id = Column(String(32), primary_key=True)
    zong_id_a = Column(String(32), ForeignKey("zong.id", ondelete="CASCADE"), nullable=False)
    zong_id_b = Column(String(32), ForeignKey("zong.id", ondelete="CASCADE"), nullable=False)
    kind = Column(String(16), nullable=False, default="meng")  # meng/peace/marriage
    state = Column(String(16), nullable=False, default="active")  # active/broken
    terms = Column(JSON, nullable=False, default=dict)
    formed_game_seconds = Column(BigInteger, nullable=False, default=0)
    ended_game_seconds = Column(BigInteger, nullable=True)
    created_by_character_id = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (UniqueConstraint("zong_id_a", "zong_id_b", "kind", name="uq_alliances_pair"),)


class SyncFrame(Base):
    """世界同步帧：多人在同地同时进入同一场景（P2.1 最小）。"""

    __tablename__ = "sync_frames"

    id = Column(String(32), primary_key=True)
    location_id = Column(String(32), nullable=False)
    kind = Column(String(24), nullable=False, default="meet")
    state = Column(String(16), nullable=False, default="open")  # open/closed
    created_by_character_id = Column(String(32), nullable=False)
    created_game_seconds = Column(BigInteger, nullable=False, default=0)
    deadline_game_seconds = Column(BigInteger, nullable=False, default=0)
    max_participants = Column(Integer, nullable=False, default=6)
    title = Column(String(64), nullable=False, default="同席")
    scene_text = Column(Text, nullable=True)
    scene_fact_hash = Column(String(64), nullable=True)
    scene_version = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_sync_frames_place", "location_id", "state"),)


class SyncParticipant(Base):
    __tablename__ = "sync_participants"

    id = Column(String(32), primary_key=True)
    frame_id = Column(String(32), ForeignKey("sync_frames.id", ondelete="CASCADE"), nullable=False)
    character_id = Column(String(32), nullable=False)
    name = Column(String(64), nullable=False, default="")
    joined_game_seconds = Column(BigInteger, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (UniqueConstraint("frame_id", "character_id", name="uq_sync_participant"),)


class SyncMessage(Base):
    __tablename__ = "sync_messages"

    id = Column(String(32), primary_key=True)
    frame_id = Column(String(32), ForeignKey("sync_frames.id", ondelete="CASCADE"), nullable=False)
    character_id = Column(String(32), nullable=False)
    name = Column(String(64), nullable=False, default="")
    text = Column(Text, nullable=False)
    kind = Column(String(16), nullable=False, default="chat")  # chat/action/system
    action = Column(String(16), nullable=True)
    game_seconds = Column(BigInteger, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_sync_messages_frame", "frame_id", "game_seconds"),)


class WorldState(Base):
    """世界钟持久化（单行 id='world'）：base_game_seconds + base_real_ts。

    真实时间流逝 × 世界历速率 = 世界游戏秒；重启后从 base 继续，不归零。
    """

    __tablename__ = "world_state"

    id = Column(String(16), primary_key=True, default="world")
    base_game_seconds = Column(BigInteger, nullable=False, default=0)
    base_real_ts = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    clock_generation = Column(Integer, nullable=False, default=1)
    volume_id = Column(String(32), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


__all__ = [
    "Base",
    "BubbleSession",
    "BoardPost",
    "Character",
    "Claim",
    "Event",
    "Identity",
    "Letter",
    "LlmCall",
    "Memory",
    "Player",
    "Relation",
    "Scene",
    "Soul",
    "Volume",
    "utcnow",
]


class SourceCatalog(Base):
    """人物库史源条目：所有 A/B 级人物引用必须落在此表。"""
    __tablename__ = "source_catalog"

    source_id = Column(String(64), primary_key=True)
    source_type = Column(String(32), nullable=False, default="text")  # text/db/url/inscription/gazetteer
    title = Column(String(256), nullable=False)
    volume = Column(String(128), nullable=True)
    entry = Column(String(256), nullable=True)
    url = Column(String(512), nullable=True)
    database_id = Column(String(128), nullable=True)
    license_note = Column(String(256), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class PersonRecord(Base):
    """A/B 级真实人物记录；C 级不得写入本表。"""
    __tablename__ = "person_record"

    person_id = Column(String(64), primary_key=True)
    name = Column(String(96), nullable=False)
    alias = Column(JSON, nullable=False, default=list)
    gender = Column(String(16), nullable=False, default="unknown")
    birth_year = Column(Integer, nullable=True)
    death_year = Column(Integer, nullable=True)
    active_period = Column(String(128), nullable=False)
    native_place = Column(String(128), nullable=True)
    residence = Column(JSON, nullable=False, default=list)
    social_status = Column(String(64), nullable=False)
    occupation = Column(JSON, nullable=False, default=list)
    kinship = Column(JSON, nullable=False, default=dict)
    marriage = Column(JSON, nullable=False, default=list)
    career = Column(JSON, nullable=False, default=list)
    works = Column(JSON, nullable=False, default=list)
    social_network = Column(JSON, nullable=False, default=list)
    events = Column(JSON, nullable=False, default=list)
    biography_text = Column(Text, nullable=False)
    source_level = Column(String(2), nullable=False)
    source_refs = Column(JSON, nullable=False, default=list)
    reconstruction_basis = Column(JSON, nullable=False, default=dict)
    confidence_score = Column(Float, nullable=False, default=1.0)
    stage_primary = Column(String(32), nullable=False)
    stage_related = Column(JSON, nullable=False, default=list)
    version = Column(Integer, nullable=False, default=1)
    revision_history = Column(JSON, nullable=False, default=list)
    meta = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        Index("ix_person_stage_level", "stage_primary", "source_level"),
        Index("ix_person_name", "name"),
        Index("ix_person_place", "native_place"),
    )


class StagePersonIndex(Base):
    """阶段—人物索引；a_count/b_count/c_count 由统计任务刷新。"""
    __tablename__ = "stage_person_index"

    stage_code = Column(String(32), primary_key=True)
    person_id = Column(String(64), primary_key=True)
    relation_type = Column(String(16), nullable=False, default="primary")
    a_count = Column(Integer, nullable=False, default=0)
    b_count = Column(Integer, nullable=False, default=0)
    c_count = Column(Integer, nullable=False, default=0)

    __table_args__ = (Index("ix_stage_person_person", "person_id"),)


class BackgroundPerson(Base):
    """C 级背景角色：严格隔离，不进入真实人物索引、转世、跨世文本层。"""
    __tablename__ = "background_person"

    person_id = Column(String(64), primary_key=True)  # PC-...
    stage_code = Column(String(32), nullable=False)
    label = Column(String(96), nullable=False)  # 某里某姓
    gender = Column(String(16), nullable=False, default="unknown")
    social_status = Column(String(64), nullable=False)
    age_min = Column(Integer, nullable=True)
    age_max = Column(Integer, nullable=True)
    household_type = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Epoch(Base):
    """平台级纪元：当前只预置“上一纪元”，供首发倒计时与跨纪元残留使用。"""
    __tablename__ = "epoch"

    id = Column(String(32), primary_key=True)
    name = Column(String(96), nullable=False)
    kind = Column(String(16), nullable=False, default="previous")
    status = Column(String(16), nullable=False, default="ending")  # ending/ended/restarted
    countdown_ends_at = Column(DateTime(timezone=True), nullable=True)
    world_start_year = Column(Integer, nullable=False, default=0)
    world_end_year = Column(Integer, nullable=False, default=WORLD_END_GY)
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class EpochStage(Base):
    __tablename__ = "epoch_stage"

    id = Column(String(40), primary_key=True)
    epoch_id = Column(String(32), nullable=False)
    code = Column(String(24), nullable=False)
    dynasty = Column(String(32), nullable=False)
    stage = Column(String(64), nullable=False)
    start_year = Column(Integer, nullable=False)
    end_year = Column(Integer, nullable=False)
    pressure = Column(String(64), nullable=True)
    summary = Column(Text, nullable=True)
    deep = Column(Boolean, nullable=False, default=False)
    meta = Column(JSON, nullable=False, default=dict)

    __table_args__ = (Index("ix_epoch_stage_code", "epoch_id", "code"),)


class EpochFamily(Base):
    __tablename__ = "epoch_family"

    id = Column(String(40), primary_key=True)
    epoch_id = Column(String(32), nullable=False)
    line_name = Column(String(96), nullable=False)
    main_stage = Column(String(24), nullable=True)
    meta = Column(JSON, nullable=False, default=dict)


class EpochPerson(Base):
    __tablename__ = "epoch_person"

    id = Column(String(48), primary_key=True)
    epoch_id = Column(String(32), nullable=False)
    family_id = Column(String(40), nullable=True)
    name = Column(String(96), nullable=False)
    birth_year = Column(Integer, nullable=True)
    death_year = Column(Integer, nullable=True)
    stage_code = Column(String(24), nullable=True)
    role = Column(String(96), nullable=True)
    bio = Column(Text, nullable=True)
    meta = Column(JSON, nullable=False, default=dict)


class EpochArtifact(Base):
    __tablename__ = "epoch_artifact"

    id = Column(String(48), primary_key=True)
    epoch_id = Column(String(32), nullable=False)
    stage_code = Column(String(24), nullable=True)
    family_id = Column(String(40), nullable=True)
    carrier = Column(String(24), nullable=False, default="rubbing")  # inscription/rubbing/record/letter
    title = Column(String(128), nullable=False)
    body = Column(Text, nullable=False)
    visibility = Column(String(16), nullable=False, default="public")
    residue_candidate = Column(Boolean, nullable=False, default=False)
    source = Column(String(256), nullable=True)
    meta = Column(JSON, nullable=False, default=dict)


class EpochEvent(Base):
    __tablename__ = "epoch_event"

    id = Column(String(48), primary_key=True)
    epoch_id = Column(String(32), nullable=False)
    stage_code = Column(String(24), nullable=True)
    game_year = Column(Integer, nullable=True)
    season = Column(String(16), nullable=True)
    title = Column(String(128), nullable=False)
    body = Column(Text, nullable=True)
    kind = Column(String(32), nullable=False, default="ending")
    meta = Column(JSON, nullable=False, default=dict)


class PlayerAccount(Base):
    """可注册账号：登录凭据与找回提示；Player 仍承载游戏身份。"""
    __tablename__ = "player_account"

    player_id = Column(String(32), primary_key=True)
    username = Column(String(32), nullable=False, unique=True)
    password_hash = Column(String(256), nullable=False)
    email = Column(String(160), nullable=True, unique=True)
    phone = Column(String(32), nullable=True, unique=True)
    memory_code = Column(String(160), nullable=True)
    status = Column(String(16), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (Index("ix_player_account_email", "email"), Index("ix_player_account_phone", "phone"))


class TranslationCache(Base):
    """自动翻译缓存：同一目标语言 + 原文只调用一次 LLM。"""
    __tablename__ = "translation_cache"

    cache_key = Column(String(64), primary_key=True)
    target_lang = Column(String(8), nullable=False)
    source_text = Column(Text, nullable=False)
    translated_text = Column(Text, nullable=False)
    provider = Column(String(32), nullable=False, default="deepseek")
    hits = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class PrivateWorld(Base):
    """穿越时间线：从所选朝代起自动向后流转，止于民国末年。"""
    __tablename__ = "private_world"

    player_id = Column(String(32), primary_key=True)
    start_dynasty = Column(String(32), nullable=False)
    start_gy = Column(Integer, nullable=False)
    current_gy = Column(Integer, nullable=False)
    end_gy = Column(Integer, nullable=False, default=WORLD_END_GY)
    state = Column(String(16), nullable=False, default="active")  # active/ended
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


# ---------------------------------------------------------------------------
# 一命一史：纪元、因果账本、生命档案
# ---------------------------------------------------------------------------


class Season(Base):
    """一个纪元赛季：所有新角色在同一历史时空中出生，死亡后入史。"""

    __tablename__ = "seasons"

    id = Column(String(32), primary_key=True)
    index = Column(Integer, nullable=False, unique=True)
    code = Column(String(48), nullable=False, unique=True)
    title_zh = Column(String(96), nullable=False, default="")
    title_en = Column(String(128), nullable=False, default="")
    era_tag = Column(String(16), nullable=False, default="pre_qin")
    start_game_year = Column(Integer, nullable=False, default=0)
    end_game_year = Column(Integer, nullable=False, default=0)
    start_real_ts = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    end_real_ts = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    state = Column(String(16), nullable=False, default="active")  # active/ending/ended
    config = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_seasons_state", "state", "index"),)


class SeasonCharacter(Base):
    """角色与赛季的绑定；one_life=1 时此世死亡后不能同季重生。"""

    __tablename__ = "season_characters"

    id = Column(String(32), primary_key=True)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="CASCADE"), nullable=False)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    soul_id = Column(String(32), nullable=True)
    mode = Column(String(16), nullable=False, default="season")  # season/legacy/private
    one_life = Column(Boolean, nullable=False, default=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("character_id", name="uq_season_character"),
        Index("ix_season_player", "season_id", "player_id"),
    )


class WorldContact(Base):
    """故交簿：同地认识的真实玩家，可跨地写信；不是现代好友系统。"""

    __tablename__ = "world_contacts"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    target_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    note = Column(String(120), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("character_id", "target_character_id", name="uq_world_contact_pair"),
        Index("ix_world_contacts_owner", "character_id", "created_at"),
    )


class WorldPresence(Base):
    """开放世界在线存在感：同一角色一条；只表示在线/所在地，不替代 characters.location_id。"""

    __tablename__ = "world_presence"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    location_id = Column(String(32), nullable=False, default="li_feng")
    module_id = Column(String(32), nullable=False, default="western_zhou")
    activity = Column(String(32), nullable=False, default="行路")
    online = Column(Boolean, nullable=False, default=True)
    party_id = Column(String(32), ForeignKey("parties.id", ondelete="SET NULL"), nullable=True)
    last_seen_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    entered_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    meta = Column(JSON, nullable=False, default=dict)

    __table_args__ = (
        UniqueConstraint("character_id", name="uq_world_presence_character"),
        Index("ix_world_presence_region", "location_id", "online", "last_seen_at"),
    )


class WorldChatMessage(Base):
    """本地/区域/队伍频道；私聊仍走信件系统。"""

    __tablename__ = "world_chat_messages"

    id = Column(String(32), primary_key=True)
    channel = Column(String(16), nullable=False, default="local")  # local/region/party/system
    module_id = Column(String(32), nullable=False, default="western_zhou")
    location_id = Column(String(32), nullable=False, default="li_feng")
    party_id = Column(String(32), nullable=True)
    character_id = Column(String(32), nullable=True)
    speaker_name = Column(String(64), nullable=False, default="")
    text = Column(String(500), nullable=False, default="")
    game_seconds = Column(BigInteger, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    meta = Column(JSON, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_world_chat_room", "channel", "module_id", "location_id", "created_at"),
        Index("ix_world_chat_party", "party_id", "created_at"),
    )


class Party(Base):
    """同行/结伴：开放世界小队伍，历史语义不叫公会。"""

    __tablename__ = "parties"

    id = Column(String(32), primary_key=True)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)
    leader_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(64), nullable=False, default="同行")
    purpose = Column(String(160), nullable=False, default="结伴行路")
    location_id = Column(String(32), nullable=False, default="li_feng")
    module_id = Column(String(32), nullable=False, default="western_zhou")
    max_members = Column(Integer, nullable=False, default=8)
    state = Column(String(16), nullable=False, default="open")  # open/closed/disbanded
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    meta = Column(JSON, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_parties_location", "module_id", "location_id", "state"),
        Index("ix_parties_leader", "leader_character_id", "state"),
    )


class PartyMember(Base):
    __tablename__ = "party_members"

    id = Column(String(32), primary_key=True)
    party_id = Column(String(32), ForeignKey("parties.id", ondelete="CASCADE"), nullable=False)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(16), nullable=False, default="member")  # leader/member
    state = Column(String(16), nullable=False, default="active")
    joined_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("character_id", name="uq_party_member_character"),
        Index("ix_party_members_party", "party_id", "state"),
    )


class WorldAssociation(Base):
    """地方自愿结社：社/里社、邑社、乡约、行会、同乡会；不是现代公会。"""

    __tablename__ = "world_associations"

    id = Column(String(32), primary_key=True)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)
    module_id = Column(String(32), nullable=False, default="western_zhou")
    region_id = Column(String(32), nullable=False, default="li_feng")
    name = Column(String(64), nullable=False, default="里社")
    kind = Column(String(24), nullable=False, default="she")
    purpose = Column(String(160), nullable=False, default="互助与公事")
    leader_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    max_members = Column(Integer, nullable=False, default=30)
    treasury_bei = Column(Float, nullable=False, default=0.0)
    treasury_grain = Column(Float, nullable=False, default=0.0)
    state = Column(String(16), nullable=False, default="open")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    meta = Column(JSON, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_world_associations_place", "module_id", "region_id", "state"),
        Index("ix_world_associations_leader", "leader_character_id", "state"),
    )


class WorldAssociationMember(Base):
    __tablename__ = "world_association_members"

    id = Column(String(32), primary_key=True)
    association_id = Column(String(32), ForeignKey("world_associations.id", ondelete="CASCADE"), nullable=False)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(16), nullable=False, default="member")  # leader/elder/member
    contribution_bei = Column(Float, nullable=False, default=0.0)
    state = Column(String(16), nullable=False, default="active")
    joined_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("character_id", name="uq_world_assoc_member_character"),
        Index("ix_world_assoc_members_assoc", "association_id", "state"),
    )


class SeasonWorldEvent(Base):
    """赛季世界事件：每个 90 天赛季的 20 窗口各一件公共事件，所有玩家可参与。"""

    __tablename__ = "season_world_events"

    id = Column(String(32), primary_key=True)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="CASCADE"), nullable=False)
    window_index = Column(Integer, nullable=False, default=1)
    module_id = Column(String(32), nullable=False, default="western_zhou")
    region_id = Column(String(32), nullable=False, default="li_feng")
    kind = Column(String(24), nullable=False, default="spring_plough")
    title = Column(String(120), nullable=False, default="")
    body = Column(Text, nullable=False, default="")
    choices = Column(JSON, nullable=False, default=list)
    status = Column(String(16), nullable=False, default="open")  # open/resolved
    contributions = Column(JSON, nullable=False, default=dict)
    result = Column(Text, nullable=False, default="")
    starts_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    ends_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("season_id", "window_index", name="uq_season_world_event_window"),
        Index("ix_season_world_event_status", "season_id", "status", "ends_at"),
    )


class WorldTask(Base):
    """地方委托：力役、邮驿、义仓、商旅、水利、社祭；不是打怪任务。"""

    __tablename__ = "world_tasks"

    id = Column(String(32), primary_key=True)
    module_id = Column(String(32), nullable=False, default="western_zhou")
    region_id = Column(String(32), nullable=False, default="li_feng")
    kind = Column(String(24), nullable=False, default="corvee")
    title = Column(String(120), nullable=False, default="")
    body = Column(Text, nullable=False, default="")
    target_region_id = Column(String(32), nullable=True)
    objectives = Column(JSON, nullable=False, default=list)
    chain_key = Column(String(64), nullable=True)
    chain_step = Column(Integer, nullable=False, default=0)
    parent_task_id = Column(String(32), nullable=True)
    reward_bei = Column(Float, nullable=False, default=0.0)
    reward_grain = Column(Float, nullable=False, default=0.0)
    status = Column(String(16), nullable=False, default="open")  # open/claimed/completed/expired
    claimed_by_character_id = Column(String(32), ForeignKey("characters.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    meta = Column(JSON, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_world_tasks_place", "module_id", "region_id", "status", "created_at"),
        Index("ix_world_tasks_claimer", "claimed_by_character_id", "status"),
    )


class WorldTradeListing(Base):
    """玩家在市集挂出的随身物；成交后物品转移，贝入卖家户。"""

    __tablename__ = "world_trade_listings"

    id = Column(String(32), primary_key=True)
    module_id = Column(String(32), nullable=False, default="western_zhou")
    region_id = Column(String(32), nullable=False, default="li_feng")
    seller_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    buyer_character_id = Column(String(32), ForeignKey("characters.id", ondelete="SET NULL"), nullable=True)
    target_character_id = Column(String(32), ForeignKey("characters.id", ondelete="SET NULL"), nullable=True)
    item_id = Column(String(32), ForeignKey("items.id", ondelete="CASCADE"), nullable=False)
    item_name = Column(String(80), nullable=False, default="")
    price_bei = Column(Float, nullable=False, default=1.0)
    state = Column(String(16), nullable=False, default="open")  # open/sold/cancelled
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    sold_at = Column(DateTime(timezone=True), nullable=True)
    meta = Column(JSON, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_world_trade_place", "module_id", "region_id", "state", "created_at"),
        Index("ix_world_trade_seller", "seller_character_id", "state"),
        Index("ix_world_trade_item", "item_id", "state"),
    )


class WorldAssociationProject(Base):
    """社中公事：社员共同出资修桥、补路、社仓、义学、社祭等。"""

    __tablename__ = "world_association_projects"

    id = Column(String(32), primary_key=True)
    association_id = Column(String(32), ForeignKey("world_associations.id", ondelete="CASCADE"), nullable=False)
    module_id = Column(String(32), nullable=False, default="western_zhou")
    region_id = Column(String(32), nullable=False, default="li_feng")
    kind = Column(String(24), nullable=False, default="road")
    title = Column(String(120), nullable=False, default="")
    body = Column(Text, nullable=False, default="")
    target_bei = Column(Float, nullable=False, default=5.0)
    contributed_bei = Column(Float, nullable=False, default=0.0)
    status = Column(String(16), nullable=False, default="open")
    created_by_character_id = Column(String(32), ForeignKey("characters.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    meta = Column(JSON, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_world_assoc_projects_assoc", "association_id", "status", "created_at"),
        Index("ix_world_assoc_projects_place", "module_id", "region_id", "status"),
    )


class WorldAssociationPost(Base):
    __tablename__ = "world_association_posts"

    id = Column(String(32), primary_key=True)
    association_id = Column(String(32), ForeignKey("world_associations.id", ondelete="CASCADE"), nullable=False)
    character_id = Column(String(32), nullable=True)
    author_name = Column(String(64), nullable=False, default="")
    text = Column(String(500), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_world_assoc_posts_assoc", "association_id", "created_at"),)


class WorldDiscovery(Base):
    """角色到过的区域：开放世界探索，不删除、不重复。"""

    __tablename__ = "world_discoveries"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    module_id = Column(String(32), nullable=False, default="western_zhou")
    region_id = Column(String(32), nullable=False)
    discovered_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("character_id", "region_id", name="uq_world_discovery"),
        Index("ix_world_discoveries_character", "character_id", "module_id"),
    )


class PartyInvite(Base):
    """同行邀请：队长邀请同地真实玩家，被邀请者应允/谢绝。"""

    __tablename__ = "party_invites"

    id = Column(String(32), primary_key=True)
    party_id = Column(String(32), ForeignKey("parties.id", ondelete="CASCADE"), nullable=False)
    inviter_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    invitee_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(16), nullable=False, default="pending")  # pending/accepted/declined/cancelled
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    responded_at = Column(DateTime(timezone=True), nullable=True)
    meta = Column(JSON, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_party_invites_invitee", "invitee_character_id", "status", "created_at"),
        Index("ix_party_invites_party", "party_id", "status"),
    )


class WorldRegionState(Base):
    """区域动态状态：由世界时间/事件更新，供地图与地方叙事使用。"""

    __tablename__ = "world_region_states"

    id = Column(String(32), primary_key=True)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)
    module_id = Column(String(32), nullable=False, default="western_zhou")
    region_id = Column(String(32), nullable=False, default="li_feng")
    era_tag = Column(String(16), nullable=False, default="pre_qin")
    prosperity = Column(Float, nullable=False, default=0.5)
    security = Column(Float, nullable=False, default=0.5)
    mood = Column(Float, nullable=False, default=0.5)
    population = Column(Integer, nullable=False, default=0)
    resources = Column(JSON, nullable=False, default=dict)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("season_id", "region_id", name="uq_region_state_season"),
        Index("ix_region_states_module", "module_id", "region_id"),
    )


class SeasonResetLog(Base):
    """P0 赛季重置日志：保留重置前状态，支持审计与回滚。"""

    __tablename__ = "season_reset_logs"

    id = Column(String(32), primary_key=True)
    status = Column(String(16), nullable=False, default="applied")  # applied/rolled_back
    archive_season_id = Column(String(32), nullable=True)
    new_season_id = Column(String(32), nullable=True)
    previous = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    rolled_back_at = Column(DateTime(timezone=True), nullable=True)


class SeasonWindow(Base):
    """90 天赛季的 20 个可玩窗口；世界模块按窗口推进，不等玩家行为。"""

    __tablename__ = "season_windows"

    id = Column(String(32), primary_key=True)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="CASCADE"), nullable=False)
    window_index = Column(Integer, nullable=False)
    start_real_ts = Column(DateTime(timezone=True), nullable=False)
    end_real_ts = Column(DateTime(timezone=True), nullable=False)
    start_game_year = Column(Integer, nullable=False, default=0)
    end_game_year = Column(Integer, nullable=False, default=0)
    state = Column(String(16), nullable=False, default="pending")  # pending/active/ended
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("season_id", "window_index", name="uq_season_window"),
        Index("ix_season_windows_state", "season_id", "state"),
    )


class LifeConsequence(Base):
    """因果账本：一次动作/事件留下的、可延迟兑现的人生后果。"""

    __tablename__ = "life_consequences"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)
    source_kind = Column(String(32), nullable=False, default="action")
    source_id = Column(String(64), nullable=True)
    code = Column(String(48), nullable=False, default="life.mark")
    domain = Column(String(24), nullable=False, default="inner")
    summary_zh = Column(String(320), nullable=False, default="")
    summary_en = Column(String(360), nullable=False, default="")
    severity = Column(Float, nullable=False, default=0.1)
    status = Column(String(16), nullable=False, default="pending")  # pending/resolved/expired
    due_game_seconds = Column(BigInteger, nullable=True)
    resolved_game_seconds = Column(BigInteger, nullable=True)
    effects = Column(JSON, nullable=False, default=dict)
    parent_id = Column(String(32), nullable=True)
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        Index("ix_consequence_character_status", "character_id", "status", "due_game_seconds"),
        Index("ix_consequence_due", "status", "due_game_seconds"),
    )


class LifeArchive(Base):
    """死后入史：不可变的生命档案，供玩家/后人/公共史册读取。"""

    __tablename__ = "life_archives"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    player_id = Column(String(32), ForeignKey("players.id", ondelete="SET NULL"), nullable=True)
    season_id = Column(String(32), ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)
    soul_id = Column(String(32), nullable=True)
    name_zh = Column(String(64), nullable=False, default="")
    name_en = Column(String(64), nullable=False, default="")
    birth_gy = Column(Integer, nullable=False, default=0)
    death_gy = Column(Integer, nullable=False, default=0)
    death_cause = Column(String(32), nullable=False, default="")
    title_zh = Column(String(120), nullable=False, default="")
    title_en = Column(String(140), nullable=False, default="")
    epitaph_zh = Column(Text, nullable=False, default="")
    epitaph_en = Column(Text, nullable=False, default="")
    biography_zh = Column(Text, nullable=False, default="")
    biography_en = Column(Text, nullable=False, default="")
    key_events = Column(JSON, nullable=False, default=list)
    family = Column(JSON, nullable=False, default=dict)
    legacy = Column(JSON, nullable=False, default=dict)
    visibility = Column(String(16), nullable=False, default="public")  # public/private
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("character_id", name="uq_life_archive_character"),
        Index("ix_life_archive_season", "season_id", "created_at"),
        Index("ix_life_archive_name", "name_zh"),
    )


class LifeMark(Base):
    """人生的不可变痕迹：由因果账本触发后写入，供叙事与史册引用。"""

    __tablename__ = "life_marks"

    id = Column(String(32), primary_key=True)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    consequence_id = Column(String(32), nullable=True)
    kind = Column(String(32), nullable=False, default="mark")
    title = Column(String(120), nullable=False, default="")
    text = Column(Text, nullable=False, default="")
    game_seconds = Column(BigInteger, nullable=False, default=0)
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_life_marks_character", "character_id", "game_seconds"),)


class RitualInstance(Base):
    """礼制仪式实例：婚、育、成长节点，可准备/进行/完成/降级/错过。"""

    __tablename__ = "ritual_instances"

    id = Column(String(32), primary_key=True)
    host_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    subject_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    ritual_key = Column(String(48), nullable=False)
    kind = Column(String(16), nullable=False, default="growth")  # marriage/birth/growth
    title_zh = Column(String(96), nullable=False, default="")
    title_en = Column(String(120), nullable=False, default="")
    state = Column(String(16), nullable=False, default="in_progress")  # in_progress/completed/degraded/missed
    step_index = Column(Integer, nullable=False, default=0)
    steps_completed = Column(JSON, nullable=False, default=list)
    due_game_seconds = Column(BigInteger, nullable=True)
    started_game_seconds = Column(BigInteger, nullable=False, default=0)
    completed_game_seconds = Column(BigInteger, nullable=True)
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        Index("ix_rituals_subject", "subject_character_id", "ritual_key"),
        Index("ix_rituals_host", "host_character_id", "state"),
    )


class RitualParticipant(Base):
    """礼制仪式的各方：主持、配偶、父母、媒人、稳婆、塾师、宾客等。

    character_id 为空表示由系统代行的 NPC 角色（稳婆/塾师/已故长辈等）。
    """

    __tablename__ = "ritual_participants"

    id = Column(String(32), primary_key=True)
    ritual_id = Column(String(32), ForeignKey("ritual_instances.id", ondelete="CASCADE"), nullable=False)
    character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=True)
    role = Column(String(24), nullable=False)
    name = Column(String(64), nullable=False, default="")
    required = Column(Boolean, nullable=False, default=True)
    state = Column(String(16), nullable=False, default="auto")  # invited/accepted/declined/auto
    invited_game_seconds = Column(BigInteger, nullable=False, default=0)
    responded_game_seconds = Column(BigInteger, nullable=True)
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        Index("ix_ritual_participants_char", "character_id", "state"),
        Index("ix_ritual_participants_ritual", "ritual_id"),
    )


class Pregnancy(Base):
    """怀孕状态：夫妻双方可求子；怀孕后即可生产，生产后世界时间自动推进一段。"""

    __tablename__ = "pregnancies"

    id = Column(String(32), primary_key=True)
    household_id = Column(String(32), ForeignKey("households.id", ondelete="CASCADE"), nullable=False)
    mother_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    father_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    initiated_by_character_id = Column(String(32), ForeignKey("characters.id", ondelete="CASCADE"), nullable=False)
    state = Column(String(16), nullable=False, default="pregnant")  # pending/pregnant/born/lost
    conceived_game_seconds = Column(BigInteger, nullable=False, default=0)
    birth_game_seconds = Column(BigInteger, nullable=True)
    child_character_id = Column(String(32), nullable=True)
    meta = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        Index("ix_pregnancies_household", "household_id", "state"),
        Index("ix_pregnancies_mother", "mother_character_id", "state"),
    )


class HistoryReview(Base):
    """外部史学编辑签字记录；没有真实签字时查询为空。"""

    __tablename__ = "history_reviews"

    id = Column(String(32), primary_key=True)
    reviewer_name = Column(String(80), nullable=False, default="")
    reviewer_org = Column(String(120), nullable=False, default="")
    scope = Column(String(32), nullable=False, default="openworld_151")
    status = Column(String(16), nullable=False, default="signed")
    notes = Column(Text, nullable=False, default="")
    caveats_ack = Column(Boolean, nullable=False, default=False)
    signed_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_history_reviews_signed", "status", "signed_at"),)
