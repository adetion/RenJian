"""礼制仪式：以先秦/西周为骨架，供本游戏的家庭、生育、成长节点使用。

设计原则：
- 不混用唐宋明清礼制；当前共世只走先秦简化礼，未来穿越朝代可另配定义；
- 不把现实 1 日=1 月强加给游戏；窗口按角色年龄/游戏时间；
- 不因缺一件道具就卡死人生：缺物降级，不错过硬节点；
- NPC 可代为主持/观礼，但玩家亲办的声望与关系收益更高；
- 所有完成写 Event、causality、族谱可见记录。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society
from .repositories import new_id

# kind / subject / window / steps / final effects
# 年龄单位：游戏年。
RITUALS: Dict[str, Dict[str, Any]] = {
    "birth.wash3": {
        "kind": "birth", "subject": "child", "roles": ["host", "mother", "midwife", "elder"], "title_zh": "洗三", "title_en": "Third-Day Bath",
        "min_age": 0.0, "max_age": 0.06, "late_age": 0.15,
        "items": ["艾叶"],
        "steps": [
            {"id": "add_coins", "actor": "host", "zh": "长辈往浴盆里添一枚铜钱，说：洗洗头，做王侯。", "en": "An elder drops a coin into the basin."},
            {"id": "wash", "actor": "midwife", "zh": "稳婆以艾水洗儿，祝曰：洗洗腰，一辈高。", "en": "The midwife washes the child with mugwort water."},
        ],
        "effects": {"health": 2, "reputation_local": 2, "memory": "你完成了洗三。"},
    },
    "birth.fullmoon": {
        "kind": "birth", "subject": "child", "roles": ["host", "mother", "elder"], "title_zh": "满月", "title_en": "First Month",
        "min_age": 0.04, "max_age": 0.15, "late_age": 0.3,
        "items": [],
        "steps": [
            {"id": "shave", "actor": "elder", "zh": "祖母剃去胎发，留下一撮百岁毛。", "en": "A grandmother shaves the baby's first hair, keeping a lock."},
            {"id": "name", "actor": "host", "zh": "父亲在族谱上写下乳名；母亲抱儿出月，回娘家。", "en": "The father records a childhood name; the mother takes the child to her natal home."},
        ],
        "effects": {"health": 1, "reputation_local": 2, "memory": "你过了满月。"},
    },
    "birth.hundred": {
        "kind": "birth", "subject": "child", "roles": ["host", "mother", "elder"], "title_zh": "百日", "title_en": "Hundredth Day",
        "min_age": 0.24, "max_age": 0.4, "late_age": 0.55,
        "items": ["长命锁"],
        "steps": [
            {"id": "lock", "actor": "mother", "zh": "母亲取出一枚长命锁，系在婴儿颈上。", "en": "The mother fastens a longevity lock around the child's neck."},
            {"id": "bless", "actor": "elder", "zh": "亲友依次添一句祝福；孩子咯咯笑了。", "en": "Kin and friends add blessings; the child laughs."},
        ],
        "effects": {"health": 1, "reputation_local": 2, "memory": "你戴上了长命锁。"},
    },
    "growth.zhuazhou": {
        "kind": "growth", "subject": "child", "roles": ["host", "subject", "guest"], "title_zh": "抓周", "title_en": "First-Birthday Choice",
        "min_age": 0.9, "max_age": 1.15, "late_age": 1.5,
        "items": [],
        "steps": [
            {"id": "prepare", "actor": "host", "zh": "父母在席上摆下书、笔、算筹、弓矢、针线、钱币。", "en": "The parents lay out books, brush, counters, bow, needlework and coins."},
            {"id": "take", "actor": "subject", "zh": "孩子爬过席子，伸手抓起一件东西。满堂宾客都看着那只手。", "en": "The child crawls across the mat and takes one thing; the guests watch."},
        ],
        "effects": {"intelligence": 1, "reputation_local": 3, "memory": "你抓过周，席上的人都记得。"},
    },
    "growth.kaimeng": {
        "kind": "growth", "subject": "child", "roles": ["host", "subject", "teacher"], "title_zh": "开蒙", "title_en": "First Lessons",
        "min_age": 6.0, "max_age": 9.0, "late_age": 12.0,
        "items": ["束脩"],
        "steps": [
            {"id": "bow_teacher", "actor": "teacher", "zh": "孩子向孔子牌位与塾师各拜一拜。", "en": "The child bows to the tablet of Confucius and to the teacher."},
            {"id": "first_word", "actor": "subject", "zh": "塾师以朱砂点额，孩子提笔写下第一个「人」字。", "en": "The teacher dots the brow with cinnabar; the child writes the first word."},
        ],
        "effects": {"intelligence": 2, "reputation_local": 2, "memory": "你开蒙读书了。"},
    },
    "growth.shufa": {
        "kind": "growth", "subject": "self", "gender": "male", "roles": ["host", "mother"], "title_zh": "束发", "title_en": "Bound Hair",
        "min_age": 15.0, "max_age": 17.0, "late_age": 35.0,
        "items": [],
        "steps": [
            {"id": "bind", "actor": "mother", "zh": "母亲替你把散着的头发束成一髻，换上新簪。", "en": "Your mother binds your loose hair into a topknot and sets a pin."},
            {"id": "address", "actor": "host", "zh": "从此里中人不再唤你乳名，改称「某哥」。", "en": "From this day the lane no longer calls you by your childhood name."},
        ],
        "effects": {"reputation_local": 2, "title": "束发", "memory": "你束发了。"},
    },
    "growth.jiji": {
        "kind": "growth", "subject": "self", "gender": "female", "roles": ["host", "mother"], "title_zh": "及笄", "title_en": "Hairpin Rite",
        "min_age": 15.0, "max_age": 17.0, "late_age": 35.0,
        "items": [],
        "steps": [
            {"id": "pin", "actor": "mother", "zh": "母亲为你加笄，低声道：今后要自己持重。", "en": "Your mother pins your hair and says: from now on, hold yourself with care."},
            {"id": "address", "actor": "host", "zh": "里中人改称你「某娘」；议婚的门，从今日才真正打开。", "en": "The lane now calls you by your adult name."},
        ],
        "effects": {"reputation_local": 3, "title": "及笄", "memory": "你及笄了。"},
    },
    "growth.guanli": {
        "kind": "growth", "subject": "self", "gender": "male", "roles": ["host", "guest"], "title_zh": "冠礼", "title_en": "Capping Rite",
        "min_age": 20.0, "max_age": 22.0, "late_age": 35.0,
        "items": ["冠服"],
        "steps": [
            {"id": "cap1", "actor": "host", "zh": "正宾为你加缁布冠，祝曰：弃尔幼志，顺尔成德。", "en": "The guest of honor adds the first cap."},
            {"id": "cap2", "actor": "host", "zh": "再加皮弁；三加爵弁。堂上钟磬无声，只有衣料摩擦的轻响。", "en": "The second and third caps are added."},
            {"id": "zi", "actor": "host", "zh": "正宾取字，你拜父母、拜正宾、拜宗庙。族长在谱上写下：某年某月冠，字某。", "en": "The guest gives you a courtesy name; you bow to parents, guest and ancestors."},
        ],
        "effects": {"reputation_local": 5, "reputation_clan": 3, "title": "冠者", "memory": "你行过冠礼，得了字。"},
    },
    "marriage.six_rites": {
        "kind": "betrothal", "subject": "self", "hidden": True,
        "roles": ["host", "spouse", "matchmaker", "parent"],
        "title_zh": "六礼", "title_en": "Six Rites",
        "min_age": 15.0, "max_age": 80.0, "late_age": 999.0,
        "items": ["雁", "酒", "布"],
        "steps": [
            {"id": "nacai", "actor": "host", "zh": "你请媒人执雁往对方家纳采；媒人敛衽而前，说明两家结好之意。", "en": "You send a matchmaker with a goose to open the proposal."},
            {"id": "wenming", "actor": "spouse", "zh": "对方交出庚帖，写明姓名、生辰与三代；媒人把帖子带回。", "en": "The other family hands over the horoscope and lineage."},
            {"id": "naji", "actor": "host", "zh": "你在家庙前占卜，得吉；媒人持雁往告女家。", "en": "You divine at the ancestral hall and send the auspicious word."},
            {"id": "nazheng", "actor": "host", "zh": "你备下聘礼与婚书，两家长辈画押；婚约自此有了分量。", "en": "You present the betrothal gifts and the marriage letter."},
            {"id": "qingqi", "actor": "spouse", "zh": "对方应下婚期，媒人持雁回报；两家的日子定在一处。", "en": "The other family agrees to the wedding date."},
            {"id": "qinying", "actor": "host", "zh": "亲迎之日，你执雁入门，拜见对方父母；从此两家合为一户。", "en": "On the wedding day you bring the goose and bow to the other family."},
        ],
        "effects": {"reputation_local": 5, "reputation_clan": 2, "relationship_spouse": 5, "memory": "你行完了六礼。"},
    },
    "marriage.wedding": {
        "kind": "marriage", "subject": "self", "roles": ["host", "spouse", "parent"], "title_zh": "成婚礼", "title_en": "Wedding Rite",
        "min_age": 15.0, "max_age": 80.0, "late_age": 999.0,
        "items": ["酒"],
        "steps": [
            {"id": "bow_heaven", "actor": "host", "zh": "司仪唱：一拜天地。你与配偶转身向门外，躬身下拜。", "en": "You bow to Heaven and Earth with your spouse."},
            {"id": "bow_parents", "actor": "parent", "zh": "二拜高堂。父母坐上首，受你们一拜；母亲别过脸去。", "en": "You bow to your parents."},
            {"id": "hejin", "actor": "spouse", "zh": "合卺。两只瓢以红线系着，你们交臂而饮；酒微苦。", "en": "You drink the union cup, arms crossed."},
            {"id": "miao", "actor": "host", "zh": "次日庙见。你把新妇的名字写入族谱，香火前多了一个人。", "en": "The next day you present your spouse before the ancestors."},
        ],
        "effects": {"reputation_local": 6, "relationship_spouse": 5, "memory": "你补行了成婚礼。"},
    },
}

STEP_ORDER = {k: [s["id"] for s in v["steps"]] for k, v in RITUALS.items()}


GS_YEAR = 31_556_952


def _age(char: models.Character, gs: Optional[int] = None) -> float:
    try:
        age = float(char.age_gy or 0.0)
    except Exception:
        age = 0.0
    if gs is not None and char.birth_game_seconds:
        age = max(age, max(0.0, (int(gs) - int(char.birth_game_seconds)) / GS_YEAR))
    return age


def _eligible(defn: Dict[str, Any], age: float) -> str:
    if age < float(defn["min_age"]):
        return "early"
    if age <= float(defn["max_age"]):
        return "available"
    if age <= float(defn["late_age"]):
        return "late"
    return "past"


def _era_context(gs: int) -> Dict[str, Any]:
    """当前朝代礼制速览：祭祖/冠婚丧祭/节庆/禁忌，随 module 分支。"""
    try:
        from . import era_ritual, stages

        module_id = str((stages.module_for(int(gs) // GS_YEAR) or {}).get("moduleId") or "")
        return era_ritual.for_module(module_id)
    except Exception:
        return {"moduleId": "", "known": False}


async def _subject_for(session: AsyncSession, char: models.Character, defn: Dict[str, Any], subject_id: Optional[str]):
    if defn.get("subject") == "self":
        return char
    if not subject_id:
        raise ValueError("SUBJECT_REQUIRED")
    subject = await session.get(models.Character, subject_id)
    if subject is None or subject.life_state != "alive":
        raise ValueError("NO_SUBJECT")
    if subject.household_id != char.household_id and subject.id != char.id:
        raise ValueError("NOT_HOUSEHOLD")
    return subject


async def catalog(session: AsyncSession, char: models.Character, gs: int) -> Dict[str, Any]:
    children = list(
        (
            await session.execute(
                select(models.Character).where(
                    models.Character.household_id == char.household_id,
                    models.Character.id != char.id,
                    models.Character.life_state == "alive",
                    models.Character.is_npc.is_(True),
                ).order_by(models.Character.birth_game_seconds)
            )
        ).scalars().all()
    )
    rows = []
    for key, defn in RITUALS.items():
        subject = char if defn.get("subject") == "self" else None
        candidates = [char] if subject is not None else children
        for cand in candidates:
            if defn.get("subject") == "child" and cand.id == char.id:
                continue
            age = _age(cand, gs)
            if defn.get("gender") and defn["gender"] != cand.gender:
                continue
            status = _eligible(defn, age)
            if status == "past":
                continue
            existing = (
                await session.execute(
                    select(models.RitualInstance).where(
                        models.RitualInstance.subject_character_id == cand.id,
                        models.RitualInstance.ritual_key == key,
                    ).order_by(models.RitualInstance.created_at.desc())
                )
            ).scalars().first()
            if existing is not None and existing.state in ("completed", "degraded"):
                continue
            if defn["kind"] == "marriage":
                if not char.spouse_character_id:
                    continue
            rows.append({
                "key": key,
                "kind": defn["kind"],
                "title": defn["title_zh"],
                "titleEn": defn["title_en"],
                "subject": {"characterId": cand.id, "name": cand.name, "age": round(age, 2)},
                "status": status,
                "window": {"minAge": defn["min_age"], "maxAge": defn["max_age"]},
                "steps": [{"id": s["id"], "text": s["zh"], "textEn": s["en"]} for s in defn["steps"]],
                "instance": _payload(existing) if existing else None,
            })
    return {"rituals": rows, "count": len(rows)}


ROLE_LABELS = {
    "host": ("主持", "Host"),
    "spouse": ("配偶", "Spouse"),
    "mother": ("母亲", "Mother"),
    "parent": ("高堂", "Parents"),
    "subject": ("行礼者", "Subject"),
    "midwife": ("稳婆", "Midwife"),
    "elder": ("族老", "Elder"),
    "teacher": ("塾师", "Teacher"),
    "guest": ("正宾", "Guest of honor"),
}


def _role_label(role: str, locale: str = "zh") -> str:
    pair = ROLE_LABELS.get(role) or (role, role)
    return pair[1] if locale == "en" else pair[0]


async def _character_for_role(session: AsyncSession, char: models.Character, subject: models.Character, role: str, partner: Optional[models.Character] = None) -> Optional[models.Character]:
    if role == "host":
        return char
    if role == "subject":
        return subject
    if role == "spouse":
        if partner is not None:
            return partner
        return await session.get(models.Character, char.spouse_character_id) if char.spouse_character_id else None
    if role == "mother":
        if subject.id == char.id:
            return None
        return char if char.gender == "female" else (
            await session.get(models.Character, char.spouse_character_id) if char.spouse_character_id else None
        )
    # 高堂、稳婆、族老、塾师、正宾：当前家庭模型里由 NPC/系统代行。
    return None


async def _participant_map(session: AsyncSession, inst: models.RitualInstance) -> Dict[str, models.RitualParticipant]:
    rows = list((await session.execute(
        select(models.RitualParticipant).where(models.RitualParticipant.ritual_id == inst.id)
    )).scalars().all())
    return {p.role: p for p in rows}


def _participant_state(character: Optional[models.Character], role: str, host: models.Character) -> tuple[str, bool]:
    if character is None:
        return "auto", True
    if character.id == host.id:
        return "accepted", True
    if character.player_id:
        return "invited", True
    return "auto", True


async def _build_participants(session: AsyncSession, char: models.Character, subject: models.Character, inst: models.RitualInstance, defn: Dict[str, Any], gs: int, partner: Optional[models.Character] = None) -> None:
    for role in defn.get("roles") or ["host"]:
        actor = await _character_for_role(session, char, subject, role, partner=partner)
        state, required = _participant_state(actor, role, char)
        if role == "guest" and defn.get("kind") == "marriage":
            required = False
        p = models.RitualParticipant(
            id=new_id("rp"), ritual_id=inst.id,
            character_id=actor.id if actor else None,
            role=role, name=(actor.name if actor else _role_label(role) + "（代行）"),
            required=required, state=state,
            invited_game_seconds=int(gs),
            meta={"labelEn": _role_label(role, "en"), "auto": (actor is None or (actor.id != char.id and not actor.player_id))},
        )
        session.add(p)
    await session.flush()


async def _waiting(session: AsyncSession, inst: models.RitualInstance) -> List[models.RitualParticipant]:
    pmap = await _participant_map(session, inst)
    return [p for p in pmap.values() if p.required and p.state == "invited"]


def _is_auto_participant(p: models.RitualParticipant, char: models.Character) -> bool:
    return bool((p.meta or {}).get("auto"))


def _actor_character_id(p: models.RitualParticipant) -> Optional[str]:
    return p.character_id


def _payload(inst: models.RitualInstance, participants: Optional[List[models.RitualParticipant]] = None, locale: str = "zh") -> Dict[str, Any]:
    defn = RITUALS.get(inst.ritual_key) or {}
    steps = defn.get("steps") or []
    idx = int(inst.step_index or 0)
    rows = participants or []
    waiting = [p.name for p in rows if p.required and p.state == "invited"]
    return {
        "ritualId": inst.id,
        "key": inst.ritual_key,
        "title": inst.title_zh if locale != "en" else (inst.title_en or inst.title_zh),
        "titleEn": inst.title_en,
        "kind": inst.kind,
        "state": inst.state,
        "stepIndex": idx,
        "stepCount": len(steps),
        "stepsCompleted": list(inst.steps_completed or []),
        "nextStep": ({**steps[idx], "actorLabel": _role_label(steps[idx].get("actor", "host"), locale)} if idx < len(steps) else None),
        "late": bool((inst.meta or {}).get("late")),
        "missingItems": list((inst.meta or {}).get("missingItems") or []),
        "dueGameSeconds": inst.due_game_seconds,
        "participants": [
            {
                "role": p.role, "roleLabel": _role_label(p.role, locale), "name": p.name,
                "characterId": p.character_id, "state": p.state, "required": bool(p.required),
            }
            for p in rows
        ],
        "waitingFor": waiting,
    }


async def _record_step(session: AsyncSession, host: models.Character, inst: models.RitualInstance, defn: Dict[str, Any], step: Dict[str, Any], gs: int) -> None:
    try:
        from . import causality
        await causality.record_major(
            session, host, source_kind="ritual", source_id="{}:{}".format(inst.id, step["id"]),
            code="ritual.step", domain="family",
            zh="{}：{}".format(defn["title_zh"], step["zh"]),
            en="{}: {}".format(defn["title_en"], step["en"]),
            severity=0.2, game_seconds=gs,
            effects={"memory": step["zh"][:160]},
        )
    except Exception:
        pass


async def _execute_step(session: AsyncSession, host: models.Character, inst: models.RitualInstance, defn: Dict[str, Any], step: Dict[str, Any], gs: int) -> str:
    completed = list(inst.steps_completed or [])
    completed.append(step["id"])
    inst.steps_completed = completed
    inst.step_index = int(inst.step_index or 0) + 1
    subject = await session.get(models.Character, inst.subject_character_id)
    text = step["zh"].format(name=subject.name if subject else "", host=host.name)
    await _record_step(session, host, inst, defn, step, gs)
    if inst.step_index >= len(defn["steps"]):
        await _complete(session, host, inst, defn, gs)
    return text


async def _auto_advance(session: AsyncSession, host: models.Character, inst: models.RitualInstance, defn: Dict[str, Any], gs: int) -> None:
    if inst.state not in ("in_progress",):
        return
    steps = defn["steps"]
    while int(inst.step_index or 0) < len(steps):
        step = steps[int(inst.step_index or 0)]
        pmap = await _participant_map(session, inst)
        p = pmap.get(step.get("actor") or "host")
        if p is None or not _is_auto_participant(p, host):
            break
        await _execute_step(session, host, inst, defn, step, gs)
        if inst.state != "in_progress":
            break


async def catalog(session: AsyncSession, char: models.Character, gs: int) -> Dict[str, Any]:
    # 按谱系取本户主人的子代（含 NPC 与玩家孩子）；排除配偶等非子女。
    children = list((await session.execute(
        select(models.Character)
        .join(models.LineageEdge, models.LineageEdge.child_identity_id == models.Character.identity_id)
        .where(models.LineageEdge.parent_identity_id == char.identity_id)
        .where(models.Character.life_state == "alive")
        .order_by(models.Character.birth_game_seconds)
    )).scalars().all())
    rows = []
    for key, defn in RITUALS.items():
        if defn.get("hidden"):
            continue
        candidates = [char] if defn.get("subject") == "self" else children
        for cand in candidates:
            if defn.get("subject") == "child" and cand.id == char.id:
                continue
            age = _age(cand, gs)
            if defn.get("gender") and defn["gender"] != cand.gender:
                continue
            status = _eligible(defn, age)
            if status == "past":
                continue
            if defn["kind"] == "marriage" and not char.spouse_character_id:
                continue
            existing = (await session.execute(
                select(models.RitualInstance).where(
                    models.RitualInstance.subject_character_id == cand.id,
                    models.RitualInstance.ritual_key == key,
                ).order_by(models.RitualInstance.created_at.desc())
            )).scalars().first()
            if existing is not None and existing.state in ("completed", "degraded", "cancelled"):
                continue
            parts = await _participant_map(session, existing) if existing is not None else {}
            rows.append({
                "key": key, "kind": defn["kind"],
                "title": defn["title_zh"], "titleEn": defn["title_en"],
                "subject": {"characterId": cand.id, "name": cand.name, "age": round(age, 2)},
                "status": status,
                "window": {"minAge": defn["min_age"], "maxAge": defn["max_age"]},
                "steps": [{"id": s["id"], "text": s["zh"], "textEn": s["en"], "actor": s.get("actor"), "actorLabel": _role_label(s.get("actor", "host"))} for s in defn["steps"]],
                "instance": _payload(existing, list(parts.values())) if existing else None,
            })
    incoming = []
    invited = list((await session.execute(
        select(models.RitualParticipant).where(
            models.RitualParticipant.character_id == char.id,
            models.RitualParticipant.state.in_(["invited", "accepted"]),
        )
    )).scalars().all())
    for p in invited:
        inst = await session.get(models.RitualInstance, p.ritual_id)
        if inst is None or inst.host_character_id == char.id:
            continue
        pmap = await _participant_map(session, inst)
        payload = _payload(inst, list(pmap.values()))
        payload["myRole"] = p.role
        payload["myRoleLabel"] = _role_label(p.role)
        payload["needsAnswer"] = p.state == "invited"
        payload["canAct"] = bool(
            p.state == "accepted"
            and inst.state == "in_progress"
            and payload.get("nextStep")
            and payload["nextStep"].get("actor") == p.role
        )
        incoming.append(payload)
    return {"rituals": rows, "incoming": incoming, "count": len(rows), "era": _era_context(gs)}


async def start(session: AsyncSession, char: models.Character, *, key: str, subject_id: Optional[str], partner_id: Optional[str] = None, gs: int) -> Dict[str, Any]:
    defn = RITUALS.get(key)
    if defn is None:
        raise ValueError("NO_RITUAL")
    subject = await _subject_for(session, char, defn, subject_id)
    partner: Optional[models.Character] = None
    if defn["kind"] == "betrothal":
        if not partner_id:
            raise ValueError("PARTNER_REQUIRED")
        partner = await session.get(models.Character, partner_id)
        if partner is None or partner.life_state != "alive" or partner.id == char.id:
            raise ValueError("NO_PARTNER")
        if char.spouse_character_id or partner.spouse_character_id:
            raise ValueError("ALREADY_MARRIED")
        try:
            from . import timeline as timeline_mod
            from . import family as family_mod

            if partner.location_id != char.location_id or not timeline_mod.same_realm(char, partner):
                raise ValueError("PARTNER_REMOTE")
            ident = await session.get(models.Identity, char.identity_id)
            pident = await session.get(models.Identity, partner.identity_id)
            if ident is None or pident is None or ident.gender == pident.gender:
                raise ValueError("BAD_PARTNER")
            if ident.surname == pident.surname or await family_mod.are_close_kin(session, ident.id, pident.id):
                raise ValueError("SAME_SURNAME")
            if _age(partner, gs) < 15 or _age(char, gs) < 15:
                raise ValueError("TOO_EARLY")
        except ValueError:
            raise
        except Exception:
            pass
    age = _age(subject, gs)
    status = _eligible(defn, age)
    if status == "early":
        raise ValueError("TOO_EARLY")
    if status == "past":
        raise ValueError("MISSED")
    if defn.get("gender") and defn["gender"] != subject.gender:
        raise ValueError("GENDER")
    if defn["kind"] == "marriage" and not char.spouse_character_id:
        raise ValueError("NOT_MARRIED")
    existing = (await session.execute(
        select(models.RitualInstance).where(
            models.RitualInstance.subject_character_id == subject.id,
            models.RitualInstance.ritual_key == key,
            models.RitualInstance.state.in_(["preparing", "in_progress"]),
        )
    )).scalars().first()
    if existing is not None:
        pmap = await _participant_map(session, existing)
        return {"ritual": _payload(existing, list(pmap.values())), "resumed": True}
    missing: List[str] = []
    for needed in defn.get("items") or []:
        found = (await session.execute(
            select(models.Item.id).where(
                models.Item.character_id == char.id,
                (models.Item.name_zh == needed) | (models.Item.name_en == needed),
            ).limit(1)
        )).scalar_one_or_none()
        if found is None:
            missing.append(str(needed))
    inst = models.RitualInstance(
        id=new_id("ri"), host_character_id=char.id, subject_character_id=subject.id,
        ritual_key=key, kind=defn["kind"], title_zh=defn["title_zh"], title_en=defn["title_en"],
        state="in_progress", step_index=0, steps_completed=[],
        started_game_seconds=int(gs), due_game_seconds=int(gs + 86_400),
        meta={"late": status == "late", "missingItems": missing, "subjectName": subject.name, "hostName": char.name, "partnerId": partner.id if partner else None},
    )
    session.add(inst)
    await session.flush()
    await _build_participants(session, char, subject, inst, defn, gs, partner=partner)
    await session.flush()
    waiting = await _waiting(session, inst)
    if waiting:
        inst.state = "preparing"
    else:
        await _auto_advance(session, char, inst, defn, gs)
    await _record(session, char, inst, defn, gs, started=True)
    pmap = await _participant_map(session, inst)
    return {"ritual": _payload(inst, list(pmap.values())), "resumed": False}


async def step(session: AsyncSession, char: models.Character, *, ritual_id: str, step_id: Optional[str], gs: int) -> Dict[str, Any]:
    inst = await session.get(models.RitualInstance, ritual_id)
    if inst is None or inst.state in ("completed", "degraded", "cancelled"):
        raise ValueError("NO_RITUAL")
    if inst.state == "preparing":
        raise ValueError("WAITING")
    defn = RITUALS.get(inst.ritual_key)
    if defn is None:
        raise ValueError("NO_RITUAL")
    pmap = await _participant_map(session, inst)
    if inst.host_character_id != char.id and not any(p.character_id == char.id for p in pmap.values()):
        raise ValueError("NOT_HOST")
    await _auto_advance(session, char, inst, defn, gs)
    if inst.state in ("completed", "degraded"):
        return {"ritual": _payload(inst, list(pmap.values())), "narrative": "", "block": {"body": []}}
    idx = int(inst.step_index or 0)
    steps = defn["steps"]
    if idx >= len(steps):
        raise ValueError("DONE")
    expected = steps[idx]
    if step_id and step_id != expected["id"]:
        raise ValueError("OUT_OF_ORDER")
    role = expected.get("actor") or "host"
    p = pmap.get(role)
    if p is None or p.character_id != char.id:
        raise ValueError("NOT_ACTOR")
    if p.state == "invited":
        raise ValueError("WAITING")
    if p.state == "declined":
        raise ValueError("DECLINED")
    text = await _execute_step(session, char, inst, defn, expected, gs)
    await _auto_advance(session, char, inst, defn, gs)
    pmap = await _participant_map(session, inst)
    return {
        "ritual": _payload(inst, list(pmap.values())),
        "narrative": text,
        "block": {"body": [{"text": text, "style": "chronicle"}]},
    }


async def respond(session: AsyncSession, char: models.Character, *, ritual_id: str, accept: bool, gs: int) -> Dict[str, Any]:
    inst = await session.get(models.RitualInstance, ritual_id)
    if inst is None or inst.state in ("completed", "degraded", "cancelled"):
        raise ValueError("NO_RITUAL")
    p = (await session.execute(
        select(models.RitualParticipant).where(
            models.RitualParticipant.ritual_id == ritual_id,
            models.RitualParticipant.character_id == char.id,
            models.RitualParticipant.state == "invited",
        )
    )).scalars().first()
    if p is None:
        raise ValueError("NOT_INVITED")
    p.responded_game_seconds = int(gs)
    if not accept:
        p.state = "declined"
        if p.required:
            inst.state = "cancelled"
            session.add(models.Event(id=new_id("ev"), character_id=char.id, type="ritual.declined",
                                     payload={"ritualId": inst.id, "role": p.role}, game_seconds=int(gs)))
        await session.flush()
        return {"accepted": False, "ritual": _payload(inst, list((await _participant_map(session, inst)).values()))}
    p.state = "accepted"
    waiting = await _waiting(session, inst)
    if not waiting:
        inst.state = "in_progress"
        defn = RITUALS.get(inst.ritual_key)
        if defn:
            await _auto_advance(session, char, inst, defn, gs)
    await session.flush()
    return {"accepted": True, "ritual": _payload(inst, list((await _participant_map(session, inst)).values()))}


async def _bind_marriage(session: AsyncSession, host: models.Character, inst: models.RitualInstance, gs: int) -> None:
    partner_id = (inst.meta or {}).get("partnerId")
    if not partner_id:
        return
    partner = await session.get(models.Character, partner_id)
    if partner is None or partner.life_state != "alive":
        return
    host.spouse_character_id = partner.id
    partner.spouse_character_id = host.id
    host_identity = await session.get(models.Identity, host.identity_id)
    partner_identity = await session.get(models.Identity, partner.identity_id)
    if host_identity is not None and partner_identity is not None:
        groom, bride = (host, partner) if host_identity.gender == "male" else (partner, host)
        groom_identity = await session.get(models.Identity, groom.identity_id)
        if bride.household_id:
            # 妇从夫居：只移动新娘，保留旧户与族谱记录
            if groom.household_id:
                bride.household_id = groom.household_id
            if groom.family_id:
                bride.family_id = groom.family_id
            if groom.zong_id:
                bride.zong_id = groom.zong_id
        for a, b in ((host.id, partner.id), (partner.id, host.id)):
            existing = (await session.execute(
                select(models.Relation).where(
                    models.Relation.from_character_id == a,
                    models.Relation.to_character_id == b,
                )
            )).scalar_one_or_none()
            if existing is None:
                session.add(models.Relation(
                    id=new_id("rl"), from_character_id=a, to_character_id=b,
                    stage="spouse", strength=0.6, trust=0.6, obligation=0.5,
                    last_contact_gs=int(gs), history=["六礼成婚"],
                ))
            else:
                existing.stage = "spouse"
                existing.strength = max(float(existing.strength or 0), 0.6)
                existing.trust = max(float(existing.trust or 0), 0.6)
                existing.last_contact_gs = int(gs)
    session.add(models.Event(
        id=new_id("ev"), character_id=host.id, type="family.six_rites_married",
        payload={"groom": host.id if (host_identity and host_identity.gender == "male") else partner.id,
                 "bride": partner.id if (host_identity and host_identity.gender == "male") else host.id},
        game_seconds=int(gs),
    ))


async def _complete(session: AsyncSession, host: models.Character, inst: models.RitualInstance, defn: Dict[str, Any], gs: int) -> None:
    late = bool((inst.meta or {}).get("late") or (inst.meta or {}).get("missingItems"))
    inst.state = "degraded" if late else "completed"
    inst.completed_game_seconds = int(gs)
    effects = dict(defn.get("effects") or {})
    if late:
        for k in list(effects.keys()):
            if isinstance(effects[k], (int, float)) and k not in ("health",):
                effects[k] = max(1, int(effects[k] // 2)) if effects[k] > 0 else effects[k]
    subject = await session.get(models.Character, inst.subject_character_id)
    target = subject or host
    attrs = dict(target.attributes or {})
    for k in ("health", "intelligence", "insight"):
        if k in effects:
            attrs[k] = int(attrs.get(k, 50) + int(effects[k]))
    titles = list(attrs.get("titles") or [])
    if effects.get("title") and effects["title"] not in titles:
        titles.append(effects["title"])
    attrs["titles"] = titles
    target.attributes = attrs
    try:
        await society.add_reputation(
            session, host,
            local=int(effects.get("reputation_local") or 0),
            clan=int(effects.get("reputation_clan") or 0),
        )
    except Exception:
        pass
    if effects.get("relationship_spouse") and host.spouse_character_id:
        spouse = await session.get(models.Character, host.spouse_character_id)
        if spouse is not None:
            for a, b in ((host.id, spouse.id), (spouse.id, host.id)):
                rel = (await session.execute(
                    select(models.Relation).where(
                        models.Relation.from_character_id == a,
                        models.Relation.to_character_id == b,
                    )
                )).scalar_one_or_none()
                if rel is not None:
                    rel.strength = min(1.0, float(rel.strength or 0) + 0.05)
                    rel.trust = min(1.0, float(rel.trust or 0) + 0.05)
    if inst.ritual_key == "marriage.six_rites":
        await _bind_marriage(session, host, inst, gs)
    await _record(session, host, inst, defn, gs, started=False)
    session.add(models.Event(
        id=new_id("ev"), character_id=host.id, type="ritual.completed",
        payload={"ritualId": inst.id, "key": inst.ritual_key, "state": inst.state, "late": late},
        game_seconds=int(gs),
    ))


async def _record(session: AsyncSession, char: models.Character, inst: models.RitualInstance, defn: Dict[str, Any], gs: int, *, started: bool) -> None:
    try:
        from . import causality
        await causality.record_major(
            session, char, source_kind="ritual", source_id=inst.id,
            code="ritual.start" if started else "ritual.completed",
            domain="family",
            zh="你开始行{}。".format(defn["title_zh"]) if started else "你行完了{}；礼数留在族谱与里中人的记忆里。".format(defn["title_zh"]),
            en="You begin the {} rite.".format(defn["title_en"]) if started else "You completed the {} rite.".format(defn["title_en"]),
            severity=0.35 if started else 0.7,
            due_in_days=None if started else 3,
            effects={"memory": "你行过{}。".format(defn["title_zh"])},
            game_seconds=gs,
        )
    except Exception:
        pass
