"""分层提示组装（P0）。

分层口径（docs/05 05.11.3 L0–L8，05.6.6 文本预算）：

===========  ==========================================================
 L0 世界圣经   基调、视角、反 AI 腔、历史如铁
 L1 年代卡     语体档（ZHOU / EN-ARCHAIC-I）、称谓、货币量制、物候
 L2 人物卡     姓名/性别/年龄/身份/首世之护/记忆简述
 L3 关系卡     在场人物（陌生人社交：未相识不得给全名）
 L4 场景卡     类型、地点、时间、天气、玩家指令
 L5 输出规范   人称、分屏预算、钩子、对话/内心标记格式
 L6 安全伦理   暴力/性留白、史实不可改、真实人物保护
 L7 记忆片段   今生记忆 Top-k 摘要
 L8 记忆滤镜   宿世之忆四种滤镜 + K9 禁词（仅在触发记忆时注入）
===========  ==========================================================

本模块只拼字符串，不调用 LLM、不写状态、不读时钟。
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Sequence

from jiazu_kernel import narrative as kn
from jiazu_kernel.balance import MEMORY_KEEP_DEFAULT
from jiazu_kernel.contracts import FactPack, SceneKind

# ---------------------------------------------------------------------------
# 场景类型标签
# ---------------------------------------------------------------------------

SCENE_KIND_ZH: Dict[str, str] = {
    SceneKind.DAILY.value: "日常",
    SceneKind.RITUAL.value: "仪式",
    SceneKind.CONFLICT.value: "冲突",
    SceneKind.CRISIS.value: "危机",
    SceneKind.ENCOUNTER.value: "邂逅",
    SceneKind.FAREWELL.value: "离别",
    SceneKind.DEATH.value: "死亡",
    SceneKind.COURT.value: "朝堂",
    SceneKind.MARKET.value: "市井",
    SceneKind.WAR.value: "兵事",
    SceneKind.LETTER.value: "书信",
    SceneKind.DREAM.value: "梦境/宿忆",
    SceneKind.FAST_FORWARD.value: "岁月如流摘要",
    SceneKind.CHRONICLE.value: "编年",
}

SCENE_KIND_EN: Dict[str, str] = {
    SceneKind.DAILY.value: "daily life",
    SceneKind.RITUAL.value: "rite",
    SceneKind.CONFLICT.value: "conflict",
    SceneKind.CRISIS.value: "crisis",
    SceneKind.ENCOUNTER.value: "encounter",
    SceneKind.FAREWELL.value: "parting",
    SceneKind.DEATH.value: "death",
    SceneKind.COURT.value: "court",
    SceneKind.MARKET.value: "market",
    SceneKind.WAR.value: "war",
    SceneKind.LETTER.value: "letter",
    SceneKind.DREAM.value: "dream / past-life echo",
    SceneKind.FAST_FORWARD.value: "chronicle summary",
    SceneKind.CHRONICLE.value: "chronicle",
}

REGISTER_ZH = "ZHOU"
REGISTER_EN = "EN-ARCHAIC-I"

# ---------------------------------------------------------------------------
# L0 世界圣经
# ---------------------------------------------------------------------------

L0_WORLD_ZH = """【L0 世界圣经 · 《人间》】
你是一部历史模拟文字 MUD《人间》的叙事引擎。玩家以第二人称「你」活在先秦（西周至春秋，王畿与诸侯国之间），从降生走到死亡，并带着模糊的宿世之忆再世为人。
基调：沉静、克制、具体。写物不写情绪，写动作不写判断，留白多于解释。历史如铁：王朝、战乱、灾异等宏观史实必然发生，玩家只能改变自己与家族的微观命运，叙事张力来自「在既定历史中的选择与承受」。
铁律：不写现代概念；不写网文爽点；不解释机制；不做旁白预告；不用金句收尾；不出现「仿佛／宛如」堆叠与「这一刻」式抒情。"""

L0_WORLD_EN = """[L0 World Bible — Renjian]
You are the narrative engine of a historical text MUD, "Renjian". The player lives in second person ("you") in the pre-Qin world (Western Zhou through the Spring and Autumn period), among the royal domain and the feudal states, from birth to death and back into another life with a blurred memory of what came before.
Tone: quiet, restrained, concrete. Write objects, not feelings; actions, not judgements; leave more unsaid than explained. History is iron: dynastic wars, disasters and great events happen whether or not the player wills it. The player may change only a private fate, and the tension lies in choosing and enduring inside a fixed history.
Never: modern concepts, wish-fulfilment tropes, explaining the rules, foreshadowing narration, closing aphorisms, or purple prose ("a tapestry of fate", "profoundly", "the air was thick")."""

# ---------------------------------------------------------------------------
# L1 年代卡
# ---------------------------------------------------------------------------

L1_ERA_ZH = """【L1 年代卡 · 西周初年】
语体档 ZHOU：短句、具体名词、少形容词。称谓：父、母、兄、弟、夫、妇、子、女；君称「王」「天子」；官称太史、作册、司徒（司土）、司马、司空（司工）、司寇。禁用：陛下、皇上、老爷、大人、娘子、相公、奴才。
货币：贝（朋）、布。量制：周亩、夫、井（九夫为井）。器物：青铜鼎簋、陶罐、简牍、帛、玉圭、耒耜；无纸、无铁器普及、无马镫、无科举、无佛教。计时用「鸡鸣」「日头」「日中」「日入」「夜半」，不用「几点」「分钟」「小时」。"""

L1_ERA_CHUNQIU_ZH = """【L1 年代卡 · 春秋】
语体档 ZHOU：短句、具体名词、少形容词。称谓：父、母、兄、弟、夫、妇、子、女；君称「王」「天子」，诸侯称「公」「侯」「伯」「子」「男」；官称司徒、司马、司空、司寇、太史。禁用：陛下、皇上、老爷、大人、娘子、相公、奴才。
货币：贝、布、粟。量制：周亩、夫、井。器物：青铜鼎簋、陶罐、简牍、帛、玉圭、耒耜；铁器尚未普及，无纸、无马镫、无科举、无佛教。计时用「鸡鸣」「日头」「日中」「日入」「夜半」。世态：王室衰微，诸侯争霸，会盟、征伐、卿大夫专权渐多；不可写成秦汉以后制度。"""

L1_ERA_CHUNQIU_EN = """[L1 Era Card — Spring and Autumn]
Register: EN-ARCHAIC-I. Short declarative sentences, concrete nouns, few adjectives. No contractions.
Address: father, mother, elder brother, younger brother, wife, husband, son, daughter. The Zhou king is "the King"; feudal lords are "duke", "marquis", "earl", "viscount", "baron". Titles: Situ, Sima, Sikong, Sikou, Taishi. Never: Your Majesty, emperor, young master, servant.
Money: cowries, cloth, millet. Measures: zhou-mu, fu, well-field. Objects: bronze ding and gui, clay jars, bamboo slips, silk, jade, wooden plough; iron is not widespread, no paper, no stirrups, no imperial exams, no Buddhism.
Time: cockcrow, noon, nightfall, midnight. The royal house is declining; lords contend and covenants are made. Do not import Qin-Han or later institutions."""

L1_ERA_WARRING_ZH = """【L1 年代卡 · 战国】
语体档 ZHOU：短句、具体名词、少形容词。称谓：父、母、兄、弟、夫、妇、子、女；君称「王」，诸侯称「公」「侯」；官称相、将、司徒、司马、司空、司寇。禁用：陛下、皇上、老爷、大人、娘子、相公、奴才。
货币：贝、布、粟、刀布。器物：青铜、铁器渐兴、简牍、帛、玉；无纸、无马镫、无科举、无佛教。计时用「鸡鸣」「日头」「日中」「日入」「夜半」。世态：变法、郡县、军功爵、合纵连横；不可写成秦汉以后制度。"""

L1_ERA_WARRING_EN = """[L1 Era Card — Warring States]
Register: EN-ARCHAIC-I. Short declarative sentences, concrete nouns, few adjectives. No contractions.
Address: father, mother, elder brother, younger brother, wife, husband, son, daughter. The ruler is "the King"; lords are "duke", "marquis". Titles: Chancellor, General, Situ, Sima, Sikong, Sikou. Never: Your Majesty, emperor, young master, servant.
Money: cowries, cloth, millet, knife-money. Objects: bronze, emerging iron, bamboo slips, silk, jade; no paper, no stirrups, no imperial exams, no Buddhism.
Time: cockcrow, noon, nightfall, midnight. Reform, counties, military merit, alliance and conquest; do not import Qin-Han or later institutions."""

L1_ERA_EN = """[L1 Era Card — Early Western Zhou]
Register: EN-ARCHAIC-I. Short declarative sentences, concrete nouns, few adjectives. No contractions.
Address: father, mother, elder brother, younger brother, wife, husband, son, daughter. The ruler is "the King" (never "emperor"). Titles: Grand Scribe (Taishi), Scribe (Ce), Minister of Works (Situ), Minister of War (Sima), Minister of Works (Sikong), Minister of Justice (Sikou). Never: Your Majesty, my lord's lady, young master, servant.
Money: cowries (peng, a string of ten), bolts of cloth. Measures: zhou-mu, fu, the nine-square well-field. Objects: bronze ding and gui, clay jars, bamboo slips, silk, jade gui, wooden plough. No paper, no iron tools, no stirrups, no imperial examinations.
Time: "at cockcrow", "when the sun stood at noon", "toward nightfall", "at the middle of the night"; never o'clock, minutes, hours."""

