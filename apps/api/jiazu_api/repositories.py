"""异步仓储层（Repository）。

约定：
- 只做「取/存」，不做业务编排；编排在 routes 里。
- 所有写操作 ``flush`` 不 ``commit``，由调用方（路由或单测）决定事务边界。
- 幂等：认领身份用「部分唯一索引 + savepoint 重试」；重复写榜文/信件由调用方生成新 id。
"""

from __future__ import annotations

import secrets
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from . import models


def new_id(prefix: str) -> str:
    """短 id（时间序 + 随机），便于日志排查；不使用 uuid4 以缩短 URL/帧长。"""
    return "{}_{:x}{}".format(prefix, int(time.time() * 1000), secrets.token_hex(3))


class PlayerRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_player(
        self, name: str, device: str = "web", locale: str = "zh"
    ) -> Tuple[models.Player, models.Soul]:
        base = name.strip()[:64] or "无名"
        display = base
        existing = (
            await self.session.execute(select(models.Player.id).where(models.Player.name == display).limit(1))
        ).scalar_one_or_none()
        if existing is not None:
            for i in range(2, 100):
                cand = "{}·{}".format(base, i)
                hit = (
                    await self.session.execute(select(models.Player.id).where(models.Player.name == cand).limit(1))
                ).scalar_one_or_none()
                if hit is None:
                    display = cand
                    break
            else:
                import secrets

                display = "{}·{}".format(base, secrets.token_hex(2))
        soul = models.Soul(id=new_id("s"), player_id="pending", incarnation_count=0)
        player = models.Player(
            id=new_id("p"), name=display, device=device, locale=locale, soul_id=soul.id
        )
        soul.player_id = player.id
        self.session.add_all([player, soul])
        await self.session.flush()
        return player, soul

    async def get(self, player_id: str) -> Optional[models.Player]:
        return await self.session.get(models.Player, player_id)

    async def get_soul(self, soul_id: str) -> Optional[models.Soul]:
        return await self.session.get(models.Soul, soul_id)

    async def current_character(self, player_id: str) -> Optional[models.Character]:
        stmt = (
            select(models.Character)
            .where(models.Character.player_id == player_id)
            .where(models.Character.life_state.in_(["unborn", "alive", "dying"]))
            .order_by(models.Character.created_at.desc())
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def count_players(self) -> int:
        return int((await self.session.execute(select(func.count(models.Player.id)))).scalar_one())


class IdentityRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def pool_size(self) -> int:
        stmt = select(func.count(models.Identity.id)).where(models.Identity.state == "available")
        return int((await self.session.execute(stmt)).scalar_one())

    async def get(self, identity_id: str) -> Optional[models.Identity]:
        return await self.session.get(models.Identity, identity_id)

    async def _pick_available(
        self, era_tag: Optional[str] = None, gender: Optional[str] = None, famous_only: bool = False,
        ordinary_only: bool = False, exclude_home: Optional[str] = None,
    ) -> Optional[models.Identity]:
        stmt = (
            select(models.Identity)
            .where(models.Identity.state == "available")
            .order_by(models.Identity.id)
            .limit(1)
        )
        if era_tag:
            stmt = stmt.where(models.Identity.era_tag == era_tag)
        if famous_only:
            # 只选「有史载卒年」的人物，保证生卒与生平可核。
            stmt = stmt.where(models.Identity.tier.in_(("crowned", "materialized", "presumed")))
            stmt = stmt.where(models.Identity.source_kind != "generated")
            stmt = stmt.where(
                models.Identity.id.in_(
                    select(models.ScriptedEvent.identity_id).where(models.ScriptedEvent.kind == "death")
                )
            )
            stmt = stmt.where(
                models.Identity.full_name.not_in(select(models.Character.name))
            )
        if ordinary_only:
            # 普通投生只用群像/小人物，不把史书名人当默认身份。
            stmt = stmt.where(models.Identity.tier == "cohort")
        if gender in ("male", "female"):
            stmt = stmt.where(models.Identity.gender == gender)
        if exclude_home:
            stmt = stmt.where(models.Identity.home_town != exclude_home)
        dialect = self.session.bind.dialect.name if self.session.bind is not None else ""
        if dialect == "postgresql":
            stmt = stmt.with_for_update(skip_locked=True)
        elif dialect in ("mysql", "mariadb"):
            # MySQL 5.7 没有 SKIP LOCKED；用普通 FOR UPDATE 串行化认领。
            stmt = stmt.with_for_update()
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def claim_identity(
        self,
        player_id: str,
        *,
        character_id: Optional[str] = None,
        max_retry: int = 5,
        era_tag: Optional[str] = None,
        gender: Optional[str] = None,
        famous_only: bool = False,
        ordinary_only: bool = False,
        exclude_home: Optional[str] = None,
    ) -> models.Identity:
        """从池中随机认领一个身份：available → active（写 claims）。

        并发安全：靠 ``uq_claims_identity_live`` 部分唯一索引；冲突则换一个身份重试。
        """
        last_err: Optional[Exception] = None
        for _ in range(max_retry):
            identity = await self._pick_available(
                era_tag, gender, famous_only=famous_only, ordinary_only=ordinary_only,
                exclude_home=exclude_home,
            )
            generated = False
            if identity is None and famous_only:
                raise LookupError("NO_FAMOUS_IDENTITY")
            if identity is None:
                # 真实身份池耗尽：按需生成唯一「群像」身份（30k 在线可扩展）
                from .idfactory import create_generated_identity

                try:
                    async with self.session.begin_nested():
                        identity = await create_generated_identity(
                            self.session, era_tag or "pre_qin", player_id, gender
                        )
                    generated = True
                except IntegrityError:
                    await self.session.rollback()
                    continue
            try:
                async with self.session.begin_nested():
                    claim = models.Claim(
                        id=new_id("cl"),
                        identity_id=identity.id,
                        character_id=character_id,
                        player_id=player_id,
                        claim_kind="player",
                        state="active",
                        fencing=1,
                    )
                    claim.activated_at = models.utcnow()
                    self.session.add(claim)
                    identity.state = "active"
                    identity.pending_birth = False
                    await self.session.flush()
                if generated:
                    # 生成身份已 active；补 claim 状态一致
                    pass
                return identity
            except IntegrityError as exc:  # 23505 / UNIQUE constraint failed
                last_err = exc
                await self.session.rollback()
                continue
        raise RuntimeError("IDENTITY_CLAIM_CONFLICT") from last_err

    async def claim_for_character(self, identity_id: str, player_id: str, character_id: str) -> models.Claim:
        claim = models.Claim(
            id=new_id("cl"),
            identity_id=identity_id,
            character_id=character_id,
            player_id=player_id,
            claim_kind="player",
            state="active",
            fencing=1,
        )
        claim.activated_at = models.utcnow()
        self.session.add(claim)
        await self.session.flush()
        return claim

    async def active_claim(self, identity_id: str) -> Optional[models.Claim]:
        stmt = (
            select(models.Claim)
            .where(models.Claim.identity_id == identity_id)
            .where(models.Claim.state.in_(["reserved", "active"]))
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()


class CharacterRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_character(
        self,
        *,
        player_id: str,
        soul_id: str,
        identity: models.Identity,
        incarnation_index: int = 1,
        game_seconds: int = 0,
        location_id: str = "li_feng",
        display_name: Optional[str] = None,
    ) -> models.Character:
        char = models.Character(
            id=new_id("ch"),
            identity_id=identity.id,
            soul_id=soul_id,
            player_id=player_id,
            incarnation_index=incarnation_index,
            name=display_name or identity.full_name,
            gender=identity.gender,
            birth_gy=int(identity.birth_gy),
            birth_game_seconds=int(identity.birth_gy) * 31_556_952,
            life_state="alive",
            age_gy=0.0,
            life_anchor_real_ts=models.utcnow(),
            life_anchor_age_gy=0.0,
            location_id=location_id,
            is_first_life=(incarnation_index == 1),
            attributes={
                "body": {"health": 70, "constitution": 0.55},
                "talent": {"literacy": 0.05, "craft": 0.2},
                "personality": {"openness": 0.5, "conscientiousness": 0.6},
            },
            status_flags=["first_life_grace"] if incarnation_index == 1 else [],
        )
        self.session.add(char)
        await self.session.flush()
        from .persona import ensure_persona

        await ensure_persona(self.session, char, identity)
        return char

    async def get(self, character_id: str) -> Optional[models.Character]:
        return await self.session.get(models.Character, character_id)

    async def get_by_player(self, player_id: str) -> Optional[models.Character]:
        stmt = (
            select(models.Character)
            .where(models.Character.player_id == player_id)
            .order_by(models.Character.created_at.desc())
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def set_life_state(self, character_id: str, state: str, death_game_seconds: Optional[int] = None) -> None:
        char = await self.get(character_id)
        if char is None:
            return
        char.life_state = state
        if death_game_seconds is not None:
            char.death_game_seconds = death_game_seconds
        await self.session.flush()

    async def list_memories(self, character_id: str, limit: int = 40) -> List[models.Memory]:
        stmt = (
            select(models.Memory)
            .where(models.Memory.character_id == character_id)
            .order_by(models.Memory.game_seconds.desc())
            .limit(limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def add_memory(
        self,
        *,
        character_id: str,
        soul_id: Optional[str],
        summary: str,
        kind: str = "this_life",
        game_seconds: int = 0,
        clarity: float = 1.0,
    ) -> models.Memory:
        mem = models.Memory(
            id=new_id("m"),
            character_id=character_id,
            soul_id=soul_id,
            kind=kind,
            summary=summary[:400],
            clarity=clarity,
            game_seconds=game_seconds,
        )
        self.session.add(mem)
        await self.session.flush()
        return mem


class SceneRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_scene(
        self,
        *,
        character: models.Character,
        player_id: str,
        kind: str,
        locale: str,
        blocks: Sequence[Dict[str, Any]],
        game_seconds: int,
        command_text: Optional[str] = None,
        client_command_id: Optional[str] = None,
        place_label: str = "",
        viewport_width: int = 390,
        fact_pack_hash: Optional[str] = None,
        degraded: Optional[str] = None,
    ) -> models.Scene:
        scene = models.Scene(
            id=new_id("sc"),
            character_id=character.id,
            player_id=player_id,
            kind=kind,
            locale=locale,
            game_seconds=int(game_seconds),
            place_label=place_label[:96],
            command_text=(command_text or "")[:2000] or None,
            client_command_id=(client_command_id or "")[:64] or None,
            blocks=list(blocks),
            fact_pack_hash=fact_pack_hash,
            viewport_width=int(viewport_width),
            degraded=degraded,
        )
        self.session.add(scene)
        await self.session.flush()
        return scene

    async def append_event(
        self,
        *,
        event_type: str,
        payload: Dict[str, Any],
        game_seconds: int,
        scene_id: Optional[str] = None,
        character_id: Optional[str] = None,
    ) -> models.Event:
        ev = models.Event(
            id=new_id("ev"),
            scene_id=scene_id,
            character_id=character_id,
            type=event_type,
            payload=payload,
            game_seconds=int(game_seconds),
        )
        self.session.add(ev)
        await self.session.flush()
        return ev

    async def record_llm_call(
        self,
        *,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost_cny: float,
        latency_ms: int,
        scene_id: Optional[str] = None,
        player_id: Optional[str] = None,
        character_id: Optional[str] = None,
        tier: str = "B",
        locale: str = "zh",
        purpose: str = "scene_generate",
        mock: bool = False,
    ) -> models.LlmCall:
        call = models.LlmCall(
            scene_id=scene_id,
            player_id=player_id,
            character_id=character_id,
            tier=tier,
            model=model,
            locale=locale,
            purpose=purpose,
            prompt_tokens=int(prompt_tokens),
            completion_tokens=int(completion_tokens),
            cost_cny=float(cost_cny),
            latency_ms=int(latency_ms),
            mock=mock,
        )
        self.session.add(call)
        await self.session.flush()
        return call

    async def list_scenes(
        self, character_id: str, limit: int = 20
    ) -> List[models.Scene]:
        stmt = (
            select(models.Scene)
            .where(models.Scene.character_id == character_id)
            .order_by(models.Scene.game_seconds.desc(), models.Scene.created_at.desc())
            .limit(limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_events(
        self, character_id: str, limit: int = 100
    ) -> List[models.Event]:
        stmt = (
            select(models.Event)
            .where(models.Event.character_id == character_id)
            .order_by(models.Event.game_seconds.desc())
            .limit(limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())


class SocialRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # --- 榜文 / 市井 ---
    async def list_board(self, location_id: str, limit: int = 30) -> List[models.BoardPost]:
        stmt = (
            select(models.BoardPost)
            .where(models.BoardPost.location_id == location_id)
            .order_by(models.BoardPost.game_seconds.desc(), models.BoardPost.created_at.desc())
            .limit(limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def create_post(
        self,
        *,
        location_id: str,
        author_character_id: Optional[str],
        author_label: str,
        text: str,
        game_seconds: int,
        board_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
        ttl_game_days: int = 30,
    ) -> models.BoardPost:
        post = models.BoardPost(
            id=new_id("bp"),
            board_id=(board_id or location_id)[:32],
            location_id=location_id,
            author_character_id=author_character_id,
            author_label=author_label[:64],
            text=text.strip()[:200],
            game_seconds=int(game_seconds),
            expires_game_seconds=int(game_seconds + ttl_game_days * 86_400),
            tags=list(tags or []),
        )
        self.session.add(post)
        await self.session.flush()
        return post

    # --- 信匣 ---
    async def send_letter(
        self,
        *,
        from_character_id: Optional[str],
        to_character_id: Optional[str],
        sender_label: str,
        body: str,
        game_seconds: int,
        locale: str = "zh",
        from_location_id: Optional[str] = None,
        from_transit: bool = False,
        replied_to: Optional[str] = None,
    ) -> models.Letter:
        letter = models.Letter(
            id=new_id("lt"),
            from_character_id=from_character_id,
            to_character_id=to_character_id,
            sender_label=sender_label[:64],
            from_location_id=from_location_id,
            from_transit=from_transit,
            replied_to=replied_to,
            body=body.strip()[:400],
            locale=locale,
            game_seconds=int(game_seconds),
        )
        self.session.add(letter)
        await self.session.flush()
        return letter

    async def inbox(self, character_id: str, limit: int = 30) -> List[models.Letter]:
        stmt = (
            select(models.Letter)
            .where(
                (models.Letter.to_character_id == character_id)
                | (models.Letter.to_character_id.is_(None))
            )
            .order_by(models.Letter.created_at.desc())
            .limit(limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def mark_letter_read(self, letter_id: str) -> None:
        letter = await self.session.get(models.Letter, letter_id)
        if letter is not None:
            letter.read = True
            if letter.read_at is None:
                letter.read_at = models.utcnow()
            await self.session.flush()

    # --- 关系 ---
    async def upsert_relation(
        self,
        *,
        from_character_id: str,
        to_character_id: str,
        stage: Optional[str] = None,
        strength_delta: float = 0.0,
        game_seconds: int = 0,
        note: str = "",
    ) -> models.Relation:
        stmt = select(models.Relation).where(
            models.Relation.from_character_id == from_character_id,
            models.Relation.to_character_id == to_character_id,
        )
        rel = (await self.session.execute(stmt)).scalar_one_or_none()
        if rel is None:
            rel = models.Relation(
                id=new_id("rl"),
                from_character_id=from_character_id,
                to_character_id=to_character_id,
                stage=stage or "acquainted",
                strength=min(1.0, max(0.0, strength_delta)),
                last_contact_gs=int(game_seconds),
                history=[note] if note else [],
            )
            self.session.add(rel)
        else:
            if stage:
                rel.stage = stage
            rel.strength = min(1.0, max(0.0, float(rel.strength) + strength_delta))
            rel.last_contact_gs = int(game_seconds)
            rel.history = list(rel.history or []) + ([note] if note else [])
        await self.session.flush()
        return rel

    async def list_relations(self, character_id: str, limit: int = 50) -> List[models.Relation]:
        stmt = (
            select(models.Relation)
            .where(models.Relation.from_character_id == character_id)
            .order_by(models.Relation.strength.desc())
            .limit(limit)
        )
        return list((await self.session.execute(stmt)).scalars().all())


class VolumeRepo:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_all(self) -> List[models.Volume]:
        stmt = select(models.Volume).order_by(models.Volume.seq.asc())
        return list((await self.session.execute(stmt)).scalars().all())

    async def current(self) -> Optional[models.Volume]:
        stmt = select(models.Volume).where(models.Volume.state == "live").order_by(models.Volume.seq.asc()).limit(1)
        vol = (await self.session.execute(stmt)).scalar_one_or_none()
        if vol is not None:
            return vol
        stmt = select(models.Volume).order_by(models.Volume.seq.asc()).limit(1)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get(self, volume_id: str) -> Optional[models.Volume]:
        return await self.session.get(models.Volume, volume_id)


__all__ = [
    "CharacterRepo",
    "IdentityRepo",
    "PlayerRepo",
    "SceneRepo",
    "SocialRepo",
    "VolumeRepo",
    "new_id",
]
