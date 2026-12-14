"""动作的确定性后果：先结算事实，再让叙事承接事实。

原则：
- 每个动作只做它能做的事；不能凭空成功，也不能与场景无关；
- 结算结果作为「刚性事实」进入 prompt，模型不得写出相反/无关的结果；
- 所有变化写入 Event，前端展示「此行动结果」。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society
from .repositories import new_id

GS_YEAR = 31_556_952
GS_DAY = 86_400


def _eff(kind: str, label: str, delta: Any = None, target: str = "") -> Dict[str, Any]:
    return {"kind": kind, "label": label, "delta": delta, "target": target}


async def _present_kin(session: AsyncSession, char: models.Character, target_name: str = "") -> List[models.Character]:
    if not char.household_id:
        return []
    household = await session.get(models.Household, char.household_id)
    if household is None or household.location_id != char.location_id:
        return []
    rows = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.household_id == char.household_id)
                .where(models.Character.id != char.id)
                .where(models.Character.life_state == "alive")
                .limit(4)
            )
        )
        .scalars()
        .all()
    )
    # 同地点的真实玩家也可被自然语言点名（搭话/寒暄/帮助）
    others = list(
        (
            await session.execute(
                select(models.Character)
                .where(models.Character.location_id == char.location_id)
                .where(models.Character.id != char.id)
                .where(models.Character.life_state == "alive")
                .where(models.Character.is_npc.is_(False))
                .limit(6)
            )
        )
        .scalars()
        .all()
    )
    rows = list(dict((c.id, c) for c in (rows + others)).values())
    if target_name:
        named = [c for c in rows if c.name == target_name]
        # 玩家点了具体对象，就不得临时换成别人；找不到就明确“不在眼前”。
        return named
    return rows


async def _add_item(session: AsyncSession, char: models.Character, name_zh: str, name_en: str, kind: str, story: str, era_tag: str = "pre_qin") -> models.Item:
    item = models.Item(
        id=new_id("it"), character_id=char.id, name_zh=name_zh, name_en=name_en,
        kind=kind, qty=1, era_tag=era_tag, source="action",
        provenance="自己劳作所得", story=story, condition=1.0,
    )
    session.add(item)
    return item


async def apply(session: AsyncSession, char: models.Character, action: Dict[str, Any], game_seconds: int, locale: str = "zh", target_name: str = "") -> Dict[str, Any]:
    aid = str(action.get("id") or "")
    label = str(action.get("label") or aid)
    effects: List[Dict[str, Any]] = []
    used_target_name = ""
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    identity = await session.get(models.Identity, char.identity_id)
    era_tag = "pre_qin"
    try:
        from jiazu_kernel.calendar import era_tag_of

        era_tag = era_tag_of(int(game_seconds))
    except Exception:
        era_tag = "pre_qin"

    if aid == "farm":
        result = await society.work_land(session, char, game_seconds)
        if result.get("ok"):
            effects.append(_eff("grain", "得粟{:.2f}斗".format(float(result.get("gainDou") or 0)), float(result.get("gainDou") or 0)))
            if float(result.get("rentDou") or 0) > 0:
                effects.append(_eff("rent", "交佃租{:.2f}斗".format(float(result.get("rentDou") or 0)), -float(result.get("rentDou") or 0)))
        else:
            reason = {"WINTER": "冬日田土封冻，无法下田。", "ALREADY": "今日已下过田，农事不能一日反复。"}.get(str(result.get("reason")), "田里暂时做不成事。")
            effects.append(_eff("blocked", reason))
    elif aid == "fetch_water":
        effects.append(_eff("water", "挑回一担水，缸里满了些。"))
    elif aid == "cut_wood":
        await _add_item(session, char, "柴一捆", "a bundle of firewood", "tool", "你自己从坡上砍回来的柴，带着树皮的涩味。", era_tag=era_tag)
        effects.append(_eff("item", "得柴一捆"))
    elif aid == "cook":
        if household is not None and float(household.grain_dou or 0) >= 1.0:
            household.grain_dou = round(float(household.grain_dou or 0) - 1.0, 2)
            attrs = dict(char.attributes or {})
            attrs["satiety"] = min(100.0, float(attrs.get("satiety") or 50.0) + 25.0)
            char.attributes = attrs
            effects.append(_eff("grain", "耗粟1斗，做成一顿饭", -1.0))
            effects.append(_eff("satiety", "腹中暖了", 25))
        else:
            effects.append(_eff("blocked", "家中存粮不足一斗，做不成饭。"))
    elif aid == "mend":
        cloth = (await session.execute(select(models.Item).where(models.Item.character_id == char.id, models.Item.kind == "cloth").limit(1))).scalar_one_or_none()
        if cloth is not None:
            cloth.condition = round(min(1.0, float(cloth.condition or 1.0) + 0.12), 2)
            effects.append(_eff("item", "{}被补过，品相好些了".format(cloth.name_zh)))
        else:
            effects.append(_eff("blocked", "身边没有可补的衣物。"))
    elif aid in ("read", "practice"):
        attrs = dict(char.attributes or {})
        key = "study" if aid == "read" else "writing"
        attrs[key] = float(attrs.get(key) or 0.0) + 1.0
        char.attributes = attrs
        effects.append(_eff("study", "{}进益一分".format("读书" if aid == "read" else "习字")))
    elif aid == "market_go":
        # 丰里没有常设市；去镐京。其余城邑就地入市，不凭空瞬移。
        if char.location_id == "li_feng":
            char.location_id = "hao_jing"
            effects.append(_eff("move", "走到镐京市集", target="hao_jing"))
        elif char.location_id in ("hao_jing", "luo_yi", "qi_yingqiu", "lu_qufu", "jin_tang"):
            effects.append(_eff("observe", "你入了本地市集，人声与货摊都在眼前。"))
        else:
            effects.append(_eff("observe", "此地没有常设市集；只有零星的以物易物。"))
    elif aid == "enter":
        if household is not None and char.location_id != household.location_id:
            char.location_id = household.location_id
            effects.append(_eff("move", "进了自家门", target=household.location_id))
        else:
            effects.append(_eff("observe", "你进了门，屋里的光线暗了一截。"))
    elif aid == "ritual_ancestors":
        if household is not None and float(household.wealth_bei or 0) >= 1.0:
            household.wealth_bei = round(float(household.wealth_bei or 0) - 1.0, 2)
            await society.add_reputation(session, char, clan=1, honor=2)
            effects.append(_eff("wealth", "备了祭品，耗贝1", -1.0))
            effects.append(_eff("reputation", "族望与德行各进一分", 1))
            await _add_memory(session, char, "你祭了祖先，屋里都是艾草和土腥气。", game_seconds)
        else:
            effects.append(_eff("blocked", "家中拿不出祭品，只能空手拜一拜。"))
    elif aid == "ritual_elder":
        await society.add_reputation(session, char, local=1, honor=1)
        effects.append(_eff("reputation", "乡评与德行各进一分", 1))
    elif aid == "matchmaker":
        await society.add_reputation(session, char, clan=1)
        effects.append(_eff("reputation", "族中记下你请媒的礼数", 1))
        effects.append(_eff("observe", "媒人应了，说会去探对方口风；成不成还两说。"))
    elif aid in ("help",):
        kin = await _present_kin(session, char, target_name)
        if kin:
            target = kin[0]
            used_target_name = target.name
            await _bump_relation(session, char, target, strength=0.03, trust=0.02)
            effects.append(_eff("relation", "搭了{}一把".format(target.name), target=target.id))
        else:
            used_target_name = ""
            if target_name:
                effects.append(_eff("blocked", "{}不在此处，搭不上手。".format(target_name)))
            else:
                effects.append(_eff("observe", "四下没有可搭手的人。"))
    elif aid in ("greet", "salute", "consult", "comfort", "ask"):
        kin = await _present_kin(session, char, target_name)
        if kin:
            target = kin[0]
            used_target_name = target.name
            await _bump_relation(session, char, target, strength=0.01, trust=0.01)
            effects.append(_eff("relation", "与{}说了几句话".format(target.name), target=target.id))
        else:
            used_target_name = ""
            if target_name:
                effects.append(_eff("blocked", "{}不在此处，话没有递到。".format(target_name)))
            else:
                effects.append(_eff("observe", "话出口，只有风声应你。"))
    elif aid in ("look", "look_closer", "listen", "smell", "watch_sky"):
        from . import environment, locations as loc_mod, market
        place = loc_mod.location_label(char.location_id, locale)
        weather = environment.weather_of(game_seconds, char.location_id, locale)
        effects.append(_eff("observe", "{}，{}，{}。".format(place, weather, market.harvest_label(game_seconds))))
    elif aid == "walk":
        effects.append(_eff("observe", "你沿着土路走了一段，仍在这一带。"))
    elif aid in ("sit", "rest"):
        attrs = dict(char.attributes or {})
        attrs["fatigue"] = max(0.0, float(attrs.get("fatigue") or 0.0) - 8.0)
        char.attributes = attrs
        effects.append(_eff("fatigue", "歇了一会儿，身上松了些", -8))
    elif aid == "play":
        effects.append(_eff("observe", "你玩了一阵，泥沾在手上。"))
    elif aid in ("sleep", "wait", "wait_dawn", "wait_dusk"):
        effects.append(_eff("time", "时辰过去了。"))
    else:
        effects.append(_eff("observe", "你做了这件事，四周没有大的变化。"))

    if not effects:
        effects.append(_eff("observe", "此身做了这件事。"))
    # 时间本身是可感知的事实
    effects.insert(0, _eff("time", "耗时{}个时辰".format(round(float(action.get("timeCost") or 0) / 3600, 1))))
    if locale == "en":
        for e in effects:
            e["label"] = _en_effect(e)
    payload = {"actionId": aid, "actionLabel": label, "effects": effects, "targetName": used_target_name}
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="action.effect", payload=payload, game_seconds=int(game_seconds)))
    consequence = None
    try:
        from . import causality

        consequence = await causality.record_action(
            session, char,
            {"actionId": aid, "actionLabel": label, "effects": effects, "targetName": used_target_name},
            int(game_seconds),
        )
        payload["consequenceId"] = consequence.get("consequenceId")
        session.add(models.Event(
            id=new_id("ev"), character_id=char.id, type="life.causal",
            payload={"kind": "action", "consequence": consequence, "actionId": aid},
            game_seconds=int(game_seconds),
        ))
    except Exception:
        consequence = None
    return {
        "actionId": aid, "actionLabel": label, "effects": effects,
        "locationId": char.location_id,
        "targetName": used_target_name,
        "requestedTargetName": target_name,
        "consequence": consequence,
    }


async def _add_memory(session: AsyncSession, char: models.Character, summary: str, gs: int) -> None:
    from .repositories import CharacterRepo
    await CharacterRepo(session).add_memory(character_id=char.id, soul_id=char.soul_id, summary=summary, kind="this_life", game_seconds=int(gs), clarity=0.9)


async def _bump_relation(session: AsyncSession, char: models.Character, target: models.Character, strength: float = 0.0, trust: float = 0.0) -> None:
    row = (
        await session.execute(
            select(models.Relation).where(
                models.Relation.from_character_id == char.id,
                models.Relation.to_character_id == target.id,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        row = models.Relation(
            id=new_id("rl"), from_character_id=char.id, to_character_id=target.id,
            stage="acquainted", strength=0.0, trust=0.0, enmity=0.0, obligation=0.0, history=[],
        )
        session.add(row)
    row.strength = round(min(1.0, float(row.strength or 0) + strength), 3)
    row.trust = round(min(1.0, float(row.trust or 0) + trust), 3)
    hist = list(row.history or [])
    hist.append({"kind": "action.together", "deltaStrength": strength, "deltaTrust": trust})
    row.history = hist[-40:]


def prompt_block(action_result: Optional[Dict[str, Any]], locale: str = "zh") -> str:
    if not action_result or not action_result.get("effects"):
        return ""
    en = locale == "en"
    effects = action_result["effects"]
    lines = ["[ACTION RESULT — deterministic facts; the scene must reflect these and nothing contradictory]"] if en else ["【此行动结果 · 刚性事实；叙事必须承接，不得写反或写成无关的事】"]
    if en:
        lines.append("Action: %s" % action_result.get("actionLabel", ""))
        for e in effects:
            lines.append("- %s" % e.get("label", ""))
        lines.append("Write the immediate aftermath of exactly this action. If blocked, show the block; do not invent success or grant unrelated gains.")
    else:
        lines.append("行动：%s" % action_result.get("actionLabel", ""))
        for e in effects:
            lines.append("- %s" % e.get("label", ""))
        lines.append("正文必须写这一动作的直接后果：写它发生后的触感、声音、人物反应与状态变化；失败就写失败，不得凭空写成成功，也不得写成与这件事无关的另一件事。")
        lines.append("不要重新选择动作，不要替玩家做第二个决定；这一场只承接刚结算的这一个动作。")
    return "\n".join(lines)


def _en_effect(e: Dict[str, Any]) -> str:
    kind = str(e.get("kind") or "")
    labels = {
        "time": "Time passes",
        "grain": "Grain in store changes",
        "item": "Something in the bag changes",
        "relation": "A tie shifts",
        "reputation": "Standing shifts",
        "fatigue": "The body tires or rests",
        "satiety": "Hunger changes",
        "wealth": "Household wealth changes",
        "move": "You move to another place",
        "blocked": "The action cannot be completed",
        "water": "Water is drawn",
        "study": "Study advances",
        "observe": "You take in the scene",
    }
    return labels.get(kind, "The action has a consequence")


async def record_free(
    session: AsyncSession,
    char: models.Character,
    text: str,
    game_seconds: int,
    *,
    kind: str = "free",
    label: str = "",
    action_label: str = "",
) -> Dict[str, Any]:
    """没有命中动作盘的指令也必须留下后果，不能“说了一句什么都没发生”。"""
    effects = [
        {"kind": "time", "label": "此身的这一刻过去了", "delta": None, "target": ""},
        {"kind": kind, "label": label or "你把这句话落在此处；周围的人听见了。", "delta": None, "target": ""},
    ]
    label_text = action_label or "自由行止"
    payload = {"actionId": kind, "actionLabel": label_text, "text": str(text)[:200], "effects": effects}
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="action.effect", payload=payload, game_seconds=int(game_seconds)))
    try:
        from . import causality

        consequence = await causality.record(
            session, char,
            source_kind="action",
            source_id=kind,
            code="action.{}".format(kind),
            domain="inner" if kind in ("continue", "blocked", "free") else "life",
            summary_zh="你{}。{}".format(label_text, str(text)[:120]),
            summary_en="You {}. {}".format(label_text, str(text)[:120]),
            severity=0.08,
            effects={"memory": str(text)[:180]},
            game_seconds=int(game_seconds),
            meta={"kind": kind, "actionLabel": label_text},
        )
        payload["consequenceId"] = consequence.get("consequenceId")
    except Exception:
        consequence = None
    await session.flush()
    out = {"actionId": kind, "actionLabel": label_text, "effects": effects, "locationId": char.location_id}
    if consequence:
        out["consequence"] = consequence
    return out


async def record_continue(session: AsyncSession, char: models.Character, text: str, game_seconds: int) -> Dict[str, Any]:
    effects = [
        {"kind": "continue", "label": "这一瞬没有停住，接着往下走。", "delta": None, "target": ""},
    ]
    payload = {"actionId": "continue", "actionLabel": "继续", "text": str(text)[:200], "effects": effects}
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="action.effect", payload=payload, game_seconds=int(game_seconds)))
    try:
        from . import causality

        consequence = await causality.record(
            session, char, source_kind="action", source_id="continue", code="action.continue",
            domain="inner", summary_zh="这一瞬没有停住，接着往下走。",
            summary_en="The moment continues.", severity=0.04,
            effects={}, game_seconds=int(game_seconds), meta={"kind": "continue"},
        )
        payload["consequenceId"] = consequence.get("consequenceId")
    except Exception:
        consequence = None
    await session.flush()
    out = {"actionId": "continue", "actionLabel": "继续", "effects": effects, "locationId": char.location_id}
    if consequence:
        out["consequence"] = consequence
    return out


def _action_keywords(action_id: str) -> tuple:
    return {
        "farm": ("田", "粟", "农", "锄", "种"),
        "fetch_water": ("水", "井", "担"),
        "cut_wood": ("柴", "斧", "树"),
        "cook": ("饭", "粥", "灶", "锅", "食"),
        "mend": ("补", "缝", "衣"),
        "read": ("书", "简", "读"),
        "practice": ("字", "写", "习"),
        "market_go": ("市", "集", "摊", "买", "卖"),
        "salute": ("请安", "见礼", "行礼", "问安"),
        "greet": ("打招呼", "寒暄", "问候"),
        "enter": ("门", "屋"),
        "help": ("帮", "手"),
        "rest": ("歇", "坐", "息"),
        "sleep": ("睡", "梦"),
        "continue": ("继续", "接着"),
        "blocked": ("不", "不能", "做不成", "未能"),
        "free": ("话", "口", "心"),
    }.get(action_id, ())


def narration_line(action_result: Dict[str, Any], locale: str = "zh") -> str:
    """给动作一个不可被模型忽略的确定性开场句。"""
    aid = str(action_result.get("actionId") or "")
    target = str(action_result.get("targetName") or "")
    if locale == "en":
        if aid == "salute":
            return "You pay your respects to %s." % (target or "the elder present")
        if aid == "greet":
            return "You greet %s." % (target or "those present")
        if aid == "approach":
            return "You turn to %s and speak." % (target or "the other person")
        if aid == "farm":
            return "You go down to the field and work a turn."
        if aid == "fetch_water":
            return "You go to the well and carry back two buckets of water."
        if aid == "cut_wood":
            return "You go up the slope and cut a bundle of firewood."
        if aid == "cook":
            return "You go to the hearth and cook a meal."
        if aid == "mend":
            return "You sit down and mend your clothes."
        if aid == "read":
            return "You open the bamboo slips and read for a while."
        if aid == "practice":
            return "You take up the brush and practise writing."
        if aid == "market_go":
            return "You head for the market."
        if aid == "enter":
            return "You push the door open and step inside."
        if aid == "help":
            return "You lend %s a hand." % (target or "the person nearby")
        if aid in ("ask", "consult", "comfort"):
            return "You turn to %s and %s." % (
                target or "those present",
                action_result.get("actionLabel") or "speak",
            )
        if aid == "rest":
            return "You sit down and rest a while."
        if aid == "sleep":
            return "You lie down and sleep."
        if aid == "walk":
            return "You walk along the road a while."
        if aid == "sit":
            return "You sit down."
        if aid == "play":
            return "You play for a while."
        if aid == "visit":
            return "You go to pay a visit."
        if aid in ("look", "look_closer"):
            return "You look around."
        if aid == "listen":
            return "You listen."
        if aid == "smell":
            return "You take in the smell of the place."
        if aid == "watch_sky":
            return "You watch the sky."
        if aid == "blocked":
            return "You try, but cannot do it now."
        return "You carry out the action: %s." % (action_result.get("actionLabel") or "")
    if aid == "salute":
        return "你向{}请安，垂手行了一礼。".format(target or "在场的长辈")
    if aid == "greet":
        return "你向{}打了招呼。".format(target or "在场的人")
    if aid == "approach":
        return "你向{}开口搭话。".format(target or "对方")
    if aid == "farm":
        return "你下田做了一轮农活。"
    if aid == "fetch_water":
        return "你去井边挑了一担水。"
    if aid == "cut_wood":
        return "你上山砍了一捆柴。"
    if aid == "cook":
        return "你到灶前做了一顿饭。"
    if aid == "mend":
        return "你坐下来缝补衣物。"
    if aid == "read":
        return "你翻开书简读了一阵。"
    if aid == "practice":
        return "你提笔习字。"
    if aid == "market_go":
        return "你往市集走去。"
    if aid == "enter":
        return "你推门进屋。"
    if aid == "help":
        return "你伸手搭了{}一把。".format(target or "身边的人")
    if aid in ("ask", "consult", "comfort"):
        return "你面向{}，{}。".format(target or "在场的人", action_result.get("actionLabel") or "开了口")
    if aid == "rest":
        return "你坐下歇了一会儿。"
    if aid == "sleep":
        return "你躺下睡了。"
    if aid == "blocked":
        return "你想这样做，但此刻做不成。"
    return "你{}。".format(action_result.get("actionLabel") or "做了这件事")


def ensure_action_presence(blocks: List[Dict[str, Any]], action_result: Optional[Dict[str, Any]], locale: str = "zh") -> List[Dict[str, Any]]:
    """若正文完全没写刚结算的动作，补一个确定性开场；模型不能把动作吞掉。"""
    if not blocks or not action_result:
        return blocks
    aid = str(action_result.get("actionId") or "")
    if aid in ("continue", "free"):
        return blocks
    body = []
    for b in blocks:
        for p in b.get("body") or []:
            if isinstance(p, dict):
                body.append(str(p.get("text") or ""))
        for d in b.get("dialogue") or []:
            if isinstance(d, dict):
                body.append(str(d.get("text") or ""))
    text = "".join(body)
    label = str(action_result.get("actionLabel") or "")
    target = str(action_result.get("targetName") or "")
    # 只认动作标签；不拿“粟”“田”“水”这类名词误判为动作已发生。
    mentioned = bool(label and label in text)
    target_mentioned = bool(target and target in text)
    if mentioned and (not target or target_mentioned):
        return blocks
    first = blocks[0]
    first.setdefault("body", [])
    if target and not target_mentioned:
        # 选定对象绝不能被模型换成别人或写丢；先把对象和动作钉在开场。
        line = narration_line(action_result, locale)
        if target not in line:
            line = ("You turn to %s. %s" % (target, line)) if locale == "en" else "你转向{}。{}".format(target, line)
        first["body"].insert(0, {"text": line, "style": "body"})
    elif not mentioned:
        line = narration_line(action_result, locale)
        first["body"].insert(0, {"text": line, "style": "body"})
    # 若首段完全没有动作词，在补句后再加一句“由此及彼”的硬过渡，避免下一段直接跳到无关家务。
    if not mentioned and aid not in ("look", "listen", "smell", "watch_sky", "wait", "rest", "sleep"):
        transitions = {
            "salute": "这一礼行过，你才抬眼看向屋里的人。",
            "greet": "这一声招呼落下，屋里的话头便接上了。",
            "farm": "田里的活计做开，手上的泥与腰背的酸都提醒你：这一日已落在土里。",
            "market_go": "市声涌上来，摊上的价钱与旁人的手都进了你的眼。",
            "cook": "灶火升起来，锅里的气味先于话头进了屋。",
            "read": "简上的字一行行过去，屋里的声音渐渐远了。",
            "practice": "笔尖落在简上，手腕的酸比字先成形。",
        } if locale != "en" else {
            "salute": "With the greeting done, you look up at the people in the room.",
            "greet": "The greeting lands, and talk in the room picks up again.",
            "farm": "The work opens up; the mud on your hands and the ache in your back tell you the day has gone into the soil.",
            "market_go": "The market noise rises; prices and other people's hands fill your eyes.",
            "cook": "The hearth fire catches, and the smell of the pot reaches the room before any words.",
            "read": "The characters on the slips pass line by line, and the sounds of the room drift away.",
            "practice": "The brush touches the slip; the ache in your wrist takes shape before the letters do.",
        }
        transition = transitions.get(aid)
        if transition and transition not in text:
            first["body"].insert(1, {"text": transition, "style": "body"})
    return blocks


def _blocks_text(blocks: List[Dict[str, Any]]) -> str:
    out: List[str] = []
    for b in blocks or []:
        for p in b.get("body") or []:
            if isinstance(p, dict) and p.get("text"):
                out.append(str(p["text"]))
        for d in b.get("dialogue") or []:
            if isinstance(d, dict) and d.get("text"):
                out.append(str(d["text"]))
        inner = b.get("inner")
        if isinstance(inner, str) and inner:
            out.append(inner)
    return "".join(out)


def model_mentions_action(blocks: List[Dict[str, Any]], action: Optional[Dict[str, Any]]) -> bool:
    """模型正文必须真正带上选定对象/动作；只靠后置补句不算。"""
    if not action:
        return True
    aid = str(action.get("actionId") or "")
    if aid in ("continue", "free", "blocked", ""):
        return True
    text = _blocks_text(blocks)
    target = str(action.get("targetName") or "")
    requested = str(action.get("requestedTargetName") or "")
    label = str(action.get("actionLabel") or action.get("label") or "")
    effect_labels = [
        str(e.get("label") or "") for e in (action.get("effects") or [])
        if isinstance(e, dict) and str(e.get("kind") or "") not in ("time",)
    ]
    has_action = bool(label and label in text) or any(x and x in text for x in effect_labels)
    if target:
        # 对象被真正写进正文，就说明模型没有换人；允许描述性 NPC 标签的同义/简称。
        aliases = [str(x) for x in (action.get("targetAliases") or []) if x]
        if target not in aliases:
            aliases.insert(0, target)
        if any(a in text for a in aliases):
            return True
        # NPC 显影没有真名，模型可能只写“货郎/他”；只要动作已写到，后置补句会钉住对象。
        if action.get("descriptiveTarget") and has_action:
            return True
        return False
    if requested:
        if requested in text:
            return False
        return has_action or not (label or effect_labels)
    if label and label in text:
        return True
    if any(x and x in text for x in effect_labels):
        return True
    # 有明确动作/后果却完全没写出来：宁可换成确定性短场景，也不放跑题长文。
    return not bool(label or effect_labels)


def fallback_action_blocks(
    *,
    action: Dict[str, Any],
    locale: str = "zh",
    time_label: str = "",
    place_label: str = "",
    kind: str = "daily",
    hint: str = "",
    fact_pack_hash: str = "",
) -> List[Dict[str, Any]]:
    """动作/对象与模型脱钩时的确定性场景：宁短，不跑题。"""
    en = locale == "en"
    target = str(action.get("targetName") or "")
    label = str(action.get("actionLabel") or action.get("label") or "")
    requested = str(action.get("requestedTargetName") or "")
    effects = [
        str(e.get("label") or "") for e in (action.get("effects") or [])
        if isinstance(e, dict) and e.get("kind") not in ("time",)
    ]
    body: List[str] = []

    def _generic_hint(value: str) -> bool:
        return any(x in value for x in ("真实玩家", "同在此处的人", "Someone here", "Another player", "a passer-by", "A passer-by"))

    if target:
        if en:
            line = "You turn to %s and %s." % (target, (label or "speak"))
        else:
            line = "你转向{}，{}。".format(target, (label or "开口"))
        if hint and not _generic_hint(hint):
            line += (" " if en else "") + hint
        body.append(line)
        if kind == "encounter":
            body.append("对方听见了，转过头来。" if not en else "They hear you and turn toward you.")
    elif requested:
        body.append(("明知道%s不在眼前，你仍试着开了口；话落在地上，没有人接。".format(requested)) if not en else "You know %s is not here, yet you try to speak; the words fall unanswered." % requested)
    else:
        body.append(narration_line(action, "en" if en else "zh"))
    # 只补充与开场不同的结算句，避免“你搭话 / 与X搭上了话”连着重复。
    for e in effects[:3]:
        if not e or e in body:
            continue
        if target and target in e:
            continue
        if en and any("\u4e00" <= ch <= "\u9fff" for ch in e):
            # 英文场景不得再混入中文效果标签
            continue
        if e in "".join(body):
            continue
        body.append(e if e.endswith(("。", ".", "！", "？")) else ("%s。" if not en else "%s.") % e)
    return [
        {
            "chunk_seq": 1,
            "kind": kind,
            "locale": locale,
            "time_label": time_label,
            "place_label": place_label,
            "body": [{"text": t, "style": "body"} for t in body],
            "dialogue": [],
            "inner": None,
            "actions": [],
            "fact_pack_hash": fact_pack_hash,
            "system": ["ACTION_ALIGNMENT_FALLBACK"],
        }
    ]