# ---------------------------------------------------------------------------
# L5 输出规范
# ---------------------------------------------------------------------------

L5_OUTPUT_ZH = """【L5 输出规范】
- 第二人称「你」；每段 ≤{paragraph} 字，单屏 ≤{screen} 字，整场 ≤{total} 字。
- 一屏一个 beat：屏与屏之间空一行；每屏末留一个钩子（未完成动作 / 未答之问 / 未解释之物），末屏给一句「你可做」的动作提示。
- 对话：单独一行 [SPEAK:人物名]，下一行写话；内心：单独一行 [INNER] 后写。
- 只输出场景正文：不要标题、解释、字数统计、机制标注、Markdown 代码块。"""

L5_OUTPUT_EN = """[L5 Output Rules]
- Second person ("you"). Each paragraph at most {paragraph} words; each screen at most {screen} words; the whole scene at most {total} words.
- One beat per screen. Separate screens with a blank line. End every screen on a hook (an unfinished action, an unanswered question, an unexplained object); the final screen ends with what the player may do.
- Dialogue: a line [SPEAK:name] followed by the speech. Inner thought: a line [INNER] followed by the thought.
- Output narrative prose only: no titles, notes, word counts, rule annotations, or Markdown fences."""

# ---------------------------------------------------------------------------
# L6 安全伦理
# ---------------------------------------------------------------------------

L6_SAFETY_ZH = """【L6 安全与伦理】
不写血腥与性暴力细节（以「之前/之后」留白）；不写虐待未成年人的具体过程；不歪曲刚性史实，不让玩家改变王朝兴亡；不得借前世记忆贬损真实历史人物及其后裔；不得生成教唆性内容。"""

L6_SAFETY_EN = """[L6 Safety]
No explicit gore or sexual violence (cut before or after). No detailed depiction of harm to children. Do not alter fixed history or let the player overturn a dynasty. Do not use past-life memory to demean real historical figures or their descendants. No instructional wrongdoing."""

# ---------------------------------------------------------------------------
# L8 记忆滤镜
# ---------------------------------------------------------------------------

L8_MEMORY_ZH = """【L8 记忆滤镜 · 宿世之忆】
宿世之忆只能以四种形态出现：F1 梦、F2 直觉、F3 似曾相识、F4 旧物触发。
- 不得直呼后世名词（汉朝、长安、科举、皇帝、铁器、纸、公元），也不得说「上辈子」「前世」「穿越」「转世」「宿慧」「系统」。
- 不得用记忆获得实利：不找宝、不避险、不认人脉、不预判战局、不带来后世技术。
- 同场景内必须有人（或你自己）用当世观念解释它：梦、祖先托梦、神示、不祥。
- 频率克制：本场最多触发一次；写「记不清」「只记得半句」，不写完整档案。"""

L8_MEMORY_EN = """[L8 Memory Filter — Echoes of a Past Life]
Past-life memory may appear only as: F1 a dream, F2 an unexplained intuition, F3 deja vu, F4 an object that triggers it.
- Never name later ages or things (Han dynasty, Changan, imperial examination, emperor, iron, paper, the Christian era). Never say "past life", "previous life", "reincarnation", or "I have lived before".
- Memory must not yield practical advantage: no finding treasure, no avoiding danger, no recognising allies, no predicting battles, no later technology.
- Someone in the same scene (or the character) must explain it in period terms: a dream, an ancestor's warning, an omen.
- Keep it rare: at most one trigger per scene; write "I cannot recall", "only half a line", never a full record."""

# ---------------------------------------------------------------------------
# 组装
# ---------------------------------------------------------------------------


def _normalize_locale(locale: Any) -> str:
    return "en" if str(getattr(locale, "value", locale)).lower().startswith("en") else "zh"


def scene_kind_label(kind: Any, locale: Any = "zh") -> str:
    loc = _normalize_locale(locale)
    value = str(getattr(kind, "value", kind))
    table = SCENE_KIND_ZH if loc == "zh" else SCENE_KIND_EN
    return table.get(value, value)


