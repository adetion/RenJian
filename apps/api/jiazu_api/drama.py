"""千人千面叙事：角色 DNA、命途图、戏剧合同、选择后果、命簿/人情账/世界回声。"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import models, society, stages
from .config import settings
from .llm.client import LlmUnavailable, make_llm_client
from .repositories import CharacterRepo, new_id

DOMAINS = (
    "human_nature", "society", "suspense", "crisis", "romance", "family",
    "friendship", "love", "history", "military", "politics", "culture",
    "legend", "religion",
)

DOMAIN_LABELS = {
    "human_nature": "人性", "society": "世态", "suspense": "悬疑", "crisis": "危难",
    "romance": "奇情", "family": "亲情", "friendship": "友情", "love": "爱情",
    "history": "历史", "military": "军事", "politics": "政治", "culture": "文化",
    "legend": "传说", "religion": "神话宗教",
}

SECRETS = [
    {"id": "mother_wound", "domain": "family", "text": "母亲手腕上的旧伤，和一场没人再提的官司有关。", "known_by": ["母亲"], "danger": 0.5},
    {"id": "father_letter", "domain": "suspense", "text": "父亲床下有一封从未拆开的信，封泥上的姓不是你家的姓。", "known_by": ["父亲"], "danger": 0.6},
    {"id": "birth_omen", "domain": "religion", "text": "你出生那夜，里中的狗一齐朝西叫，接生婆没敢说完那句话。", "known_by": ["接生婆"], "danger": 0.4},
    {"id": "old_debt", "domain": "society", "text": "你家欠着一笔没有写进族谱的旧账，债主每年只来一次。", "known_by": ["父亲", "里正"], "danger": 0.55},
    {"id": "stolen_relic", "domain": "legend", "text": "家中有一件不该属于你们这个阶层的东西，藏在粮囤底下。", "known_by": ["母亲"], "danger": 0.7},
    {"id": "missing_kin", "domain": "suspense", "text": "你有一个从未见过的兄姐，族谱上那一页被裁掉了。", "known_by": ["祖母"], "danger": 0.65},
]

OMENS = [
    "出生那夜，井水忽然浑了。", "接生婆说，这孩子来得不是时候。",
    "院里的老槐树那年没有发芽。", "有一只白鸟落在屋顶，很久没有走。",
    "母亲说，你生下来时没有哭。", "那年的雪下得比往年都早。",
]

FIRST_IMPRESSIONS = [
    "这屋子比你想的窄，也比你想的暖。", "你听见的第一句话，是有人压低声音说“别声张”。",
    "灶火的味道先于母亲的脸到来。", "门槛很高，像一道要跨很多年的坎。",
]

FEARS = ["穷", "被丢下", "像父亲一样窝囊", "无人记得", "病", "战", "说不出口"]

DESIRES = ["被看见", "活下去", "弄清一个旧秘密", "让家里过上好日子", "离开这里", "守住一个人", "学一门手艺"]

DEFAULTS = {
    "family": [
        {"question": "{thread}", "stakes": "{stakes}", "hook": "这件事不会等到明天。",
         "choices": [
             {"id": "protect", "label": "先护住家里人", "hint": "可能失去：钱、机会", "effects": {"family_trust": 2, "wealth": -1, "thread_step": 1}, "ledger": {"name": "家人", "kind": "favor", "note": "你为家里担了一次"}, "result": "你把家里的事揽了下来。"},
             {"id": "truth", "label": "把话说破", "hint": "可能失去：和气、体面", "effects": {"insight": 1, "family_trust": -1, "thread_step": 2}, "result": "你把那层纸捅破了，屋里一时没人说话。"},
             {"id": "delay", "label": "先拖一拖", "hint": "可能失去：时间、信任", "effects": {"thread_step": 1, "family_trust": -1}, "result": "你说再等等，事情却不会真的等。"},
         ]},
    ],
    "society": [
        {"question": "{thread}", "stakes": "{stakes}", "hook": "里中的人都在看你怎么做。",
         "choices": [
             {"id": "pay", "label": "按规矩来", "hint": "可能失去：贝、时间", "effects": {"wealth": -2, "local": 2, "thread_step": 2}, "result": "你把该给的给了，里正点了点头。"},
             {"id": "bargain", "label": "讨价还价", "hint": "可能失去：面子，也可能省下", "effects": {"wealth": 1, "local": -1, "thread_step": 1}, "result": "你把数目往下压了一点，旁人的眼神变了。"},
             {"id": "refuse", "label": "当场拒绝", "hint": "可能失去：乡评", "effects": {"local": -2, "honor": 1, "thread_step": 1}, "result": "你说了不，门口安静了一瞬。"},
         ]},
    ],
    "suspense": [
        {"question": "{thread}", "stakes": "{stakes}", "hook": "线索就在眼前，但你不能同时问两个人。",
         "choices": [
             {"id": "follow", "label": "跟下去", "hint": "可能失去：安全、时间", "effects": {"insight": 2, "health": -1, "thread_step": 2}, "result": "你跟着那条线走下去，越走越偏。"},
             {"id": "ask", "label": "直接问当事人", "hint": "可能失去：对方的信任", "effects": {"insight": 1, "family_trust": -1, "thread_step": 1}, "result": "你问出口，对方的脸色先变了。"},
             {"id": "hide", "label": "先藏起来", "hint": "可能失去：先机", "effects": {"thread_step": 1}, "result": "你把知道的事压在心里，等一个更稳的时机。"},
         ]},
    ],
    "crisis": [
        {"question": "{thread}", "stakes": "{stakes}", "hook": "天时不等你。",
         "choices": [
             {"id": "save", "label": "先救人", "hint": "可能失去：粮、钱", "effects": {"health": -1, "family_trust": 2, "local": 2, "thread_step": 2}, "result": "你先顾了人，别的东西只能往后放。"},
             {"id": "store", "label": "先保家底", "hint": "可能失去：人心", "effects": {"wealth": 2, "local": -1, "thread_step": 1}, "result": "你把能留的留住了，门外的人没有再来。"},
             {"id": "call", "label": "去求族里", "hint": "可能失去：人情", "effects": {"local": 1, "thread_step": 1, "ledger": {"name": "族老", "kind": "debt", "note": "你为救灾求了族里"}}, "result": "你去敲了族老的门，门开得很慢。"},
         ]},
    ],
    "romance": [
        {"question": "{thread}", "stakes": "{stakes}", "hook": "有些话，说出口就收不回。",
         "choices": [
             {"id": "speak", "label": "把心意说出口", "hint": "可能失去：体面、旧关系", "effects": {"insight": 1, "local": -1, "thread_step": 2}, "result": "你把话说出口，风从门缝里进来，谁都没有先动。"},
             {"id": "wait", "label": "再等一等", "hint": "可能失去：时机", "effects": {"thread_step": 1}, "result": "你把话咽回去，决定再等一个更合适的日子。"},
             {"id": "ask_elder", "label": "托长辈去问", "hint": "可能失去：主动", "effects": {"family_trust": 1, "thread_step": 1}, "result": "你把这件事交给了长辈，自己退到门后。"},
         ]},
    ],
    "military": [
        {"question": "{thread}", "stakes": "{stakes}", "hook": "名单上随时会多一个名字。",
         "choices": [
             {"id": "go", "label": "应征", "hint": "可能失去：健康、安稳", "effects": {"honor": 2, "health": -2, "thread_step": 2, "ripple": {"action": "应征从军", "effects": {"local": 1, "price": 0.05}}}, "result": "你把名字报了上去，里门外的风忽然大了。"},
             {"id": "hide", "label": "设法避役", "hint": "可能失去：名望，也可能保住命", "effects": {"local": -1, "health": 1, "thread_step": 1}, "result": "你托人问了避役的门路，夜里没有睡好。"},
             {"id": "substitute", "label": "找人替役", "hint": "可能失去：贝、人情", "effects": {"wealth": -2, "thread_step": 1, "ledger": {"name": "替役的人", "kind": "debt", "note": "你欠他一条命"}}, "result": "你找到一个愿意替你去的人，价码不低。"},
         ]},
    ],
}


def _h(key: str) -> int:
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16)


def _pick(items: List[Any], key: str) -> Any:
    return items[_h(key) % len(items)] if items else None


def _attrs(char: models.Character) -> Dict[str, Any]:
    return dict(char.attributes or {})


def _save_attrs(char: models.Character, attrs: Dict[str, Any]) -> None:
    char.attributes = attrs


async def ensure_lore(session: AsyncSession, char: models.Character, identity: Optional[models.Identity] = None) -> models.CharacterDNA:
    dna = (
        await session.execute(select(models.CharacterDNA).where(models.CharacterDNA.character_id == char.id))
    ).scalar_one_or_none()
    if dna is not None:
        return dna
    key = char.id
    origin = "{}·编户之家".format((identity.home_town if identity is not None else "宗周"))
    secret = dict(_pick(SECRETS, key + ":secret"))
    dna = models.CharacterDNA(
        id=new_id("dna"), character_id=char.id, origin=origin[:120],
        body={"health": 60 + (_h(key + ":h") % 21), "appearance": _pick(["清瘦", "端正", "黝黑", "眉目淡"], key + ":look"), "defect": _pick(["左耳听力弱", "右手旧伤", "夜里看不清", "胃弱"], key + ":defect")},
        temperament={"desire": _pick(DESIRES, key + ":desire"), "fear": _pick(FEARS, key + ":fear"), "shame": _pick(["家里穷", "父亲没本事", "自己是多余的人", "不会说话"], key + ":shame")},
        talents={"medicine": round((_h(key + ":med") % 100) / 100, 2), "speech": round((_h(key + ":sp") % 100) / 100, 2), "craft": round((_h(key + ":cr") % 100) / 100, 2), "insight": round((_h(key + ":in") % 100) / 100, 2)},
        secret=secret, omen=_pick(OMENS, key + ":omen"),
        first_impression=_pick(FIRST_IMPRESSIONS, key + ":first"),
    )
    session.add(dna)
    attrs = _attrs(char)
    attrs["dna"] = {"secret": secret.get("id"), "desire": dna.temperament.get("desire")}
    _save_attrs(char, attrs)
    await ensure_threads(session, char, dna)
    try:
        from . import omens as omen_mod

        await omen_mod.ensure(session, char, dna)
    except Exception:
        pass
    await session.flush()
    return dna


async def ensure_threads(session: AsyncSession, char: models.Character, dna: models.CharacterDNA) -> List[models.DramaThread]:
    existing = list((await session.execute(select(models.DramaThread).where(models.DramaThread.character_id == char.id))).scalars().all())
    if existing:
        return existing
    secret = dict(dna.secret or {})
    kin = list((await session.execute(select(models.Character).where(models.Character.household_id == char.household_id).where(models.Character.id != char.id).limit(3))).scalars().all()) if char.household_id else []
    kin_names = [k.name for k in kin] or ["家里人"]
    threads = [
        models.DramaThread(id=new_id("dt"), character_id=char.id, domain="family", title="家中那笔旧账", stakes="还不上，家里的田会被抵走。", actors=kin_names, clock="七日后", clues=["账上有一笔不该有的利息", "父亲最近总在夜里出门"], outcomes=["卖田", "借新债", "求族老"]),
        models.DramaThread(id=new_id("dt"), character_id=char.id, domain=str(secret.get("domain") or "suspense"), title=str(secret.get("text") or "一件没说出口的旧事")[:60], stakes="一旦揭开，会改变你与家人的关系。", actors=[x for x in [secret.get("known_by")] if x] or ["母亲"], clock="不知何时", clues=["有人在你面前欲言又止"], outcomes=["追问", "压下", "让别人替你说"]),
        models.DramaThread(id=new_id("dt"), character_id=char.id, domain="friendship", title="同里人欠你一句解释", stakes="这段关系可能会断，也可能变成你唯一的退路。", actors=["同里人"], clock="下一次见面", clues=["他看见你时先移开了眼"], outcomes=["问清", "疏远", "替他遮掩"]),
        models.DramaThread(id=new_id("dt"), character_id=char.id, domain="history", title="时代正在往哪边走", stakes="征役、粮价与里中的命运都压在这上面。", actors=["里正", "族老"], clock="这个季节", clues=["里门贴了新告示"], outcomes=["随大势", "避一避", "站出来"]),
        models.DramaThread(id=new_id("dt"), character_id=char.id, domain="religion", title="那件没有人解释的异兆", stakes=str(dna.omen or "有一件事，老人不愿多说。"), actors=["老人", "巫祝"], clock="不知何时", clues=["夜里的梦反复出现", "香火忽然偏向一边"], outcomes=["信", "查", "压下"]),
    ]
    for t in threads:
        session.add(t)
    session.add(models.MotifFingerprint(id=new_id("mf"), character_id=char.id, motifs=[secret.get("id") or "旧事", "家"], recent_domains=[t.domain for t in threads[:2]]))
    session.add(models.LifeVolume(id=new_id("lv"), character_id=char.id, season_id=char.season_id, volume_index=1, theme="第一日：一个不该问的问题", status="open"))
    await session.flush()
    return threads


async def _spawn_thread(session: AsyncSession, char: models.Character) -> models.DramaThread:
    """命途全部了结后，再长出一条新的线，保证不会无戏可演。"""
    dna = (await session.execute(select(models.CharacterDNA).where(models.CharacterDNA.character_id == char.id))).scalar_one_or_none()
    secret = dict(dna.secret or {}) if dna is not None else {}
    key = "{}:{}".format(char.id, session.new)
    domain = DOMAINS[_h(key) % len(DOMAINS)]
    title = {
        "human_nature": "一个不愿承认的念头", "society": "里中又有了新规矩",
        "suspense": str(secret.get("text") or "一件没有下文的旧事")[:60],
        "crisis": "今年收成不好", "romance": "有人托媒来问", "family": "家里又添了一件事",
        "friendship": "同里人忽然疏远", "love": "一句没有说完的话", "history": "征役的名单又贴出来了",
        "military": "边地传来消息", "politics": "族中要选一个人", "culture": "祭礼缺了一样东西",
        "legend": "老槐树下有了新的传闻", "religion": "祖灵托梦",
    }.get(domain, "一件新的事")
    thread = models.DramaThread(id=new_id("dt"), character_id=char.id, domain=domain, title=title,
        stakes="它会改变你与一个人、或一个地方的关系。", actors=["家里人"], clock="这几日",
        clues=["有人在你面前说了一半"], outcomes=["问清", "压下", "让别人替你说"])
    session.add(thread)
    await session.flush()
    return thread


async def current_volume(session: AsyncSession, char: models.Character) -> Optional[models.LifeVolume]:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    vol = (await session.execute(select(models.LifeVolume).where(models.LifeVolume.character_id == char.id).order_by(models.LifeVolume.volume_index.desc()).limit(1))).scalar_one_or_none()
    if vol is None:
        vol = models.LifeVolume(id=new_id("lv"), character_id=char.id, season_id=char.season_id, volume_index=1, theme="第一日：一个不该问的问题", status="open")
        session.add(vol)
        await session.flush()
        return vol
    started = vol.started_at.replace(tzinfo=None) if vol.started_at is not None and vol.started_at.tzinfo is not None else vol.started_at
    # 到期仍保留在玩家眼前，等他把卷末仪式做完再换卷。
    return vol


def volume_due(vol: Optional[models.LifeVolume]) -> bool:
    if vol is None or vol.status != "open" or vol.started_at is None:
        return False
    started = vol.started_at.replace(tzinfo=None) if vol.started_at.tzinfo else vol.started_at
    return (datetime.now(timezone.utc).replace(tzinfo=None) - started).days >= 7


async def close_volume(session: AsyncSession, char: models.Character, choice: str, game_seconds: int = 0) -> Dict[str, Any]:
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    vol = (await session.execute(select(models.LifeVolume).where(models.LifeVolume.character_id == char.id, models.LifeVolume.status == "open").order_by(models.LifeVolume.volume_index.desc()).limit(1))).scalar_one_or_none()
    if vol is None or not volume_due(vol):
        raise ValueError("NOT_DUE")
    boons = {"ancestors": {"honor": 2, "family_trust": 1, "label": "祭祖"}, "clan": {"local": 2, "family_trust": 1, "label": "族会"}, "self": {"insight": 2, "health": 1, "label": "独处"}}
    boon = boons.get(choice) or boons["self"]
    if choice not in boons:
        raise ValueError("BAD_CHOICE")
    attrs = _attrs(char)
    for key in ("insight", "family_trust"):
        if boon.get(key):
            attrs[key] = float(attrs.get(key) or 0) + float(boon[key])
    _save_attrs(char, attrs)
    try:
        await society.add_reputation(session, char, local=int(boon.get("local") or 0), honor=int(boon.get("honor") or 0))
    except Exception:
        pass
    choice_count = len((await session.execute(select(models.ChoiceRecord).where(models.ChoiceRecord.character_id == char.id))).scalars().all())
    vol.status = "closed"
    vol.summary = "卷末{}。此卷共留下 {} 个选择。".format(boon["label"], choice_count)
    vol.ended_at = datetime.now(timezone.utc)
    nxt = models.LifeVolume(id=new_id("lv"), character_id=char.id, season_id=char.season_id, volume_index=int(vol.volume_index or 1) + 1, theme="下一卷：旧事还没有完", status="open")
    session.add(nxt)
    session.add(models.ChronicleEntry(id=new_id("ce"), scope="character", place_id=char.location_id, character_id=char.id, title="卷末·{}".format(char.name), body="{} {}".format(char.name, vol.summary), game_year=int(game_seconds or 0) // 31_556_952))
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="volume.closed", payload={"volume": int(vol.volume_index or 1), "choices": choice_count, "ceremony": choice}, game_seconds=int(game_seconds or 0)))
    await session.flush()
    return {"message": vol.summary, "choice": choice, "nextVolume": nxt.volume_index}


async def _persona_profile(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    try:
        row = (
            await session.execute(select(models.Persona).where(models.Persona.character_id == char.id))
        ).scalar_one_or_none()
        if row is not None:
            return dict(row.profile or {})
        from . import persona as persona_mod

        return dict(persona_mod.build_profile(char, None)[0])
    except Exception:
        return {}


def _card_sig(profile: Optional[Dict[str, Any]]) -> str:
    p = profile or {}
    return "|".join(str(p.get(k) or "") for k in ("value_zh", "desire_zh", "fear_zh"))


def _modulate_effects(effects: Dict[str, Any], profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """同一抉择因人而异：按所重/所愿温和加减效果，不改变抉择本身，也不造成死局。"""
    e = dict(effects or {})
    p = profile or {}
    value = str(p.get("value_zh") or "")
    desire = str(p.get("desire_zh") or "")
    fear = str(p.get("fear_zh") or "")
    if value == "重义":
        e["local"] = float(e.get("local") or 0) + 1
    elif value == "好名":
        e["honor"] = float(e.get("honor") or 0) + 1
    elif value == "恋家" and e.get("family_trust"):
        e["family_trust"] = round(float(e["family_trust"]) * 1.5, 2)
    elif value == "惜财" and e.get("wealth"):
        w = float(e["wealth"])
        e["wealth"] = round(w * 1.5 if w > 0 else w * 0.5, 2)
    elif value == "怕事":
        for k in ("local", "honor"):
            if e.get(k):
                e[k] = float(e[k]) * 0.5
    if desire == "想被人记得" and "honor" in e:
        e["honor"] = float(e.get("honor") or 0) + 1
    if fear == "怕被遗忘":
        e["memory_clarity"] = "high"
    return e


_SAFE_EFFECT_KEYS = ("health", "insight", "family_trust", "wealth", "local", "honor", "thread_step")


def _clamp_effect(key: str, value: Any) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.0
    if key == "thread_step":
        return float(max(1, min(3, int(round(v)))))
    return float(max(-5.0, min(5.0, v)))


def _parse_json_object(text: str) -> Any:
    """从 LLM 输出里尽量抠出一个 JSON 对象；失败返回 None。"""
    t = (text or "").strip()
    if t.startswith("```"):
        t = t.strip("`")
    start = t.find("{")
    end = t.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(t[start:end + 1])
    except Exception:
        return None


def _sanitize_card(card: Any) -> Optional[Dict[str, Any]]:
    """把 LLM 生成的选择卡收敛到安全形状；不合规返回 None（走确定性底座）。"""
    if not isinstance(card, dict):
        return None
    question = str(card.get("question") or "").replace("{", "（").replace("}", "）").strip()
    hook = str(card.get("hook") or "").replace("{", "（").replace("}", "）").strip()
    if not question or not hook:
        return None
    raw_choices = card.get("choices")
    if not isinstance(raw_choices, list) or not (2 <= len(raw_choices) <= 4):
        return None
    choices: List[Dict[str, Any]] = []
    for i, c in enumerate(raw_choices):
        if not isinstance(c, dict):
            continue
        label = str(c.get("label") or "").strip()
        if not label:
            continue
        effects_raw = c.get("effects") if isinstance(c.get("effects"), dict) else {}
        effects: Dict[str, float] = {}
        for k in _SAFE_EFFECT_KEYS:
            if k in effects_raw:
                effects[k] = _clamp_effect(k, effects_raw[k])
        choices.append({
            "id": str(c.get("id") or "c%d" % i).strip()[:24] or ("c%d" % i),
            "label": label[:16],
            "hint": str(c.get("hint") or "")[:40],
            "effects": effects,
            "result": str(c.get("result") or "")[:80],
        })
    if len(choices) < 2:
        return None
    return {"question": question[:80], "stakes": "", "hook": hook[:80], "choices": choices}


def _dilemma_prompt(char: models.Character, thread: models.DramaThread, prof: Dict[str, Any], dynasty: str, cons: List[str]) -> str:
    value = str(prof.get("value_zh") or "")
    desire = str(prof.get("desire_zh") or "")
    fear = str(prof.get("fear_zh") or "")
    domain = DOMAIN_LABELS.get(thread.domain, thread.domain)
    lines = [
        "你是《人间》的历史叙事引擎。为一个具体角色写一个独特的、只有一个选择点的困境。",
        "朝代：%s" % dynasty,
        "角色：%s" % (char.name or "无名氏"),
        "所重：%s；所欲：%s；所惧：%s" % (value or "未定", desire or "未定", fear or "未定"),
        "当前戏线（%s）：%s —— %s" % (domain, thread.title, thread.stakes),
    ]
    if cons:
        lines.append("未尽之事：" + "；".join(cons[:3]))
    lines += [
        "要求：困境必须贴合这个角色的所重/所欲/所惧，而非泛泛而谈；不要出现具体史实名人和编造的年代细节。",
        "只输出 JSON，不要输出其它文字，字段如下：",
        '{"question":"一句话困境问题（≤40字）","hook":"一句钩子（≤60字）","choices":[{"id":"a","label":"选项标签（≤8字）","hint":"可能失去：…（≤16字）","effects":{"insight":1,"thread_step":1},"result":"结果一句话（≤40字）"}]}',
        "effects 只可用这些键（数值在 -5 到 5 之间，thread_step 为 1 到 3）：health, insight, family_trust, wealth, local, honor, thread_step",
        "给出 2 到 4 个选项。",
    ]
    return "\n".join(lines)


async def _generate_dilemma_card(session: AsyncSession, char: models.Character, thread: models.DramaThread, prof: Dict[str, Any], gs: int) -> Optional[Dict[str, Any]]:
    """LLM 生成独有困境；mock/失败一律返回 None 走确定性底座。"""
    if settings.use_mock_llm:
        return None
    try:
        dynasty = str(stages.module_for(int(gs) // 31_556_952).get("dynasty") or "")
    except Exception:
        dynasty = ""
    cons: List[str] = []
    try:
        rows = list(
            (
                await session.execute(
                    select(models.LifeConsequence)
                    .where(models.LifeConsequence.character_id == char.id, models.LifeConsequence.status == "pending")
                    .order_by(models.LifeConsequence.due_game_seconds.asc())
                    .limit(3)
                )
            )
            .scalars()
            .all()
        )
        cons = [str(r.summary_zh or "") for r in rows if r.summary_zh]
    except Exception:
        cons = []
    prompt = _dilemma_prompt(char, thread, prof, dynasty, cons)
    try:
        client = make_llm_client(settings)
        resp = await client.complete(
            [{"role": "system", "content": "你只输出合法 JSON，不输出其它内容。"},
             {"role": "user", "content": prompt}],
            temperature=0.9,
            max_tokens=420,
        )
        text = (resp.text or "").strip()
    except LlmUnavailable:
        return None
    except Exception:
        return None
    return _sanitize_card(_parse_json_object(text))


async def ensure_contract(session: AsyncSession, char: models.Character, gs: int, forbidden: Optional[List[str]] = None) -> Optional[models.SceneContract]:
    # 未成年人不独立承担成人式命途抉择；先由长辈/日常/序卷带着走。
    if float(char.age_gy or 0.0) < 15.0:
        return None
    existing = (
        await session.execute(
            select(models.SceneContract)
            .where(models.SceneContract.character_id == char.id, models.SceneContract.resolved.is_(False))
            .order_by(models.SceneContract.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    threads = list((await session.execute(select(models.DramaThread).where(models.DramaThread.character_id == char.id, models.DramaThread.status == "active"))).scalars().all())
    if not threads:
        dna = await ensure_lore(session, char)
        await ensure_threads(session, char, dna)
        threads = list((await session.execute(select(models.DramaThread).where(models.DramaThread.character_id == char.id, models.DramaThread.status == "active"))).scalars().all())
    if not threads:
        threads = [await _spawn_thread(session, char)]
    fp = (await session.execute(select(models.MotifFingerprint).where(models.MotifFingerprint.character_id == char.id))).scalar_one_or_none()
    recent = list((fp.recent_domains or [])[-2:]) if fp is not None else []
    # 同城自动调度：如果同地其他玩家最近都在某域，本文尽量避开。
    peer_domains = set()
    try:
        peer_rows = list(
            (
                await session.execute(
                    select(models.MotifFingerprint)
                    .join(models.Character, models.Character.id == models.MotifFingerprint.character_id)
                    .where(models.Character.location_id == char.location_id)
                    .where(models.Character.id != char.id)
                    .where(models.Character.is_npc.is_(False))
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        for fp in peer_rows:
            peer_domains.update(str(x) for x in (fp.recent_domains or []))
    except Exception:
        peer_domains = set()
    # 先人遗物优先：让刚领取的旧物尽快进入下一场
    priority = next((t for t in threads if str(t.title or "").startswith("先人遗物") and int(t.step or 0) == 0 and t.domain not in recent), None)
    available = [t for t in threads if t.domain not in recent and t.domain not in peer_domains] or [t for t in threads if t.domain not in recent] or threads
    mainline = next((t for t in threads if str(t.title or "").startswith("主线·") and t.status == "active"), None)
    thread = mainline or priority or available[0]
    from . import drama_content

    prof = await _persona_profile(session, char)
    cards = drama_content.for_domain(thread.domain)
    pool = cards or DEFAULTS.get(thread.domain) or DEFAULTS["family"]
    tpl = (await _generate_dilemma_card(session, char, thread, prof, gs)) or pool[_h(char.id + thread.id + str(gs // 86400) + _card_sig(prof)) % len(pool)]
    choices = []
    for choice in tpl["choices"]:
        choices.append({**choice, "effects": dict(choice.get("effects") or {})})
    contract = models.SceneContract(
        id=new_id("sc"), character_id=char.id, thread_id=thread.id,
        question=str(tpl["question"]).format(thread=thread.title, stakes=thread.stakes)[:240],
        domain=[thread.domain], stakes=thread.stakes[:240], present=[], forbidden=list(forbidden or []),
        choices=choices, hook=str(tpl.get("hook") or "")[:240],
    )
    session.add(contract)
    if fp is not None:
        fp.recent_domains = (recent + [thread.domain])[-6:]
        fp.motifs = (list(fp.motifs or []) + [thread.title[:20]])[-10:]
    await session.flush()
    return contract


async def apply_choice(session: AsyncSession, char: models.Character, contract_id: str, choice_id: str, gs: int) -> Dict[str, Any]:
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    contract = await session.get(models.SceneContract, contract_id)
    if contract is None or contract.character_id != char.id or contract.resolved:
        raise ValueError("CONTRACT_CLOSED")
    choice = next((c for c in (contract.choices or []) if str(c.get("id")) == choice_id), None)
    if choice is None:
        raise ValueError("BAD_CHOICE")
    effects = dict(choice.get("effects") or {})
    prof = await _persona_profile(session, char)
    effects = _modulate_effects(effects, prof)
    attrs = _attrs(char)
    body = dict(attrs.get("body") or {})
    for key in ("health",):
        if effects.get(key):
            body[key] = round(max(1.0, min(100.0, float(body.get(key, 70)) + float(effects[key]))), 1)
    if body:
        attrs["body"] = body
    for key in ("insight", "family_trust"):
        if effects.get(key):
            attrs[key] = float(attrs.get(key) or 0) + float(effects[key])
    _save_attrs(char, attrs)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is not None and effects.get("wealth"):
        household.wealth_bei = round(max(0.0, float(household.wealth_bei or 0) + float(effects["wealth"])), 2)
    try:
        await society.add_reputation(session, char, local=int(effects.get("local") or 0), honor=int(effects.get("honor") or 0))
    except Exception:
        pass
    thread = await session.get(models.DramaThread, contract.thread_id) if contract.thread_id else None
    mainline = thread is not None and str(thread.title or "").startswith("主线·")
    old_step = int(thread.step or 0) if thread is not None else 0
    if thread is not None:
        thread.step = int(thread.step or 0) + int(effects.get("thread_step") or 1)
        if thread.step >= 3:
            thread.status = "resolved"
    if mainline:
        session.add(models.LifeConsequence(
            id=new_id("lc"), character_id=char.id, source_kind="story.choice",
            source_id=contract.id, code="story.choice.{}".format(choice_id),
            domain="drama",
            summary_zh="主线抉择：{}（第{}阶段）".format(str(choice.get("label") or ""), old_step),
            summary_en="Mainline choice: {} (stage {})".format(str(choice.get("label") or ""), old_step),
            severity=0.45 if old_step <= 1 else 0.65, status="pending",
            due_game_seconds=int(gs) + 5 * 86_400,
            effects={"memory": "你选择了「{}」；这件事会留下回声。".format(str(choice.get("label") or "")), "reputation": {"local": 1 if old_step <= 1 else 0}},
        ))
        session.add(models.Event(id=new_id("ev"), character_id=char.id, type="story.choice",
                                 payload={"contractId": contract.id, "choiceId": choice_id, "stage": old_step, "thread": thread.title},
                                 game_seconds=int(gs)))
    if not mainline and (
        effects.get("ledger") or effects.get("promise") or effects.get("ripple")
        or (thread is not None and getattr(thread, "status", "") == "resolved")
    ):
        # 非主线抉择若牵涉人情/承诺/涟漪/了却，也留下可追踪、可回收的专属未了后果。
        tags = []
        if effects.get("ledger"):
            tags.append("欠下人情")
        if effects.get("promise"):
            tags.append("许下承诺")
        if effects.get("ripple"):
            tags.append("波及旁人")
        if thread is not None and getattr(thread, "status", "") == "resolved":
            tags.append("了却心事")
        stake = "、".join(tags) or "余波未了"
        label = str(choice.get("label") or "")
        session.add(models.LifeConsequence(
            id=new_id("lc"), character_id=char.id, source_kind="story.choice",
            source_id=contract.id, code="story.choice.{}".format(choice_id),
            domain=str((contract.domain or ["human_nature"])[0]),
            summary_zh="抉择「{}」之后：{}".format(label, stake),
            summary_en="After the choice '{}': the aftermath lingers.".format(label),
            severity=0.35, status="pending",
            due_game_seconds=int(gs) + 10 * 86_400,
            effects={"memory": "「{}」的余波还在。".format(label)},
        ))
    if effects.get("ledger"):
        led = dict(effects["ledger"])
        session.add(models.RelationshipLedger(id=new_id("rl"), character_id=char.id, counterparty_name=str(led.get("name") or "有人")[:80], direction=str(led.get("direction") or "owed"), kind=str(led.get("kind") or "favor"), note=str(led.get("note") or "")[:240]))
    if effects.get("promise"):
        session.add(models.Promise(id=new_id("pr"), character_id=char.id, text=str(effects["promise"])[:300], thread_id=contract.thread_id))
    if effects.get("ripple"):
        rip = dict(effects["ripple"])
        session.add(models.WorldRipple(id=new_id("wr"), actor_character_id=char.id, place_id=char.location_id, action=str(rip.get("action") or "一件小事")[:120], effects=dict(rip.get("effects") or {})))
        session.add(models.ChronicleEntry(
            id=new_id("ce"), scope="locality", place_id=char.location_id, character_id=char.id,
            title="里中回声", body="{}。{}".format(char.name, str(rip.get("action") or "做了一件事")),
            game_year=int(gs // 31_556_952),
        ))
    session.add(models.ChoiceRecord(id=new_id("cr"), character_id=char.id, contract_id=contract.id, choice_id=choice_id, choice_label=str(choice.get("label") or "")[:80], domain=str((contract.domain or ["human_nature"])[0]), effects=effects))
    contract.resolved = True
    contract.chosen = choice_id
    if thread is not None and getattr(thread, "status", "") == "resolved":
        try:
            from . import honor as honor_mod

            await honor_mod.inscribe(
                session, char, code="drama.resolved", title="了却·" + str(thread.title or "一桩心事"),
                text=str(choice.get("result") or "你做了一个选择，了却一桩心事。"),
                source_kind="drama", source_id=str(contract.id), game_seconds=int(gs),
            )
        except Exception:
            pass
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="drama.choice", payload={"contractId": contract.id, "choiceId": choice_id, "effects": effects}, game_seconds=int(gs)))
    await CharacterRepo(session).add_memory(character_id=char.id, soul_id=char.soul_id, summary=str(choice.get("result") or "你做了一个选择。"), kind="this_life", game_seconds=int(gs), clarity=0.95)
    await session.flush()
    pvalue = str(prof.get("value_zh") or "")
    msg = str(choice.get("result") or "你做了一个选择。")
    if pvalue:
        msg = msg + "（你素来{}，此择合乎本心。）".format(pvalue)
    return {"message": msg, "effects": effects, "hook": contract.hook, "thread": thread.title if thread is not None else ""}


async def public_ripples(session: AsyncSession, char: models.Character, limit: int = 8) -> List[Dict[str, Any]]:
    rows = list((await session.execute(select(models.WorldRipple).where(models.WorldRipple.place_id == char.location_id).order_by(models.WorldRipple.created_at.desc()).limit(limit))).scalars().all())
    return [{"id": r.id, "action": r.action, "visibility": r.visibility, "effects": r.effects, "createdAt": r.created_at.isoformat() if r.created_at else ""} for r in rows]


async def state(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    dna = (await session.execute(select(models.CharacterDNA).where(models.CharacterDNA.character_id == char.id))).scalar_one_or_none()
    threads = list((await session.execute(select(models.DramaThread).where(models.DramaThread.character_id == char.id).order_by(models.DramaThread.created_at))).scalars().all())
    contract = (await session.execute(select(models.SceneContract).where(models.SceneContract.character_id == char.id, models.SceneContract.resolved.is_(False)).order_by(models.SceneContract.created_at.desc()).limit(1))).scalar_one_or_none()
    ledger = list((await session.execute(select(models.RelationshipLedger).where(models.RelationshipLedger.character_id == char.id, models.RelationshipLedger.status == "open").order_by(models.RelationshipLedger.created_at.desc()).limit(8))).scalars().all())
    promises = list((await session.execute(select(models.Promise).where(models.Promise.character_id == char.id, models.Promise.status == "open").order_by(models.Promise.created_at.desc()).limit(5))).scalars().all())
    volume = await current_volume(session, char)
    return {
        "dna": ({"origin": dna.origin, "body": dna.body, "temperament": dna.temperament, "talents": dna.talents, "omen": dna.omen, "firstImpression": dna.first_impression} if dna else None),
        "threads": [{"id": t.id, "domain": t.domain, "domainLabel": DOMAIN_LABELS.get(t.domain, t.domain), "title": t.title, "stakes": t.stakes, "clock": t.clock, "status": t.status, "step": t.step, "clues": t.clues} for t in threads],
        "contract": ({"id": contract.id, "question": contract.question, "stakes": contract.stakes, "choices": contract.choices, "hook": contract.hook, "threadId": contract.thread_id} if contract else None),
        "ledger": [{"id": x.id, "name": x.counterparty_name, "direction": x.direction, "kind": x.kind, "amount": x.amount, "note": x.note, "status": x.status} for x in ledger],
        "promises": [{"id": x.id, "text": x.text, "status": x.status} for x in promises],
        "ripples": await public_ripples(session, char),
        "volume": ({"index": volume.volume_index, "theme": volume.theme, "summary": volume.summary, "status": volume.status, "ceremonyDue": volume_due(volume), "day": min(7, int((datetime.now(timezone.utc).replace(tzinfo=None) - (volume.started_at.replace(tzinfo=None) if volume.started_at and volume.started_at.tzinfo else volume.started_at)).days) + 1) if volume.started_at else 1, "daysTotal": 7} if volume else None),
    }


# 14 个内容域的兜底合同（仍未覆盖的域，先用同一套“选择—代价”结构）
DEFAULTS.update({
    "human_nature": [{
        "question": "{thread}", "stakes": "{stakes}", "hook": "你心里有一个不愿承认的念头。",
        "choices": [
            {"id": "admit", "label": "承认它", "hint": "可能失去：体面", "effects": {"insight": 2, "local": -1}, "result": "你承认了那个念头，它没有变小，反而更清楚了。"},
            {"id": "hide", "label": "压下去", "hint": "可能失去：心安", "effects": {"family_trust": 1, "insight": -1}, "result": "你把念头压下去，它还在那里。"},
            {"id": "use", "label": "顺着它做", "hint": "可能失去：别人的信任", "effects": {"wealth": 1, "local": -1}, "result": "你顺着那个念头做了，得到的和失去的一样多。"},
        ]}],
    "friendship": [{
        "question": "{thread}", "stakes": "{stakes}", "hook": "他还在等你回话。",
        "choices": [
            {"id": "help", "label": "帮他", "hint": "可能失去：时间、贝", "effects": {"family_trust": 1, "local": 1, "wealth": -1, "ledger": {"name": "同里人", "kind": "favor", "note": "你帮过他一次"}}, "result": "你点了头，他松了一口气。"},
            {"id": "refuse", "label": "拒绝", "hint": "可能失去：这段关系", "effects": {"local": -1}, "result": "你说不行，他没有再求第二次。"},
            {"id": "ask", "label": "先问清楚", "hint": "可能失去：他的耐心", "effects": {"insight": 1}, "result": "你问了几句，他的回答前后对不上。"},
        ]}],
    "love": [{
        "question": "{thread}", "stakes": "{stakes}", "hook": "有些话说出口，就再也收不回。",
        "choices": [
            {"id": "speak", "label": "说出口", "hint": "可能失去：旧关系", "effects": {"insight": 1, "local": -1}, "result": "你把话说出口，风从门缝里进来。"},
            {"id": "wait", "label": "再等等", "hint": "可能失去：时机", "effects": {"family_trust": 1}, "result": "你决定再等一个更合适的日子。"},
            {"id": "ask_elder", "label": "托长辈", "hint": "可能失去：主动", "effects": {"family_trust": 1, "local": 1}, "result": "你把这件事交给了长辈。"},
        ]}],
    "history": [{
        "question": "{thread}", "stakes": "{stakes}", "hook": "里门上的告示又换了一张。",
        "choices": [
            {"id": "follow", "label": "随大势", "hint": "可能失去：自己的判断", "effects": {"local": 1, "insight": 1}, "result": "你跟着大势走，路上的人越来越多。"},
            {"id": "hide", "label": "避一避", "hint": "可能失去：机会", "effects": {"health": 1, "local": -1}, "result": "你避开了风口，也避开了机会。"},
            {"id": "stand", "label": "站出来", "hint": "可能失去：安全", "effects": {"honor": 2, "health": -1, "local": 1}, "result": "你站了出来，周围的人安静了一瞬。"},
        ]}],
    "politics": [{
        "question": "{thread}", "stakes": "{stakes}", "hook": "堂上的人都在等一个表态。",
        "choices": [
            {"id": "ally", "label": "附和族老", "hint": "可能失去：独立", "effects": {"family_trust": 1, "local": 1}, "result": "你附和的时机不早不晚，族老看了你一眼。"},
            {"id": "oppose", "label": "当场反对", "hint": "可能失去：族中位置", "effects": {"honor": 2, "family_trust": -2}, "result": "你反对了，堂上安静下来。"},
            {"id": "silent", "label": "不表态", "hint": "可能失去：先机", "effects": {"insight": 1}, "result": "你没有说话，把每个人的脸色都看了一遍。"},
        ]}],
    "culture": [{
        "question": "{thread}", "stakes": "{stakes}", "hook": "礼数做错了，比不做更麻烦。",
        "choices": [
            {"id": "rite", "label": "按古礼", "hint": "可能失去：时间", "effects": {"honor": 2, "local": 1, "health": -1}, "result": "你把礼数一步步做完，额上出了汗。"},
            {"id": "simplify", "label": "从简", "hint": "可能失去：体面", "effects": {"local": -1, "wealth": 1}, "result": "你把礼数减了一半，老人没有说什么。"},
            {"id": "ask", "label": "先问长者", "hint": "可能失去：主见", "effects": {"insight": 1, "family_trust": 1}, "result": "你先问了长者，才知道其中还有一层讲究。"},
        ]}],
    "legend": [{
        "question": "{thread}", "stakes": "{stakes}", "hook": "老人说，这不是第一次。",
        "choices": [
            {"id": "believe", "label": "信", "hint": "可能失去：判断", "effects": {"insight": 1, "local": 1}, "result": "你选择相信，夜里睡得很浅。"},
            {"id": "test", "label": "去试一试", "hint": "可能失去：安全", "effects": {"health": -1, "insight": 2}, "result": "你按老人说的做了，什么都没有发生，又好像什么都发生了。"},
            {"id": "ignore", "label": "不信", "hint": "可能失去：乡里人情", "effects": {"local": -1}, "result": "你说这是无稽之谈，老人闭上了嘴。"},
        ]}],
    "religion": [{
        "question": "{thread}", "stakes": "{stakes}", "hook": "香火在夜里亮了一下。",
        "choices": [
            {"id": "pray", "label": "祭拜", "hint": "可能失去：贝、时间", "effects": {"insight": 1, "local": 1, "wealth": -1}, "result": "你点了香，烟直直地上去。"},
            {"id": "question", "label": "质疑巫祝", "hint": "可能失去：乡里信任", "effects": {"local": -2, "insight": 2}, "result": "你问了一句，巫祝没有回答。"},
            {"id": "give", "label": "施舍", "hint": "可能失去：家底", "effects": {"honor": 2, "wealth": -2}, "result": "你把身上的贝给了门口的人。"},
        ]}],
})


async def motif_report(session: AsyncSession, char: models.Character) -> Dict[str, Any]:
    """同城玩家最近内容域重合度；用于发现“全城都在做同一件事”。"""
    mine = (await session.execute(select(models.MotifFingerprint).where(models.MotifFingerprint.character_id == char.id))).scalar_one_or_none()
    my_domains = set((mine.recent_domains or []) if mine is not None else [])
    others = list(
        (
            await session.execute(
                select(models.MotifFingerprint)
                .join(models.Character, models.Character.id == models.MotifFingerprint.character_id)
                .where(models.Character.location_id == char.location_id)
                .where(models.Character.id != char.id)
                .where(models.Character.is_npc.is_(False))
                .limit(20)
            )
        )
        .scalars()
        .all()
    )
    rows = []
    for fp in others:
        their = set(fp.recent_domains or [])
        if not my_domains and not their:
            overlap = 0.0
        else:
            overlap = round(len(my_domains & their) / max(1, len(my_domains | their)), 3)
        rows.append({"characterId": fp.character_id, "overlap": overlap, "recentDomains": list(their)})
    return {
        "myMotifs": list((mine.motifs or []) if mine is not None else []),
        "myRecentDomains": list(my_domains),
        "peers": rows,
        "avgOverlap": round(sum(x["overlap"] for x in rows) / len(rows), 3) if rows else 0.0,
        "warning": "同城 motif 重合度偏高，下一场请换域" if rows and sum(x["overlap"] for x in rows) / len(rows) > 0.6 else "",
    }


async def settle_ledger(session: AsyncSession, char: models.Character, ledger_id: str, action: str, game_seconds: int = 0) -> Dict[str, Any]:
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    row = await session.get(models.RelationshipLedger, ledger_id)
    if row is None or row.character_id != char.id or row.status != "open":
        raise ValueError("NOT_FOUND")
    if action not in ("repay", "forgive"):
        raise ValueError("BAD_ACTION")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    amount = float(row.amount or 1.0)
    if action == "repay":
        if row.direction == "owed":
            if household is None or float(household.wealth_bei or 0) < amount:
                raise ValueError("NO_MONEY")
            household.wealth_bei = round(float(household.wealth_bei or 0) - amount, 2)
            text = "你把欠{}的还了。对方收下时，没有多说什么。".format(row.counterparty_name)
        else:
            if household is not None:
                household.wealth_bei = round(float(household.wealth_bei or 0) + amount, 2)
            text = "你向{}讨回了旧账。关系没有断，但轻了一层。".format(row.counterparty_name)
        row.status = "settled"
    else:
        row.status = "forgiven"
        text = "你说这笔不必再提。{}看了你一眼。".format(row.counterparty_name)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="ledger.settled", payload={"ledgerId": row.id, "action": action}, game_seconds=int(game_seconds or 0)))
    await session.flush()
    return {"message": text, "status": row.status}
