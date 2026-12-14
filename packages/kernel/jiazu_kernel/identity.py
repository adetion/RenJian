"""身份登记册（IDL）：六态状态机 + 四元组全局唯一。

权威口径：``docs/07-多人共享世界与偶遇机制.md`` §07.1.4（实现以 08.7.2 为准）。

铁律（宪法 C3）：
- 同一历史身份全局只能被认领一次；``active`` / ``deceased`` / ``sealed`` **不可回池**，
  回池只能发生在 ``reserved`` 的 TTL 超时回收。
- ``sealed`` / ``vetoed`` 是**吸收态**，任何迁移都非法。
- 四元组 ``(name, birthplace, birth_game_year, father_name)`` 全库唯一，
  即使 ``identity_id`` 不同也不得重复（INV-2）。
- 同一认领者（魂）同时只占一个身份（``IDL_MAX_ACTIVE_CLAIMS``），
  死亡结算期间占用保留（防借死亡重抢），封存后才释放。

本模块是**纯内存实现**、无 I/O；生产落库时表结构与状态枚举必须与本状态机逐字对齐。
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from . import balance
from .contracts import ClaimState, Gender, IdlState

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

TIER_CROWNED = "crowned"
TIER_MATERIALIZED = "materialized"
TIER_PRESUMED = "presumed"
TIERS: Tuple[str, ...] = (TIER_CROWNED, TIER_MATERIALIZED, TIER_PRESUMED)

#: 身份来源（显影池 / 史册 / 推定）；见 01 章显影池与 10 章版权避风港。
SOURCE_KINDS: Tuple[str, ...] = (
    "inscription",       # 青铜器铭文（利簋、何尊、大盂鼎…）
    "bamboo_slip",       # 简牍（居延、里耶、走马楼…）
    "genealogy",         # 族谱
    "chronicle",         # 史册 / 方志
    "archaeology",       # 考古与墓志
    "presumed",          # 推定身份（显影池枯竭时的兜底）
    "seed",              # 内置种子表（开发期）
)

#: 版权状态（10.3 版权避风港）；``claimed_pending`` / ``removed`` 不得再被抽取。
RIGHTS_PUBLIC_DOMAIN = "public_domain"
RIGHTS_LICENSED = "licensed"
RIGHTS_CLAIMED_PENDING = "claimed_pending"
RIGHTS_REMOVED = "removed"
RIGHTS_STATUSES: Tuple[str, ...] = (
    RIGHTS_PUBLIC_DOMAIN,
    RIGHTS_LICENSED,
    RIGHTS_CLAIMED_PENDING,
    RIGHTS_REMOVED,
)
_BLOCKED_RIGHTS = (RIGHTS_CLAIMED_PENDING, RIGHTS_REMOVED)

#: 四元组哈希截断长度（sha256 hex 前缀）。
QUAD_HASH_LEN = 32

#: reserved 的 TTL 上限（现实秒）；INV-3 要求 ≤60。
IDL_RESERVE_TTL_MAX_SECONDS = 60.0


# ---------------------------------------------------------------------------
# 错误
# ---------------------------------------------------------------------------


class IdlError(Exception):
    """IDL 非法迁移 / 唯一性冲突 / 未找到。错误码前缀 ``JZ-IDL-``。"""

    def __init__(self, code: str, message: str, identity_id: Optional[str] = None) -> None:
        super().__init__("[{}] {}".format(code, message))
        self.code = code
        self.message = message
        self.identity_id = identity_id


# ---------------------------------------------------------------------------
# 四元组
# ---------------------------------------------------------------------------


def _norm_part(value: Any) -> str:
    """四元组分量归一化：去首尾空白、把连续空白折叠为单空格。"""
    if value is None:
        return ""
    return " ".join(str(value).strip().split())


def quad_key(
    name: str,
    birthplace: str,
    birth_game_year: int,
    father_name: str,
) -> Tuple[str, str, int, str]:
    """返回四元组的归一化元组（调试 / 对账用，不要落库）。"""
    try:
        year = int(birth_game_year)
    except (TypeError, ValueError):
        year = 0
    return (_norm_part(name), _norm_part(birthplace), year, _norm_part(father_name))


def quad_hash(
    name: str,
    birthplace: str,
    birth_game_year: int,
    father_name: str,
) -> str:
    """稳定四元组哈希：sha256 截断 32 hex（跨进程/跨分片一致）。"""
    name_s, place_s, year, father_s = quad_key(name, birthplace, birth_game_year, father_name)
    payload = "\x1f".join([name_s, place_s, str(year), father_s])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:QUAD_HASH_LEN]


# ---------------------------------------------------------------------------
# 归一化工具
# ---------------------------------------------------------------------------


def _as_idl_state(value: Any) -> IdlState:
    if isinstance(value, IdlState):
        return value
    try:
        return IdlState(str(value).strip().lower())
    except ValueError:
        raise IdlError("JZ-IDL-011", "非法 IDL 状态：{!r}".format(value)) from None


def _as_claim_state(value: Any) -> ClaimState:
    if isinstance(value, ClaimState):
        return value
    try:
        return ClaimState(str(value).strip().lower())
    except ValueError:
        raise IdlError("JZ-IDL-012", "非法 claim 状态：{!r}".format(value)) from None


def _as_gender(value: Any) -> str:
    if isinstance(value, Gender):
        return value.value
    raw = str(value).strip().lower()
    if raw in ("m", "male", "男", "boy", "1"):
        return Gender.MALE.value
    if raw in ("f", "female", "女", "girl", "0"):
        return Gender.FEMALE.value
    raise IdlError("JZ-IDL-013", "非法性别：{!r}".format(value))


# ---------------------------------------------------------------------------
# 身份 / 认领
# ---------------------------------------------------------------------------


@dataclass
class Identity:
    """IDL 一行（8 章 identity_ledger 的内存镜像）。"""

    identity_id: str
    tier: str
    name: str
    surname: str
    clan_name: str
    gender: str
    birthplace: str
    birth_game_year: int
    father_name: str = ""
    quad_hash: str = ""
    status: IdlState = IdlState.AVAILABLE
    claimer_id: Optional[str] = None
    pending_birth: bool = False
    source_kind: str = "presumed"
    rights_status: str = RIGHTS_PUBLIC_DOMAIN
    created_at: float = 0.0
    # v2.0 追加：身份所属卷（INV-4：active 后永远绑定该卷，不得跨卷重启）
    volume_id: Optional[str] = None
    veto_reason: Optional[str] = None

    def __post_init__(self) -> None:
        self.identity_id = str(self.identity_id or "").strip()
        if not self.identity_id:
            raise IdlError("JZ-IDL-010", "identity_id 不能为空")
        self.tier = str(self.tier or "").strip().lower()
        if self.tier not in TIERS:
            raise IdlError(
                "JZ-IDL-010",
                "非法身份层级 {!r}（应为 {}）".format(self.tier, "/".join(TIERS)),
                self.identity_id,
            )
        self.name = str(self.name or "").strip()
        self.surname = str(self.surname or "").strip()
        self.clan_name = str(self.clan_name or "").strip()
        self.birthplace = str(self.birthplace or "").strip()
        self.father_name = str(self.father_name or "").strip()
        self.gender = _as_gender(self.gender)
        self.status = _as_idl_state(self.status)
        self.birth_game_year = int(self.birth_game_year)
        self.source_kind = str(self.source_kind or "presumed")
        self.rights_status = str(self.rights_status or RIGHTS_PUBLIC_DOMAIN)
        self.created_at = float(self.created_at or 0.0)
        if self.claimer_id is not None:
            self.claimer_id = str(self.claimer_id)
        if self.pending_birth and self.status is not IdlState.ACTIVE:
            # 只有 active 才允许 pending_birth 子相位（07.1.4）。
            self.pending_birth = False
        if not self.quad_hash:
            self.quad_hash = quad_hash(
                self.name, self.birthplace, self.birth_game_year, self.father_name
            )
        self.quad_hash = str(self.quad_hash)

    # -- 便捷属性 ---------------------------------------------------------

    @property
    def state(self) -> IdlState:
        """``status`` 的别名（07 章 SQL 用 ``state`` 列名）。"""
        return self.status

    @property
    def is_absorbing(self) -> bool:
        return self.status in (IdlState.SEALED, IdlState.VETOED)

    @property
    def is_claimable(self) -> bool:
        return (
            self.status is IdlState.AVAILABLE
            and self.rights_status not in _BLOCKED_RIGHTS
        )

    @property
    def display_name(self) -> str:
        """展示名（西周称名：男子称氏+名，女子称姓；用于叙事层称谓）。"""
        if self.gender == Gender.FEMALE.value:
            head = self.surname or self.clan_name
            return "{}氏{}".format(head, self.name) if head else self.name
        head = self.clan_name or self.surname
        return "{}{}".format(head, self.name) if head else self.name

    def to_dict(self) -> Dict[str, Any]:
        return {
            "identity_id": self.identity_id,
            "tier": self.tier,
            "name": self.name,
            "surname": self.surname,
            "clan_name": self.clan_name,
            "gender": self.gender,
            "birthplace": self.birthplace,
            "birth_game_year": self.birth_game_year,
            "father_name": self.father_name,
            "quad_hash": self.quad_hash,
            "status": self.status.value,
            "claimer_id": self.claimer_id,
            "pending_birth": self.pending_birth,
            "source_kind": self.source_kind,
            "rights_status": self.rights_status,
            "created_at": self.created_at,
            "volume_id": self.volume_id,
            "veto_reason": self.veto_reason,
        }


@dataclass
class Claim:
    """认领记录（3 态：reserved / active / sealed，07.1.4 映射表）。"""

    claim_id: str
    identity_id: str
    claimer_id: str
    state: ClaimState = ClaimState.RESERVED
    reserved_until: Optional[float] = None
    token: str = ""
    character_id: Optional[str] = None
    created_at: float = 0.0

    def __post_init__(self) -> None:
        self.claim_id = str(self.claim_id or "").strip()
        self.identity_id = str(self.identity_id or "").strip()
        self.claimer_id = str(self.claimer_id or "").strip()
        if not self.claim_id or not self.identity_id or not self.claimer_id:
            raise IdlError("JZ-IDL-014", "claim 的 claim_id/identity_id/claimer_id 均不能为空")
        self.state = _as_claim_state(self.state)
        self.token = str(self.token or "")
        self.created_at = float(self.created_at or 0.0)
        if self.character_id is not None:
            self.character_id = str(self.character_id)
        if self.reserved_until is not None:
            self.reserved_until = float(self.reserved_until)

    @property
    def is_open(self) -> bool:
        return self.state in (ClaimState.RESERVED, ClaimState.ACTIVE)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "identity_id": self.identity_id,
            "claimer_id": self.claimer_id,
            "state": self.state.value,
            "reserved_until": self.reserved_until,
            "token": self.token,
            "character_id": self.character_id,
            "created_at": self.created_at,
        }


# ---------------------------------------------------------------------------
# 登记册
# ---------------------------------------------------------------------------


class IdentityLedger:
    """内存版 IDL：实现 07.1.4 的两阶段认领（RESERVE → ACTIVATE → BIRTH）。

    用法（与 07.1.4 认领流程一一对应）::

        ledger = IdentityLedger(seed_identities)
        claim = ledger.reserve("IDL_0001", "SOUL_42", now_epoch=1000.0)
        ledger.activate(claim.claim_id, character_id=None)   # pending_birth=True
        ledger.birth(claim.claim_id)                         # 角色卡落库
        ledger.die("IDL_0001")                               # 死亡结算中
        ledger.seal("IDL_0001")                              # 列传落库，吸收态
    """

    def __init__(
        self,
        identities: Optional[Iterable[Identity]] = None,
        *,
        reserve_ttl_seconds: Optional[float] = None,
    ) -> None:
        self._identities: Dict[str, Identity] = {}
        self._claims: Dict[str, Claim] = {}
        self._quad_index: Dict[str, str] = {}
        self._claimer_claim: Dict[str, str] = {}
        self._veto_reasons: Dict[str, str] = {}
        self._claim_seq = 0
        ttl = balance.IDL_RESERVE_TTL_SECONDS if reserve_ttl_seconds is None else reserve_ttl_seconds
        ttl = float(ttl)
        if ttl <= 0 or ttl > IDL_RESERVE_TTL_MAX_SECONDS:
            raise IdlError(
                "JZ-IDL-015",
                "reserve TTL 必须在 (0, {}] 现实秒内，收到 {}".format(IDL_RESERVE_TTL_MAX_SECONDS, ttl),
            )
        self._reserve_ttl_seconds = ttl
        for identity in identities or ():
            self.add(identity)

    # -- 基础读写 ---------------------------------------------------------

    def add(self, identity: Identity) -> Identity:
        """登记一条身份（种子/显影池入库）。四元组全库唯一（INV-2）。"""
        if not isinstance(identity, Identity):
            raise IdlError("JZ-IDL-016", "add() 只接受 Identity")
        if identity.identity_id in self._identities:
            raise IdlError("JZ-IDL-002", "identity_id 重复：{}".format(identity.identity_id), identity.identity_id)
        other = self._quad_index.get(identity.quad_hash)
        if other is not None and other != identity.identity_id:
            raise IdlError(
                "JZ-IDL-002",
                "四元组冲突：{} 与 {} 的 (name, birthplace, birth_game_year, father_name) 相同".format(
                    identity.identity_id, other
                ),
                identity.identity_id,
            )
        if identity.status is not IdlState.AVAILABLE:
            raise IdlError(
                "JZ-IDL-017",
                "登记册入库只接受 available 身份，收到 {}（活跃身份应由认领流程产生）".format(
                    identity.status.value
                ),
                identity.identity_id,
            )
        if identity.veto_reason:
            self._veto_reasons[identity.identity_id] = identity.veto_reason
        self._identities[identity.identity_id] = identity
        self._quad_index[identity.quad_hash] = identity.identity_id
        return identity

    # 兼容别名
    add_identity = add

    def get(self, identity_id: str) -> Identity:
        identity = self._identities.get(str(identity_id))
        if identity is None:
            raise IdlError("JZ-IDL-404", "身份不存在：{}".format(identity_id), str(identity_id))
        return identity

    def has(self, identity_id: str) -> bool:
        return str(identity_id) in self._identities

    def get_claim(self, claim_id: str) -> Claim:
        claim = self._claims.get(str(claim_id))
        if claim is None:
            raise IdlError("JZ-IDL-404", "认领记录不存在：{}".format(claim_id))
        return claim

    def claim_for(self, identity_id: str) -> Optional[Claim]:
        """返回该身份最近一条未封存的认领记录（没有则 None）。"""
        found: Optional[Claim] = None
        for claim in self._claims.values():
            if claim.identity_id == str(identity_id) and claim.state is not ClaimState.SEALED:
                found = claim
        return found

    def active_claim_of(self, claimer_id: str) -> Optional[Claim]:
        claim_id = self._claimer_claim.get(str(claimer_id))
        return self._claims.get(claim_id) if claim_id else None

    @property
    def identities(self) -> Tuple[Identity, ...]:
        return tuple(self._identities[key] for key in sorted(self._identities))

    @property
    def claims(self) -> Tuple[Claim, ...]:
        return tuple(self._claims[key] for key in sorted(self._claims))

    def state_counts(self) -> Dict[str, int]:
        counts = {state.value: 0 for state in IdlState}
        for identity in self._identities.values():
            counts[identity.status.value] += 1
        return counts

    def veto_reason_of(self, identity_id: str) -> Optional[str]:
        return self._veto_reasons.get(str(identity_id))

    # -- 可用池 -----------------------------------------------------------

    def available(
        self,
        *,
        volume_id: Optional[str] = None,
        tier: Optional[str] = None,
        gender: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Identity]:
        """可抽取身份列表（按 identity_id 排序，确定性）。

        过滤：``available`` + 版权状态可抽取（``claimed_pending``/``removed`` 暂停）。
        """
        tier_norm = str(tier).strip().lower() if tier is not None else None
        gender_norm = _as_gender(gender) if gender is not None else None
        result: List[Identity] = []
        for identity_id in sorted(self._identities):
            identity = self._identities[identity_id]
            if not identity.is_claimable:
                continue
            if volume_id is not None and identity.volume_id != str(volume_id):
                continue
            if tier_norm is not None and identity.tier != tier_norm:
                continue
            if gender_norm is not None and identity.gender != gender_norm:
                continue
            result.append(identity)
            if limit is not None and len(result) >= int(limit):
                break
        return result

    # -- 认领流程 ---------------------------------------------------------

    def _next_claim_id(self) -> str:
        self._claim_seq += 1
        return "CLM-{:06d}".format(self._claim_seq)

    def _make_token(self, claim_id: str, identity_id: str, claimer_id: str, now_epoch: float) -> str:
        raw = "{}|{}|{}|{:.6f}".format(claim_id, identity_id, claimer_id, float(now_epoch))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _check_claimer_free(self, claimer_id: str) -> None:
        existing = self.active_claim_of(claimer_id)
        if existing is not None:
            raise IdlError(
                "JZ-IDL-003",
                "认领者 {} 已占用身份 {}（claim {}），同一魂同时只能占一个身份".format(
                    claimer_id, existing.identity_id, existing.claim_id
                ),
                existing.identity_id,
            )

    def _release_claim(self, claim: Claim, *, seal: bool = True) -> None:
        identity = self._identities.get(claim.identity_id)
        if identity is not None and identity.status is IdlState.RESERVED:
            identity.status = IdlState.AVAILABLE
            identity.claimer_id = None
            identity.pending_birth = False
        if seal:
            claim.state = ClaimState.SEALED
        current = self._claimer_claim.get(claim.claimer_id)
        if current == claim.claim_id:
            self._claimer_claim.pop(claim.claimer_id, None)

    def reclaim_expired(self, now_epoch: float) -> List[Claim]:
        """回收所有 TTL 超时的 reserved（INV-1 唯一合法回池路径）。

        对应定时任务：身份回到 ``available``，claim 置 ``sealed``（审计保留，token 不复用）。
        """
        now = float(now_epoch)
        expired: List[Claim] = []
        for claim in sorted(self._claims.values(), key=lambda c: c.claim_id):
            if claim.state is not ClaimState.RESERVED:
                continue
            if claim.reserved_until is None or now < claim.reserved_until:
                continue
            self._release_claim(claim, seal=True)
            expired.append(claim)
        return expired

    # 兼容别名
    expire = reclaim_expired

    def reserve(self, identity_id: str, claimer_id: str, now_epoch: float) -> Claim:
        """阶段 1 RESERVE：available → reserved（TTL ≤60 现实秒）。"""
        now = float(now_epoch)
        claimer = str(claimer_id or "").strip()
        if not claimer:
            raise IdlError("JZ-IDL-018", "claimer_id 不能为空")
        self.reclaim_expired(now)
        identity = self.get(identity_id)
        if identity.rights_status in _BLOCKED_RIGHTS:
            raise IdlError(
                "JZ-IDL-019",
                "身份 {} 处于版权争议/下架状态（{}），暂停抽取".format(
                    identity.identity_id, identity.rights_status
                ),
                identity.identity_id,
            )
        if identity.status is not IdlState.AVAILABLE:
            raise IdlError(
                "JZ-IDL-001",
                "身份 {} 当前为 {}，不可认领".format(identity.identity_id, identity.status.value),
                identity.identity_id,
            )
        self._check_claimer_free(claimer)
        claim_id = self._next_claim_id()
        claim = Claim(
            claim_id=claim_id,
            identity_id=identity.identity_id,
            claimer_id=claimer,
            state=ClaimState.RESERVED,
            reserved_until=now + self._reserve_ttl_seconds,
            token=self._make_token(claim_id, identity.identity_id, claimer, now),
            created_at=now,
        )
        identity.status = IdlState.RESERVED
        identity.claimer_id = claimer
        identity.pending_birth = False
        self._claims[claim_id] = claim
        self._claimer_claim[claimer] = claim_id
        return claim

    def activate(self, claim_id: str, character_id: Optional[str] = None) -> Claim:
        """阶段 2 ACTIVATE：reserved → active（可带「尚未降生」窗口 pending_birth）。"""
        claim = self.get_claim(claim_id)
        if claim.state is not ClaimState.RESERVED:
            raise IdlError(
                "JZ-IDL-001",
                "claim {} 当前为 {}，只有 reserved 可激活".format(claim.claim_id, claim.state.value),
            )
        identity = self.get(claim.identity_id)
        if identity.status is not IdlState.RESERVED or identity.claimer_id != claim.claimer_id:
            # TTL 已被回收 → 回到步骤 0 重抽（07.1.4）。
            raise IdlError(
                "JZ-IDL-001",
                "身份 {} 已不在 reserved（可能 TTL 回收），请重新认领".format(identity.identity_id),
                identity.identity_id,
            )
        claim.state = ClaimState.ACTIVE
        claim.character_id = str(character_id) if character_id is not None else None
        identity.status = IdlState.ACTIVE
        identity.claimer_id = claim.claimer_id
        identity.pending_birth = claim.character_id is None
        return claim

    def birth(self, claim_id: str) -> Identity:
        """阶段 3 BIRTH：角色卡落库，``pending_birth`` 置 false。"""
        claim = self.get_claim(claim_id)
        if claim.state is not ClaimState.ACTIVE:
            raise IdlError(
                "JZ-IDL-001",
                "claim {} 当前为 {}，只有 active 可出生登记".format(claim.claim_id, claim.state.value),
            )
        identity = self.get(claim.identity_id)
        if identity.status is not IdlState.ACTIVE:
            raise IdlError(
                "JZ-IDL-001",
                "身份 {} 当前为 {}，不可出生登记".format(identity.identity_id, identity.status.value),
                identity.identity_id,
            )
        if not identity.pending_birth:
            raise IdlError(
                "JZ-IDL-001",
                "身份 {} 已完成出生登记（pending_birth=false）".format(identity.identity_id),
                identity.identity_id,
            )
        identity.pending_birth = False
        return identity

    # -- 死亡 / 封存 / 否决 -----------------------------------------------

    def die(self, identity_id: str) -> Identity:
        """阶段 4 DECEASED：死亡结算开始（claim 保留 active，防借死亡重抢）。"""
        identity = self.get(identity_id)
        if identity.status is not IdlState.ACTIVE:
            raise IdlError(
                "JZ-IDL-001",
                "身份 {} 当前为 {}，只有 active 可死亡结算".format(
                    identity.identity_id, identity.status.value
                ),
                identity.identity_id,
            )
        identity.status = IdlState.DECEASED
        return identity

    def seal(self, identity_id: str) -> Identity:
        """阶段 5 SEAL：《列传》落库后封存（吸收态）。"""
        identity = self.get(identity_id)
        if identity.status is not IdlState.DECEASED:
            raise IdlError(
                "JZ-IDL-001",
                "身份 {} 当前为 {}，只有 deceased 可封存".format(
                    identity.identity_id, identity.status.value
                ),
                identity.identity_id,
            )
        identity.status = IdlState.SEALED
        claim = self.claim_for(identity.identity_id)
        if claim is not None:
            claim.state = ClaimState.SEALED
            self._claimer_claim.pop(claim.claimer_id, None)
        return identity

    def veto(self, identity_id: str, reason: str = "") -> Identity:
        """合规否决（C11）：暂停/永不入池，吸收态。

        允许来源：``available`` / ``reserved`` / ``active``（人工隔离，需双人复核）。
        ``deceased`` 只能走 ``seal``；``sealed`` 不可再 veto。
        """
        identity = self.get(identity_id)
        if identity.status in (IdlState.DECEASED, IdlState.SEALED, IdlState.VETOED):
            raise IdlError(
                "JZ-IDL-001",
                "身份 {} 当前为 {}，不可否决（deceased→sealed；sealed/vetoed 为吸收态）".format(
                    identity.identity_id, identity.status.value
                ),
                identity.identity_id,
            )
        identity.status = IdlState.VETOED
        identity.pending_birth = False
        identity.veto_reason = str(reason or "")
        self._veto_reasons[identity.identity_id] = str(reason or "")
        claim = self.claim_for(identity.identity_id)
        if claim is not None:
            claim.state = ClaimState.SEALED
            self._claimer_claim.pop(claim.claimer_id, None)
        identity.claimer_id = None
        return identity

    # -- 对账 -------------------------------------------------------------

    def check_invariants(self) -> List[str]:
        """返回不变量违例清单（空列表 = 通过）。生产每日对账脚本同口径。"""
        problems: List[str] = []
        if len(set(self._quad_index.values())) != len(self._quad_index):
            problems.append("INV-2: quad_hash 索引存在重复")
        for identity in self._identities.values():
            if identity.status is IdlState.RESERVED:
                claim = self.claim_for(identity.identity_id)
                if claim is None or claim.reserved_until is None:
                    problems.append("INV-3: reserved 身份 {} 缺少带 TTL 的 claim".format(identity.identity_id))
                elif claim.reserved_until - claim.created_at > IDL_RESERVE_TTL_MAX_SECONDS + 1e-6:
                    problems.append("INV-3: claim {} TTL 超过 60 现实秒".format(claim.claim_id))
            if identity.status is IdlState.ACTIVE and not identity.pending_birth:
                claim = self.claim_for(identity.identity_id)
                if claim is None or claim.character_id is None:
                    problems.append(
                        "INV-3: active 且非 pending_birth 的身份 {} 缺少对应角色".format(identity.identity_id)
                    )
        return problems


def seed_identities(rows: Sequence[Dict[str, Any]]) -> List[Identity]:
    """便捷工厂：把种子表 dict 转成 ``available`` 身份（API 层 seed.py 使用）。"""
    identities: List[Identity] = []
    for index, row in enumerate(rows):
        data = dict(row)
        data.setdefault("identity_id", "IDL-{:05d}".format(index + 1))
        data.setdefault("tier", TIER_PRESUMED)
        data.setdefault("surname", "")
        data.setdefault("clan_name", "")
        data.setdefault("father_name", "")
        data.setdefault("gender", "male")
        data.setdefault("source_kind", "seed")
        data.setdefault("rights_status", RIGHTS_PUBLIC_DOMAIN)
        identities.append(Identity(**data))
    return identities


__all__ = [
    "Claim",
    "ClaimState",
    "IDL_RESERVE_TTL_MAX_SECONDS",
    "IdlError",
    "IdlState",
    "Identity",
    "IdentityLedger",
    "QUAD_HASH_LEN",
    "RIGHTS_CLAIMED_PENDING",
    "RIGHTS_LICENSED",
    "RIGHTS_PUBLIC_DOMAIN",
    "RIGHTS_REMOVED",
    "RIGHTS_STATUSES",
    "SOURCE_KINDS",
    "TIERS",
    "TIER_CROWNED",
    "TIER_MATERIALIZED",
    "TIER_PRESUMED",
    "quad_hash",
    "quad_key",
    "seed_identities",
]