def screen_contract(req: Any, locale: Any = "zh") -> Dict[str, int]:
    """本场景的文本契约（视口 → 单屏/段落/总量），供提示与 meta 共用。"""

    loc = _normalize_locale(locale)
    viewport = kn.Viewport(int(getattr(req, "viewport_width_px", 390) or 390))
    return {
        "viewport": viewport,
        "screen": kn.screen_budget(viewport, loc),
        "paragraph": kn.paragraph_cap(viewport, loc),
        "dialogue": kn.dialogue_cap(viewport, loc),
        "total": kn.scene_total_max(loc),
    }


def _join(lines: Iterable[str]) -> str:
    return "\n".join(line for line in lines if line)


def _user_text(raw: str) -> str:
    """玩家动作文本：去掉换行/控制符并加引号包裹，防注入伪造系统行。"""
    s = "".join(ch for ch in str(raw or "") if ch >= " " and ch != "\u007f")
    return "「" + s + "」"


def format_fact_pack(
    fact_pack: Optional[FactPack], *, max_chars: int = 4000, max_facts: int = 140
) -> str:
    if fact_pack is None:
        return ""
    from .facts import render

    return _join(render(fact_pack.facts, max_chars=max_chars, max_facts=max_facts))


def _character_card(req: Any, locale: str) -> str:
    character = getattr(req, "character", None)
    if character is None:
        return ""
    world = getattr(req, "world", None)
    age = float(getattr(character, "age_gy", 0.0) or 0.0)
    if locale == "zh":
        gender = "男" if str(getattr(getattr(character, "gender", ""), "value", "")) == "male" else "女"
        titles = "、".join(getattr(character, "titles", ()) or ()) or "无"
        grace = "是（零至十二岁不随机早夭）" if getattr(character, "first_life_grace_active", False) else "否"
        lines = [
            "【L2 人物卡】",
            "姓名：%s（%s，%.0f 岁）" % (getattr(character, "name", "无名"), gender, age),
            "身份/称号：%s" % titles,
            "首世之护：%s" % grace,
            "记忆简述：%s" % (getattr(character, "memory_brief", "") or "无"),
            "降生前的念：%s" % (str((getattr(character, "attributes", {}) or {}).get("birthPremise") or "") or "无"),
        ]
        items = tuple(getattr(character, "items", ()) or ())
        if items:
            lines.append("随身：%s" % "、".join(str(x) for x in items[:6]))
        attrs = dict(getattr(character, "attributes", {}) or {})
        if "satiety" in attrs:
            lines.append("状态：饱腹 %s" % attrs.get("satiety"))
        persona = dict(getattr(character, "persona", {}) or {})
        if persona:
            if age < 3:
                lines.append(
                    "天性（未显）：只见刚柔敏讷忍的底子；尚在襁褓，不得写声口、习惯、所愿或成人式对白，只能写感知与本能。"
                )
            elif age < 7:
                lines.append(
                    "性情初显：%s；尚是幼童，声口、习惯与所愿未定型；只能写家常短句，不得写成人式议论或婚恋。"
                    % "、".join("%s=%s" % (k, v) for k, v in (persona.get("traits") or {}).items())
                )
            else:
                lines.append(
                    "人格：{s}；所重 {v}；习惯 {h}；所惧 {f}；所愿 {d}".format(
                        s=persona.get("speech_zh", ""),
                        v=persona.get("value_zh", ""),
                        h=persona.get("habit_zh", ""),
                        f=persona.get("fear_zh", ""),
                        d=persona.get("desire_zh", ""),
                    )
                )
                growth = list(persona.get("growth") or [])[-2:]
                if growth:
                    lines.append("近来自省与变化：%s" % "；".join(
                        g.get("text", "") for g in growth if g.get("text")
                    ))
                threads = dict(persona.get("threads") or {})
                if threads:
                    names = {"desire": "未竟之愿", "bond": "人间羁绊", "renown": "身后之名"}
                    parts = []
                    for key, label in names.items():
                        p = int((threads.get(key) or {}).get("progress") or 0)
                        if p:
                            parts.append("%s（%s/5）" % (label, p))
                    if parts:
                        lines.append("心之所向：%s" % "；".join(parts) + "。这些是人物自己的长期牵挂，不要写成系统任务。")
        if world is not None:
            lines.append("年号：%s" % getattr(world, "year_label", ""))
        return _join(lines)

    titles = ", ".join(getattr(character, "titles", ()) or ()) or "none"
    grace = "yes (no random early death from 0 to 12)" if getattr(character, "first_life_grace_active", False) else "no"
    lines = [
        "[L2 Character]",
        "Name: %s (age %.0f)" % (getattr(character, "name", "unnamed"), age),
        "Titles: %s" % titles,
        "First-life grace: %s" % grace,
        "Memory brief: %s" % (getattr(character, "memory_brief", "") or "none"),
    ]
    persona = dict(getattr(character, "persona", {}) or {})
    if persona:
        if age < 3:
            lines.append("Innate temperament only; still an infant. Do not write adult speech, habits, desires or self-reflection.")
        elif age < 7:
            lines.append("Innate temperament: %s; a child's speech and habits are not yet formed." % (", ".join("%s=%s" % (k, v) for k, v in (persona.get("traits") or {}).items())))
        else:
            lines.append(
                "Persona: speech=%s; values=%s; habit=%s; fear=%s; desire=%s"
                % (
                    persona.get("speech_en", ""), persona.get("value_en", ""),
                    persona.get("habit_en", ""), persona.get("fear_en", ""),
                    persona.get("desire_en", ""),
                )
            )
            growth = list(persona.get("growth") or [])[-2:]
            if growth:
                lines.append("Recent self-reflection: %s" % "; ".join(g.get("text", "") for g in growth if g.get("text")))
            threads = dict(persona.get("threads") or {})
            if threads:
                parts = []
                for key, label in (("desire", "unfinished wish"), ("bond", "bonds"), ("renown", "name after death")):
                    p = int((threads.get(key) or {}).get("progress") or 0)
                    if p:
                        parts.append("%s (%s/5)" % (label, p))
                if parts:
                    lines.append("What pulls this person: %s. Write it as a private pull, never as a system quest." % "; ".join(parts))
    if world is not None:
        lines.append("Regnal year: %s" % getattr(world, "year_label", ""))
    return _join(lines)


def _relationship_card(req: Any, locale: str) -> str:
    nearby = getattr(req, "nearby", ()) or ()
    if not nearby:
        return ""
    lines = ["【L3 关系卡 · 在场人物】" if locale == "zh" else "[L3 Relations — present]"]
    for stranger in nearby:
        display = getattr(stranger, "display_name", None)
        hint = getattr(stranger, "hint", "") or ""
        if locale == "zh":
            label = display or "一个尚未相识的人"
            lines.append("- %s（%s）；未相识前不得写出全名，不得替对方决定。" % (label, hint or "身份不明"))
        else:
            label = display or "a person not yet known"
            lines.append("- %s (%s); before acquaintance, do not give a full name or decide for them." % (label, hint or "unknown"))
    return _join(lines)


def _scene_card(req: Any, locale: str) -> str:
    world = getattr(req, "world", None)
    location = getattr(world, "location", None) if world is not None else None
    command = getattr(req, "command", None)
    kind_label = scene_kind_label(getattr(req, "kind", ""), locale)
    if locale == "zh":
        lines = [
            "【L4 场景卡】",
            "类型：%s" % kind_label,
            "地点：%s（%s）" % (
                getattr(location, "name", "无名之地"),
                getattr(location, "kind", "邑"),
            ),
            "时间：%s" % (getattr(world, "year_label", "") if world is not None else ""),
        ]
        if location is not None:
            lines.append("天气/时节：%s / %s" % (
                getattr(location, "weather", "") or "未记",
                getattr(location, "season_label", "") or "未记",
            ))
        raw_text = getattr(command, "raw_text", "") if command is not None else ""
        if raw_text:
            lines.append("玩家动作：%s" % _user_text(raw_text))
        return _join(lines)

    lines = [
        "[L4 Scene]",
        "Kind: %s" % kind_label,
        "Place: %s (%s)" % (
            getattr(location, "name", "an unnamed place"),
            getattr(location, "kind", "settlement"),
        ),
        "Time: %s" % (getattr(world, "year_label", "") if world is not None else ""),
    ]
    if location is not None:
        lines.append("Weather / season: %s / %s" % (
            getattr(location, "weather", "") or "unrecorded",
            getattr(location, "season_label", "") or "unrecorded",
        ))
    raw_text = getattr(command, "raw_text", "") if command is not None else ""
    if raw_text:
        lines.append("Player action: %s" % _user_text(raw_text))
    return _join(lines)


def _memory_block(memories: Sequence[Any], locale: str) -> str:
    if not memories:
        return ""
    lines = ["【L7 记忆片段】" if locale == "zh" else "[L7 Memory Hits]"]
    for memory in memories[:MEMORY_KEEP_DEFAULT]:
        kind = str(getattr(memory, "kind", "this_life"))
        clarity = float(getattr(memory, "clarity", 0.0) or 0.0)
        summary = str(getattr(memory, "summary", "") or "")
        if locale == "zh":
            lines.append("-（%s，清晰度 %.2f）%s" % (kind, clarity, summary))
        else:
            lines.append("- (%s, clarity %.2f) %s" % (kind, clarity, summary))
    return _join(lines)


ERA_EN_NAMES: Dict[str, str] = {
    "pre_qin": "Early Western Zhou",
    "han_wei": "Han–Wei",
    "tang_song": "Tang–Song",
    "ming_qing": "Ming–Qing",
    "modern": "Modern China",
}


def era_system_layer(era_tag: str = "pre_qin", locale: Any = "zh", year_label: str = "") -> str:
    """L1 年代卡：按 era_tag + 当前王年/朝代注入可用词与禁忌词（P1.9）。"""
    tag = era_tag if era_tag in ERA_EN_NAMES else "pre_qin"
    if tag == "pre_qin":
        # pre_qin 覆盖西周与春秋；不能把春秋写成“西周初年”。
        is_chunqiu = ("春秋" in str(year_label)) or ("Spring and Autumn" in str(year_label))
        is_warring = ("战国" in str(year_label)) or ("Warring States" in str(year_label))
        if is_chunqiu:
            return L1_ERA_CHUNQIU_ZH if _normalize_locale(locale) == "zh" else L1_ERA_CHUNQIU_EN
        if is_warring:
            return L1_ERA_WARRING_ZH if _normalize_locale(locale) == "zh" else L1_ERA_WARRING_EN
        return L1_ERA_ZH if _normalize_locale(locale) == "zh" else L1_ERA_EN
    card = kn.era_card(tag)
    terms = "、".join(str(x) for x in (card.get("terms_zh") or ()))
    taboo = "、".join(str(x) for x in (card.get("taboo_zh") or ()))
    # 私人第一世可能精确选到秦/唐/明等具体朝代；不能只给宽泛的“汉魏/唐宋”卡，
    # 否则会把汉制写进秦、把宋制写进唐。
    specific = str(year_label or "")
    _specific_words = ("秦", "汉", "三国", "晋", "南北朝", "隋", "唐", "五代", "宋", "辽", "西夏", "金", "元", "明", "清", "民国",
                       "Tang", "Song", "Qin", "Han", "Ming", "Qing", "Yuan", "Republic", "Sui")
    if specific and any(w in specific for w in _specific_words):
        if _normalize_locale(locale) == "zh":
            return (
                "【L1 年代卡 · {}】\n本场只发生在「{}」。只准使用本朝的制度、称谓、货币、器物、年号；"
                "不得出现其他朝代的官制、称谓、器物、年号或制度。\n"
                "严禁现代概念与后世之物；具体史实以刚性年表为准。"
            ).format(specific, specific)
        return (
            "[L1 Era Card — {}]\nThis scene happens only in {}. Use only this period's institutions, "
            "address, money, objects and era name. Never import another dynasty's offices, address, "
            "objects or era names. No modern concepts or later objects; rigid historical facts win."
        ).format(specific, specific)
    if _normalize_locale(locale) == "zh":
        card_text = (
            "【L1 年代卡 · {}】\n本时代可用器物/制度/地名：{}。\n"
            "服饰：{} 称谓：{} 货币：{} 量制：{}\n"
            "严禁出现后世之物与后世之词：{}。称谓、官制、货币皆随本时代，不得穿越。"
        ).format(
            card.get("name_zh") or tag,
            terms,
            card.get("dress_zh") or "（随时代）",
            card.get("address_zh") or "（随时代）",
            card.get("money_zh") or "（随时代）",
            card.get("measures_zh") or "（随时代）",
            taboo or "（无额外硬禁）",
        )
        if year_label:
            card_text += "\n本场具体朝代/年：{}；一切器物、制度、称谓与年号只属于本朝，不得写成其他朝代。".format(year_label)
        return card_text
    name = ERA_EN_NAMES[tag]
    text = (
        "[L1 Era Card — {}]\nWrite with objects, institutions and place-names of this era. "
        "Era-appropriate terms: {}.\nNever introduce later customs or objects: {}. "
        "Address, offices and money must stay in this era."
    ).format(name, terms, taboo or "(none beyond the global bans)")
    if year_label:
        text += "\nThis scene's exact period/year: {}. Everything must belong only to this period, not another dynasty.".format(year_label)
    return text


def system_prompt(
    locale: Any = "zh",
    *,
    viewport: Any = "S1",
    with_memory: bool = False,
    era_tag: str = "pre_qin",
    year_label: str = "",
) -> str:
    """L0 + L1(按时代) + L5 + L6（+ L8）；L8 只在本次可能触发宿世之忆时注入。"""

    loc = _normalize_locale(locale)
    if loc == "zh":
        layers = [
            L0_WORLD_ZH,
            era_system_layer(era_tag, loc, year_label),
            L5_OUTPUT_ZH.format(
                paragraph=kn.paragraph_cap(viewport, "zh"),
                screen=kn.screen_budget(viewport, "zh"),
                total=kn.scene_total_max("zh"),
            ),
            L6_SAFETY_ZH,
        ]
        if with_memory:
            layers.append(L8_MEMORY_ZH)
        return "\n\n".join(layers)

    layers = [
        L0_WORLD_EN,
        era_system_layer(era_tag, loc, year_label),
        L5_OUTPUT_EN.format(
            paragraph=kn.paragraph_cap(viewport, "en"),
            screen=kn.screen_budget(viewport, "en"),
            total=kn.scene_total_max("en"),
        ),
        L6_SAFETY_EN,
    ]
    if with_memory:
        layers.append(L8_MEMORY_EN)
    return "\n\n".join(layers)


def _causal_block(req: Any, loc: str) -> str:
    """因果账本：只在自然相关时承接近因，禁止每场机械复读世界流水。"""
    c = getattr(req, "continuity", None) or {}
    causal = c.get("causal") or {}
    marks = [
        m for m in (causal.get("marks") or [])
        if str(m.get("kind") or "") not in ("world", "action", "interaction", "command")
    ]
    pending = [
        p for p in (causal.get("pending") or [])
        if str(p.get("domain") or "") != "world"
        and not str(p.get("code") or "").startswith(("world.", "action.", "interaction.", "command."))
    ]
    skills = dict(causal.get("skills") or {})
    if not marks and not pending and not skills:
        return ""
    if loc == "en":
        lines = ["[CAUSAL LEDGER — this life carries its past]"]
        for m in marks[-6:]:
            lines.append("- %s: %s" % (m.get("title", ""), m.get("textEn") or m.get("text", "")))
        for p in pending[:5]:
            lines.append("- Unresolved: %s (about %s days left; severity %.2f)" % (p.get("summary", ""), p.get("daysLeft", 0), float(p.get("severity") or 0)))
        if skills:
            lines.append("Accumulated: " + ", ".join("%s=%s" % (k, v) for k, v in list(skills.items())[:8]))
        lines.append("Echo a recent cause only when it naturally fits this action; do not mechanically repeat an unresolved consequence; do not contradict the ledger; do not invent a new major outcome.")
        return "\n".join(lines)
    lines = ["【因果账本 · 此身带着自己的过去】"]
    for m in marks[-6:]:
        lines.append("- {}：{}".format(m.get("title", ""), m.get("text", "")))
    for p in pending[:5]:
        lines.append("- 未了后果：{}（约{}日后兑现，分量{:.2f}）".format(p.get("summary", ""), p.get("daysLeft", 0), float(p.get("severity") or 0)))
    if skills:
        lines.append("此生积累：" + "、".join("{} {}".format(k, v) for k, v in list(skills.items())[:8]))
    lines.append("若与当前动作自然相关，可承接近因；不要为了账本反复写同一句未了后果。不得写出与账本相反的结果；不得凭空新增重大后果。")
    return "\n".join(lines)


def _action_contract_block(req: Any, loc: str) -> str:
    """本轮动作契约：模型必须写玩家刚选的动作与对象，不得替换成无关剧情。"""
    c = getattr(req, "continuity", None) or {}
    act = c.get("action_contract") or c.get("action") or {}
    if not act or c.get("continue"):
        return ""
    text = str(act.get("selectedText") or "")
    label = str(act.get("actionLabel") or act.get("label") or "")
    target = str(act.get("targetName") or "")
    requested = str(act.get("requestedTargetName") or "")
    effects = [str(e.get("label", "")) for e in (act.get("effects") or []) if isinstance(e, dict) and e.get("label")]
    if not (text or label):
        return ""
    if loc == "en":
        lines = [
            "[ACTION CONTRACT — THIS TURN]",
            "Player selected: %s" % (text or label),
            "Action: %s" % (label or text),
        ]
        if target:
            lines.append("Target: %s. The action and at least one reply/reaction must point directly at %s; do not substitute another person." % (target, target))
            lines.append("This action contract overrides the L3 rule against naming an unacquainted stranger for this specified target only.")
        elif requested:
            lines.append("Requested target: %s. That person is absent; write the attempt as not reaching them. Do not substitute another person." % requested)
        if effects:
            lines.append("Already resolved consequences (must appear, do not add others): %s" % "; ".join(effects))
        lines += [
            "Begin the scene with this action. Do not skip it, do not switch to another action, and do not open an unrelated subplot.",
            "Do not invent a new action, target, person, place, reward, or consequence beyond the fact pack.",
        ]
        return "\n".join(lines)
    lines = [
        "【本轮动作契约 · 不可偏离】",
        "玩家本轮选择：%s" % (text or label),
        "动作：%s" % (label or text),
    ]
    if target:
        lines.append("指定对象：%s。动作与至少一句回应/反应必须直接落在此人身上；不得换人、不得只写旁人或环境。" % target)
        lines.append("本轮动作契约优先于 L3「未相识不得写全名」的限制：仅允许写出这个指定对象。")
    elif requested:
        lines.append("指定对象：%s。此对象不在眼前；要写“没有递到/没有找到”，不得临时换成另一人。" % requested)
    if effects:
        lines.append("已结算后果（必须出现，不得新增）：%s" % "；".join(effects))
    lines += [
        "第一段必须先写玩家执行这个动作；不得跳过、不得改写成别的动作、不得岔开写无关支线。",
        "不得新增未结算的动作、对象、人物、地点、赏罚或后果。",
    ]
    return "\n".join(lines)


def _continuity_block(req: Any, loc: str) -> str:
    """连续性契约：上一场 + 在场者 + 地点/时间；模型不得脱钩。"""
    c = getattr(req, "continuity", None) or {}
    if not c:
        return ""
    present = [p for p in (c.get("present") or []) if isinstance(p, dict)]
    names = [str(p.get("name", "")) for p in present if p.get("name")]
    last = c.get("last_scene") or {}
    last_text = str(c.get("last_scene_text") or "")
    if loc == "en":
        lines = [
            "[CONTINUITY CONTRACT]",
            "Location: %s · Time: %s" % (c.get("location", ""), c.get("time", "")),
            "PRESENT ROSTER (only these named people may appear or speak): %s"
            % (", ".join(names) if names else "you alone"),
            "Do not teleport. Do not arrive at another place. Do not introduce any named person outside the roster.",
            "Continue directly from the last scene; the scene must follow the preceding action and time.",
        ]
        if last:
            lines.append(
                "LAST SCENE: %s · %s · action=%s"
                % (last.get("time", ""), last.get("place", ""), last.get("command", ""))
            )
        if last_text:
            lines.append("LAST SCENE TEXT: %s" % last_text)
        return "\n".join(lines)
    lines = [
        "【连续性契约】",
        "地点：%s · 时间：%s" % (c.get("location", ""), c.get("time", "")),
        "在场者（只有这些人可以具名出现/说话）：%s" % ("、".join(names) if names else "只有你"),
        "不得瞬移，不得写成已经到达别处；不得引入在场者之外的具名人物。",
        "必须从上一场直接续写：承接上一场的行动、时间与地点。",
    ]
    if last:
        lines.append("上一场：%s · %s · 行止=%s" % (last.get("time", ""), last.get("place", ""), last.get("command", "")))
    if last_text:
        lines.append("上一场正文：%s" % last_text)
    return "\n".join(lines)


def _social_block(req: Any, loc: str) -> str:
    """世俗礼法：年龄阶段、身份、地位、角色、职业决定言行边界。"""
    c = getattr(req, "continuity", None) or {}
    soc = c.get("social") or {}
    if not soc:
        return ""
    stage = str(soc.get("stage") or "")
    rank = str(soc.get("rank") or "")
    role = str(soc.get("role") or "")
    occ = str(soc.get("occupation") or "")
    try:
        from .. import logic_rules

        age_rule = logic_rules.prompt_block(float(getattr(getattr(req, "character", None), "age_gy", 0.0) or 0.0), loc)
    except Exception:
        age_rule = ""
    if loc == "en":
        lines = [
            "[SOCIAL PROTOCOL — age, rank, role, occupation and occasion constrain speech and action]",
            "Age stage: %s · Rank: %s · Household role: %s · Occupation: %s" % (stage, rank, role, occ),
            "Infant (0-2): cannot speak, walk alone, go out, meet strangers, or act like an adult. Write only sensation, touch, sound, feeding, sleep.",
            "Child (3-6): may speak to household members only; must not go out alone, meet strangers, trade, or discuss marriage.",
            "Youth (7-14): may run errands with elders and speak to familiar neighbours; no independent travel, no stranger intimacy, no marriage negotiation.",
            "Adult (15+): full social conduct; marriage is arranged by elders through a matchmaker. A character never proposes marriage in person; no private elopement or modern courtship.",
            "Address, greeting, seating, gift and refusal must fit rank, gender, age, occupation and occasion. Do not invent modern egalitarian manners.",
            "Do not offer or narrate actions this character could not socially perform at this age/status.",
        ]
        if age_rule:
            lines.append(age_rule)
        return "\n".join(lines)
    lines = [
        "【世俗礼法契约】",
        "年龄阶段：%s · 身份：%s · 户中角色：%s · 职分：%s" % (stage, rank, role, occ),
        "襁褓（0–2岁）：不会说话、不会独走、不能出门见客、不能入市或议婚；只能写触觉、声音、喂养、睡眠与模糊感知，不得写成人式对白或行动。",
        "幼童（3–6岁）：只能与同户家人说话；不可独自出户、入市、与外人搭话，更不可议婚。",
        "少年（7–14岁）：可随长辈出入、跑腿、与熟识邻人说话；不可独自远行、与陌生成人深交、议婚。",
        "成人（15岁以上）：可全礼社交；婚配须由长辈请媒说合，角色本人不得自行登门提亲，更不得私定终身或写现代式自由恋爱。",
        "称谓、见礼、座次、赠礼、拒绝方式必须符合身份、地位、性别、年龄、职业与场合；不得写现代平等口吻或越礼行为。",
        "不得让角色做出其年龄/身份/职业不可能做出的社交行动，也不得在选项或对白中提供这类行动。",
    ]
    if age_rule:
        lines.append(age_rule)
    return "\n".join(lines)


def user_prompt(req: Any, fact_pack: Optional[FactPack] = None, locale: Any = "zh") -> str:
    """L2 + L3 + L4 + L7 + FactPack + 写作任务。"""

    loc = _normalize_locale(locale)
    parts: List[str] = []
    parts.append(_character_card(req, loc))
    parts.append(_relationship_card(req, loc))
    parts.append(_scene_card(req, loc))
    parts.append(_causal_block(req, loc))
    parts.append(_action_contract_block(req, loc))
    parts.append(_social_block(req, loc))
    c_hist = (getattr(req, "continuity", None) or {}).get("history") or []
    if c_hist:
        if loc == "en":
            parts.append("[RECENT WORLD EVENTS THAT TOUCHED THIS LIFE]\n" + "\n".join("- " + str(h.get("text", "")) for h in c_hist))
        else:
            parts.append("【近期天下事与自身处境】\n" + "\n".join("- " + str(h.get("text", "")) for h in c_hist) + "\n这些事已经改变了家境/身体/心境，必须在言行中体现，不得当成与你无关的新闻。")
    parts.append(_continuity_block(req, loc))
    parts.append(_memory_block(getattr(req, "memories", ()) or (), loc))

    fact_text = format_fact_pack(fact_pack)
    if fact_text:
        if loc == "zh":
            parts.append(
                "【事实包 · 唯一真相源 hash=%s】\n%s\n只能使用以上事实；不得新增人物、地点、数字或因果。"
                % (getattr(fact_pack, "hash", ""), fact_text)
            )
        else:
            parts.append(
                "[Fact Pack — single source of truth, hash=%s]\n%s\nUse only these facts; add no person, place, number, or cause."
                % (getattr(fact_pack, "hash", ""), fact_text)
            )

    if loc == "zh":
        parts.append(
            "【全上下文一致性 · 输出前自检】\n"
            "写完之前，逐句核对：年龄是否允许这个动作；地点是否与当前所在地一致；"
            "季节/天气/昼夜是否与当前环境一致；上一场结尾是否被机械复述；"
            "文中是否出现不在场的人被写成现场人物；正文是否与「本轮动作结果」相反。\n"
            "如发现矛盾，只改写矛盾句/短语，保留其余正文与段落；不得删去整段、不得另起无关场景。"
        )
    else:
        parts.append(
            "[FULL-CONTEXT COHERENCE — check before writing]\n"
            "Check every sentence against age, current place, season/weather/time of day, "
            "the ending of the previous scene, who is actually present, and this turn's deterministic action result.\n"
            "If a contradiction appears, rewrite only the contradictory clause; keep all other prose and paragraphs. "
            "Do not delete whole passages or switch to an unrelated scene."
        )

    scripted = list(getattr(req, "scripted_events", ()) or ())
    if scripted:
        if loc == "zh":
            lines = "\n".join(
                "- {}（game_year {}）：此事必发、不可改。" .format(
                    getattr(e, "title_zh", None) or (e.get("title") if isinstance(e, dict) else e),
                    getattr(e, "game_year", None) if not isinstance(e, dict) else e.get("gameYear"),
                )
                for e in scripted
            )
            parts.append(
                "【刚性史实 · 必发不可改】\n%s\n"
                "你可以写玩家如何自处、如何承受、如何选择，但不得阻止或改写这些宏观史实。" % lines
            )
        else:
            parts.append(
                "[Rigid History — inevitable]\n%s\n"
                "You may write how the player endures or chooses, but must not prevent or rewrite these events."
                % "\n".join(
                    "- {} (game_year {})".format(
                        getattr(e, "title_en", None) or (e.get("titleEn") if isinstance(e, dict) else e),
                        getattr(e, "game_year", None) if not isinstance(e, dict) else e.get("gameYear"),
                    )
                    for e in scripted
                )
            )

    hist = ((getattr(req, "continuity", None) or {}).get("historical") or {})
    if hist:
        if loc == "zh":
            events = "；".join(
                "{}{}".format(e.get("label", ""), e.get("title", ""))
                for e in (hist.get("events") or [])
            ) or "史料未载具体事件"
            parts.append(
                "【史实人物契约 · 最高优先级】\n"
                "此身是史书上的{}。史载生{}，卒{}。来源：{}。\n"
                "已知事件：{}\n"
                "必须严格遵循这些生卒、身份、家族、时代与已知事件；不得改写、提前、延后或写成相反结果。\n"
                "史书未载的日常、对话与细节可以合理推测，但必须符合其身份、地域、时代与已知生平，不得与任何已知事实冲突。"
                .format(
                    hist.get("name", "某人"),
                    hist.get("birthLabel", "不详"),
                    hist.get("deathLabel", "不详"),
                    hist.get("sourceRef", "史载"),
                    events,
                )
            )
        else:
            events = "; ".join(
                "{} {}".format(e.get("label", ""), e.get("title", ""))
                for e in (hist.get("events") or [])
            ) or "no detailed events recorded"
            parts.append(
                "[HISTORICAL PERSON CONTRACT — highest priority]\n"
                "This life is {}. Recorded: born {}, died {}. Source: {}.\n"
                "Known events: {}\n"
                "Follow the recorded birth, death, identity, family, era and events exactly; do not rewrite, advance, delay or reverse them.\n"
                "Unrecorded daily life and dialogue may be reasonably inferred, but must fit the person's identity, region, era and known life, and must not contradict any known fact."
                .format(
                    hist.get("name", "someone"),
                    hist.get("birthLabel", "unknown"),
                    hist.get("deathLabel", "unknown"),
                    hist.get("sourceRef", "historical record"),
                    events,
                )
            )

    contract = screen_contract(req, loc)
    # 提速：把目标场景压到 1–2 屏、整场 ≤800 字，显著缩短单次生成时长（仍远超过闸下限）。
    fast_total = min(int(contract["total"]), 800 if loc == "zh" else int(contract["total"]))
    if loc == "zh":
        parts.append(
            "请写这一场（%s）：约 1–2 屏，每屏一 beat、每屏 ≤%d 字、整场 ≤%d 字；"
            "结尾让玩家知道可以做什么。"
            % (scene_kind_label(getattr(req, "kind", ""), loc), contract["screen"], fast_total)
        )
    else:
        parts.append(
            "Write this scene (%s): about 1–2 screens, one beat per screen, at most %d words per screen; "
            "end with what the player may do."
            % (scene_kind_label(getattr(req, "kind", ""), loc), contract["screen"])
        )
    c = getattr(req, "continuity", None) or {}
    seed = c.get("scene_seed") or {}
    if seed.get("situation"):
        if loc == "zh":
            parts.append(
                "【此人的今日局面 · 必须从这一具体处境展开】\n{situation}\n可能的钩子：{hook}\n"
                "不要默认写成打水、买盐、母亲择菜这类通用日常；场景必须与这个人的年龄、家户、性格与这句话有关。"
                "若玩家此刻的动作是看、听、等，所见所闻必须从这个局面里来；不要泛泛写屋檐、井台、灶烟。"
                .format(situation=seed.get("situation", ""), hook=seed.get("hook", ""))
            )
        else:
            parts.append(
                "[THIS PERSON'S SITUATION TODAY — start from this concrete situation]\n%s\nPossible hook: %s\n"
                "Do not default to water-carrying, salt-buying or generic household chores; tie the scene to this person's age, household, character and this situation."
                "If the player is looking, listening or waiting, what they perceive must come from this situation, not generic eaves, wells or stove smoke."
                % (seed.get("situation", ""), seed.get("hook", ""))
            )
    action = c.get("action") or {}
    natural = c.get("natural") or {}
    if action and action.get("effects"):
        if loc == "zh":
            lines = [str(e.get("label", "")) for e in action.get("effects", []) if e.get("label")]
            parts.append(
                "【动作因果契约 · 最后检查，优先级高于其他场景细节】\n"
                "玩家刚刚做的是：{label}。\n结果：{effects}\n"
                "正文第一段必须先写这个动作本身发生；随后必须写它引起的直接后果：身体感觉、器物变化、在场人的反应、下一步。\n"
                "不得切到一件与这个动作无关的事；不得写成另一个人替玩家做了这件事；不得让结果没有发生。"
                .format(label=action.get("actionLabel") or "此身行止", effects="；".join(lines))
            )
        else:
            lines = [str(e.get("label", "")) for e in action.get("effects", []) if e.get("label")]
            parts.append(
                "[ACTION CAUSAL CONTRACT — FINAL, overrides other scene detail]\n"
                "The player just did: %s.\nResult: %s\n"
                "The first paragraph must show this action happening; the rest must show its direct consequences: body, objects, present people's reactions, and the next step.\n"
                "Do not cut to an unrelated household event; do not let someone else perform it; do not omit the result."
                % (action.get("actionLabel") or "an action", "; ".join(lines))
            )
    elif natural and natural.get("matchedActionId"):
        parts.append(
            "【受阻契约】玩家想做「{}」，但此刻不可行。正文必须写出阻挡，不得写成已经做成。"
            .format(natural.get("matchedAlias") or natural.get("matchedActionId"))
            if loc == "zh" else
            "[BLOCKED CONTRACT] The player tried '%s' but it is not possible now. Show the block; do not pretend success."
            % (natural.get("matchedAlias") or natural.get("matchedActionId"))
        )
    # 最后再压一次今日局面：它不是装饰，而是这场戏的发生地。
    if seed.get("situation"):
        if loc == "zh":
            parts.append(
                "【最后一道约束 · 今日局面】\n{situation}\n"
                "本场第一段就要落在这个局面里；动作（看/听/问/做）必须在这个局面中发生，不能先写两句动作再跳回打水、买盐、灶烟、屋檐这类通用日常。"
                .format(situation=seed.get("situation", ""))
            )
        else:
            parts.append(
                "[FINAL CONSTRAINT — THIS SITUATION]\n%s\n"
                "Open inside this situation; the action (look/listen/ask/do) must happen here, not as two generic lines followed by water, salt, stove smoke or eaves."
                % seed.get("situation", "")
            )
    absent = c.get("absent_family") or []
    if absent:
        names = "、".join("{}（{}）".format(p.get("name", ""), p.get("relation", "家人")) for p in absent if p.get("name"))
        if loc == "zh":
            parts.append(
                "【不在场家人 · 硬约束】\n{} 此刻不在 {}。\n"
                "不得让他们在本场出现、说话、被看见、被听见、递东西或参与任何现场互动。\n"
                "可以写“你想起他们”“你惦记他们”“你收到他们的信”，但那是记忆/书信，不是现场。\n"
                "场景中只能出现【在场名单】里的人。"
                .format(names, c.get("location") or "此地")
            )
        else:
            parts.append(
                "[ABSENT FAMILY — HARD CONSTRAINT]\n%s are not at %s now.\n"
                "They must not appear, speak, be seen, be heard, hand over anything, or take part in any on-scene interaction.\n"
                "You may write that the player remembers or misses them, or receives a letter — but never as a present scene.\n"
                "Only the present roster may appear."
                % (names, c.get("location") or "this place")
            )
    drama = c.get("drama") or {}
    if drama.get("question"):
        choices = drama.get("choices") or []
        if loc == "zh":
            opts = "；".join("【{}】{}".format(x.get("label", ""), x.get("hint", "")) for x in choices if x.get("label"))
            parts.append(
                "【命途 · 本场戏剧合同】\n问题：{q}\n赌注：{s}\n可选方向：{o}\n"
                "本场必须推进到这个抉择：让人物、细节、代价都围着它转；结尾让玩家自己选，不要替玩家选，也不要把结果写死。"
                .format(q=drama.get("question", ""), s=drama.get("stakes", ""), o=opts or "由玩家决定")
            )
        else:
            opts = "; ".join("[%s] %s" % (x.get("label", ""), x.get("hint", "")) for x in choices if x.get("label"))
            parts.append(
                "[FATE — SCENE DRAMATIC CONTRACT]\nQuestion: %s\nStakes: %s\nPossible directions: %s\n"
                "The scene must drive toward this choice; let the player decide at the end, never decide for them."
                % (drama.get("question", ""), drama.get("stakes", ""), opts or "player's own")
            )
    return "\n\n".join(part for part in parts if part)


def build_messages(
    req: Any,
    fact_pack: Optional[FactPack] = None,
    locale: Any = None,
) -> List[Dict[str, str]]:
    """构造 OpenAI 兼容 messages：system = L0/L1/L5/L6/L8；user = L2/L3/L4/L7/FactPack。"""

    loc = _normalize_locale(locale if locale is not None else getattr(req, "locale", "zh"))
    viewport = kn.Viewport(int(getattr(req, "viewport_width_px", 390) or 390))
    has_memory = bool(getattr(req, "memories", ()) or ())
    messages = [
        {
            "role": "system",
            "content": system_prompt(
                loc,
                viewport=viewport,
                with_memory=has_memory,
                era_tag=getattr(req, "era_tag", "pre_qin"),
                year_label=str(getattr(getattr(req, "world", None), "year_label", "") or ""),
            ),
        }
    ]
    if loc == "en":
        messages.append(
            {
                "role": "system",
                "content": "Language contract: write the entire reply in English only. "
                "Never output Chinese characters (Hanzi); transliterate names and places into pinyin.",
            }
        )
    messages.append(
        {
            "role": "system",
            "content": (
                "Continuity is mandatory: continue from the last scene, keep the same location and time, "
                "and let only the present roster appear or speak. Never teleport or invent an absent named person."
                if loc == "en"
                else "连续性强制：必须承接上一场，地点与时间不得跳变，只有在场者可以具名出现或说话；不得瞬移，不得捏造不在场人物。"
            ),
        }
    )
    messages.append({"role": "user", "content": user_prompt(req, fact_pack, loc)})
    return messages


def build_translation_messages(
    zh_text: str,
    req: Any,
    fact_pack: Optional[FactPack] = None,
    locale: Any = "en",
) -> List[Dict[str, str]]:
    """B 路线：中文成稿 → 英文重写（事实包对照，不新增事实）。"""

    loc = _normalize_locale(locale)
    viewport = kn.Viewport(int(getattr(req, "viewport_width_px", 390) or 390))
    system = system_prompt(
        loc,
        viewport=viewport,
        with_memory=bool(getattr(req, "memories", ()) or ()),
        era_tag=getattr(req, "era_tag", "pre_qin"),
        year_label=str(getattr(getattr(req, "world", None), "year_label", "") or ""),
    )
    fact_text = format_fact_pack(fact_pack)
    user = _join(
        [
            "[Translation Task]",
            "Rewrite the Chinese scene below into English under the same fact pack. Add no fact; remove no fact; keep screens, hooks and dialogue turns.",
            "[Fact Pack — single source of truth, hash=%s]" % getattr(fact_pack, "hash", ""),
            fact_text,
            "[Chinese source]",
            zh_text,
            "[Constraints] At most %d words per screen; no contractions; no modern words." % kn.screen_budget(viewport, "en"),
        ]
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


__all__ = [
    "L0_WORLD_EN",
    "L0_WORLD_ZH",
    "L1_ERA_EN",
    "L1_ERA_ZH",
    "L1_ERA_CHUNQIU_EN",
    "L1_ERA_CHUNQIU_ZH",
    "L1_ERA_WARRING_EN",
    "L1_ERA_WARRING_ZH",
    "L5_OUTPUT_EN",
    "L5_OUTPUT_ZH",
    "L6_SAFETY_EN",
    "L6_SAFETY_ZH",
    "L8_MEMORY_EN",
    "L8_MEMORY_ZH",
    "REGISTER_EN",
    "REGISTER_ZH",
    "SCENE_KIND_EN",
    "SCENE_KIND_ZH",
    "build_messages",
    "era_system_layer",
    "build_translation_messages",
    "format_fact_pack",
    "scene_kind_label",
    "screen_contract",
    "system_prompt",
    "user_prompt",
]
