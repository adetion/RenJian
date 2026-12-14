"""确定性模板叙事（Mock）：无 key / CI / 演示路径。

要求（task-18 与 docs/16 §7.3）：
- 按 ``SceneKind`` 生成 2–4 屏中文（英文同样可玩）；
- 每屏含时间、地点、一个人物、一个动作钩子；
- 每屏 ≤ 单屏预算（手机竖屏 300 字 / 200 words）；
- 完全确定性（同请求 → 同文本），不读随机数、不读时钟、不访问网络；
- 文本必须能过闸门 G1/G2/G5（无穿越词、无现代单位、无 AI 腔）。

``Narrator`` 在 ``req.mock=True`` 或 ``LlmUnavailable`` 时调用本模块；玩家永远
不会看到空场景或未过闸门的文本。
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, List

from jiazu_kernel import narrative as kn

DEFAULT_PERSON_ZH = "一个挑担的年轻人"
DEFAULT_PERSON_EN = "a young man with a carrying pole"

#: 场景类型 → 模板组
KIND_GROUPS: Dict[str, str] = {
    "daily": "daily",
    "conflict": "daily",
    "letter": "daily",
    "fast_forward": "daily",
    "ritual": "ritual",
    "court": "ritual",
    "chronicle": "ritual",
    "crisis": "crisis",
    "war": "crisis",
    "encounter": "encounter",
    "market": "encounter",
    "farewell": "encounter",
    "death": "death",
    "dream": "dream",
}


def _normalize_locale(locale: Any) -> str:
    return "en" if str(getattr(locale, "value", locale)).lower().startswith("en") else "zh"


def _stable_index(key: str, size: int) -> int:
    if size <= 1:
        return 0
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % size


def _scene_key(req: Any) -> str:
    command = getattr(req, "command", None)
    parts = [
        str(getattr(command, "request_id", "")),
        str(getattr(command, "raw_text", "")),
        str(getattr(getattr(req, "kind", ""), "value", getattr(req, "kind", ""))),
        str(getattr(req, "locale", "")),
    ]
    return "|".join(parts)


def _world_year_label(req: Any) -> str:
    world = getattr(req, "world", None)
    label = getattr(world, "year_label", "") if world is not None else ""
    return str(label or "王年未详")


def _place_name(req: Any) -> str:
    world = getattr(req, "world", None)
    location = getattr(world, "location", None) if world is not None else None
    return str(getattr(location, "name", "里门") if location is not None else "里门")


def _place_kind(req: Any) -> str:
    world = getattr(req, "world", None)
    location = getattr(world, "location", None) if world is not None else None
    return str(getattr(location, "kind", "邑") if location is not None else "邑")


def _weather(req: Any) -> str:
    world = getattr(req, "world", None)
    location = getattr(world, "location", None) if world is not None else None
    return str(getattr(location, "weather", "") or "") if location is not None else ""


def _person_zh(req: Any, fallback: str = DEFAULT_PERSON_ZH) -> str:
    nearby = getattr(req, "nearby", ()) or ()
    if nearby:
        display = getattr(nearby[0], "display_name", None)
        if display:
            return str(display)
        hint = getattr(nearby[0], "hint", None)
        if hint:
            return str(hint)
    return fallback


def _person_en(req: Any) -> str:
    nearby = getattr(req, "nearby", ()) or ()
    if nearby:
        display = str(getattr(nearby[0], "display_name", None) or "")
        hint = str(getattr(nearby[0], "hint", None) or "")
        label = display or hint
        # 英文线不混入中文专名：有中文就退化为半知描述（陌生人本就不给全名）
        if label and not re.search(r"[\u4e00-\u9fff]", label):
            return label
        kind = str(getattr(getattr(nearby[0], "kind", ""), "value", getattr(nearby[0], "kind", "")))
        if kind == "player":
            return "a stranger"
        return DEFAULT_PERSON_EN
    return DEFAULT_PERSON_EN


def _year_en(req: Any) -> str:
    label = _world_year_label(req)
    if "成王" in label:
        return "In the days of King Cheng"
    if "康王" in label:
        return "In the days of King Kang"
    if "昭王" in label:
        return "In the days of King Zhao"
    if "穆王" in label:
        return "In the days of King Mu"
    return "In the King's reign"


def _group(req: Any) -> str:
    kind = str(getattr(getattr(req, "kind", ""), "value", getattr(req, "kind", "")))
    return KIND_GROUPS.get(kind, "daily")


# ---------------------------------------------------------------------------
# 中文模板（每屏 ≤300 字；无穿越词/现代单位/AI 腔）
# ---------------------------------------------------------------------------


def _templates_zh(req: Any, group: str) -> List[str]:
    year = _world_year_label(req)
    cont = getattr(req, "continuity", None) or {}
    action = cont.get("action") or {}
    aid = str(action.get("actionId") or "")
    target = str(action.get("targetName") or "")
    seed = cont.get("scene_seed") or {}
    if aid in ("look", "listen", "smell", "watch_sky", "wait", "rest", "sleep") and seed.get("situation"):
        return [
            "%s，%s %s" % (year, _place_name(req), seed.get("situation", "")),
            "你%s，把眼前这件事看得更清楚了一点。%s" % ({"look": "看", "listen": "听", "smell": "闻", "watch_sky": "望天", "wait": "等", "rest": "歇", "sleep": "睡"}.get(aid, "看"), seed.get("hook", "") or "总得先做一个决定。"),
            "屋里屋外都安静了一瞬。你没有立刻动，心里却已经开始算：这一步出去，下一步会落在哪里。",
        ]
    if aid in ("salute", "greet", "comfort", "ask"):
        verb = {"salute": "请安", "greet": "招呼", "comfort": "劝慰", "ask": "问话"}.get(aid, "说话")
        return [
            "你向%s行了一礼，把%s说出口。%s停了手里的活，抬眼看你。\n屋里有灶灰和潮土的气味，谁也没有先坐下。" % (target or "屋里的人", verb, target or "对方"),
            "%s应了一声，声音不高。你从这一声里听出些疲惫，也听出些别的。\n她把手里的东西放下，等你把话说完。" % (target or "对方"),
            "你站着，把该说的说完；不该说的，留在了喉咙里。\n檐下的水滴了一下，又一下。",
        ]
    if aid == "farm":
        return [
            "你挽起裤脚下了田。泥从脚趾缝里挤出来，凉，又软。\n日头在背上，锄头起落，土翻开时有一股腥气。",
            "你做到腰背发酸，才在地头坐下。远处有人赶着牛过去，铃声很轻。\n田里的草还没有除尽。",
            "你看了看自己的手：掌心红了一片。\n这一日的力气，已经落在土里了。",
        ]
    if aid == "market_go":
        return [
            "你走进市集，人声和牲口气味一起涌过来。\n摊上的粟、盐、麻布摆得很密，价钱写在木牌上，或只挂在摊主嘴边。",
            "有人招呼你看货，有人只是看着你。\n你把手里的贝数了一遍，又数了一遍。",
            "你从市集出来，日头偏西。\n买下的东西不重，路却比来时长。",
        ]
    if aid in ("read", "practice"):
        verb = "读" if aid == "read" else "写"
        return [
            "你把简展开，就着门缝的光%s。\n简上的字有些已经磨淡，要凑近才看得清。" % verb,
            "读了一阵，屋里的声音渐渐远了。\n你停下来，发现自己的手指在简边压出了一道印。",
            "你把简收好。\n有些字记住了，有些还留在简上。",
        ]
    if aid == "cook":
        other = "母亲" if cont.get("at_home") else "同灶的人"
        return [
            "你到灶前生火。烟先起来，火才慢慢旺。\n锅里的水响了，你把粟倒进去，用勺慢慢搅。",
            "%s在门口看了一眼，没有进来。\n饭香出来的时候，屋里的人都不说话了。" % other,
            "你把饭盛出来，先给长辈。\n锅底还剩一点，你刮了刮。",
        ]
    if aid == "fetch_water":
        return [
            "你挑着担子去井边。井绳勒进掌心，水桶碰在井壁上，声音很闷。\n回来的路比去时沉。",
            "你把水倒进缸里，缸底的声音变了。\n母亲说了一句“够了”，你才把扁担放下。",
        ]
    if aid == "cut_wood":
        return [
            "你上山砍柴。斧头落下去，木屑溅在鞋面上。\n捆柴的时候，手指被树皮划了一道。",
            "你背着柴回来，肩头压出一道红印。\n灶间的人接过柴，说正好。",
        ]
    if aid == "look":
        from .mock_daily import render_daily_zh

        daily = render_daily_zh(req)
        if daily:
            return daily
        return [
            "你抬眼四望。%s的屋檐下挂着经年的灰，井台边有一串湿脚印。" % _place_name(req),
            "风从门缝里过，带来一点灶烟和土腥气。\n远处有人说话，听不真切。",
        ]
    if aid in ("sleep", "wait", "rest"):
        return [
            "你躺下，听见外面的声音一点点低下去。\n草席有些潮，翻了个身，才找到一块干的地方。",
            "夜很长。你醒了一次，又睡过去。\n再睁眼时，天光已经从门缝里进来了。",
        ]
    year = _world_year_label(req)
    place = _place_name(req)
    weather = _weather(req)
    person = _person_zh(req)

    if group == "death":
        return [
            "%s，日头偏西。%s的风停了。父亲躺在席上，手放在被外，指节是凉的。母亲把陶罐里的水一点点喂给他，水从嘴角流下来。\n枕边有一枚磨得发亮的贝。" % (year, place),
            "他没有再睁眼。母亲伸手把贝放进他掌心，合上他的手指。檐下的铜铃响了一下，又静了。\n母亲低声说：「去把里正请来。」",
        ]
    if group == "ritual":
        return [
            "%s，册命在%s宗庙的东厢。日头从门缝里斜进来，照见铜鼎上的一层薄灰。父亲跪在席上，双手举着玉圭。\n太史展开一卷简，念了第一句。" % (year, place),
            "你站在最外的门槛内，只能看见父亲的背，和那卷简的下端。简上的字你不认得，只认得一个「井」字。\n父亲把圭举得更高，额头碰到席。",
            "太史念完，父亲叩了三次头。你数得很清楚，因为每一次，那卷简的一角都会抖一下。\n母亲在你身后轻轻按了一下你的肩。",
        ]
    if group == "crisis":
        return [
            "%s，入夏以后，%s的井边浮着一层绿。邻家的狗在夜里叫了半宿，天亮时不出声了。%s的土是干的。\n祖母掀开陶罐，看了看罐底。" % (year, place, place),
            "邑中传话说，粟一石要两朋贝。里门外的席上躺着一个人，脸上盖着草席。\n祖母问：「今年还够吃到麦熟么？」",
            "父亲把最后半升粟倒进陶罐，没有再添。他把罐口封好，搬到床底下。\n母亲站在门口，没有进来。",
        ]
    if group == "encounter":
        return [
            "%s，%s的%s里，%s放下担子歇脚。他的鞋上全是泥，腰里别着一把旧刀。\n他抬眼看你一下，又低下头。" % (year, place, _place_kind(req), person),
            "他开口问路，口音不是本邑的。你说了一半，他替你接了下半句。\n他把担子换了个肩，等你再说。",
            "临别时他从怀里摸出一枚贝，放在你手心，说下回还从这里过。\n母亲在后面叫你的名字。",
        ]
    if group == "dream":
        return [
            "%s，%s的夜里。你梦见一道墙。墙不高，墙根有一块被雨水冲出凹槽的石头。\n你伸手去摸，只摸到草。醒来时天还没亮，枕边是湿的。" % (year, place),
            "早饭时你说起那道墙。祖母停了停，说那是祖上托的梦，祖宗认得回家的路。\n她从柜底摸出一枚旧玉玦，放进你手里。",
        ]
    # daily：优先用 576 个“场景 × 人设 × 细节”模板，不再固定打水/买盐。
    from .mock_daily import render_daily_zh

    daily = render_daily_zh(req)
    if daily:
        return daily
    return [
        "%s，%s的槐树落了一地细花。灶间有人低声说话，见你进来就停了。" % (year, place),
        "桌上放着一件不属于这个时辰的东西。你看了它一会儿，没有人先开口。",
        "你伸手把它挪开，指腹沾了点灰。院外有脚步过去，没有停。",
    ]


# ---------------------------------------------------------------------------
# 英文模板（每屏 ≤200 words；无缩写、无现代词、无 past life 直述）
# ---------------------------------------------------------------------------


def _templates_en(req: Any, group: str) -> List[str]:
    person = _person_en(req)
    year_en = _year_en(req)

    if group == "death":
        return [
            "%s. Toward evening the wind over the settlement fell. Your father lay on the mat, his hand outside the quilt, the knuckles cold. Your mother fed him water from a clay jar, a little at a time; it ran from the corner of his mouth.\nA worn cowrie lay by the pillow." % year_en,
            "He did not open his eyes again. Your mother put the cowrie into his palm and closed his fingers. The bronze bell under the eaves rang once, then was still.\nShe said, low: \"Go and fetch the warden.\"",
        ]
    if group == "ritual":
        return [
            "%s. The investiture was held in the eastern chamber of the ancestral hall. The sun came slantwise through the door-crack and lay on a thin film of dust upon the bronze ding. Your father knelt on the mat, the jade gui held up in both hands.\nThe Grand Scribe unrolled a bundle of slips and read the first line." % year_en,
            "You stood at the far threshold and could see only your father's back and the lower edge of the bundle. You did not know the characters, save one: jing, for your own clan-name.\nYour father lifted the gui higher, and his forehead touched the mat.",
            "When the reading ended your father bowed three times. You counted each bow, because at every one the corner of the bundle trembled.\nYour mother pressed your shoulder from behind.",
        ]
    if group == "crisis":
        return [
            "%s. After the summer began, a green film floated on the well water. The neighbour's dog barked half the night and was silent at dawn. The earth of the settlement was dry.\nYour grandmother lifted the lid of the clay jar and looked at the bottom." % year_en,
            "Word went round the settlement that a measure of millet now cost two strings of cowries. A man lay on a mat outside the ward gate, his face covered with straw.\nYour grandmother asked: \"Will what we have last until the wheat is ripe?\"",
            "Your father poured the last half-measure of millet into the jar and did not add more. He sealed the mouth and carried it under the bed.\nYour mother stood in the doorway and did not come in.",
        ]
    if group == "encounter":
        return [
            "%s. In the market of the settlement, %s set down his load to rest. His shoes were caked with mud and an old knife hung at his waist.\nHe glanced at you once, then looked down." % (year_en, person),
            "He asked the way, and his speech was not of this settlement. You told him half of it, and he finished the other half for you.\nHe shifted the pole to his other shoulder and waited.",
            "At parting he took a cowrie from his coat and put it in your palm, saying he would pass this way again.\nYour mother called your name from behind.",
        ]
    if group == "dream":
        return [
            "%s. In the night you dreamed of a wall. It was not high, and at its foot lay a stone hollowed by rain.\nYou reached to touch it and found only grass. When you woke it was still dark, and the pillow was wet." % year_en,
            "At breakfast you spoke of the wall. Your grandmother paused and said it was a dream sent by the ancestors, who know the road home.\nShe took an old jade ring from the bottom of the chest and put it in your hand.",
        ]
    return [
        "%s. The rain fell all night over the settlement, and the earth by the well was soft. Your mother poured the last measure of millet into the clay jar and scraped the bottom.\nShe pushed the jar toward you." % year_en,
        "\"Go to the settlement today,\" your mother said, \"and trade for salt.\" She folded a piece of cloth and put it in your coat. How much millet remained, she did not say.\nThe bronze bell under the eaves rang once.",
        "You stood inside the threshold and watched the road beyond the ward gate shine with rain. A neighbour passed with a carrying pole, his steps light.\nThe drum at the ward gate sounded once.",
    ]


# ---------------------------------------------------------------------------
# 对外 API
# ---------------------------------------------------------------------------


def mock_screens(req: Any, locale: Any = None) -> List[str]:
    """生成 2–4 屏确定性模板文本（已按视口预算截断）。"""

    loc = _normalize_locale(locale if locale is not None else getattr(req, "locale", "zh"))
    group = _group(req)
    templates = _templates_zh(req, group) if loc == "zh" else _templates_en(req, group)
    viewport = kn.Viewport(int(getattr(req, "viewport_width_px", 390) or 390))
    cap = kn.screen_budget(viewport, loc)

    screens: List[str] = []
    for template in templates:
        text = template.strip()
        if kn.weight(text, loc) <= cap:
            screens.append(text)
        else:  # 模板本身绝不应超预算；保险起见交给 split_screens 兜底
            screens.extend(kn.split_screens(text, viewport, loc))
    return [s for s in screens if s.strip()]


def render_mock_text(req: Any, locale: Any = None) -> str:
    """把模板屏拼成一段可过闸门检查的文本（屏之间空行）。"""

    return "\n\n".join(mock_screens(req, locale))


def mock_scene_summary(req: Any, locale: Any = None) -> Dict[str, Any]:
    """供测试/调试：模板元信息（不含正文）。"""

    loc = _normalize_locale(locale if locale is not None else getattr(req, "locale", "zh"))
    screens = mock_screens(req, loc)
    return {
        "locale": loc,
        "group": _group(req),
        "screens": len(screens),
        "chars": sum(kn.weight(s, loc) for s in screens),
    }


__all__ = [
    "DEFAULT_PERSON_EN",
    "DEFAULT_PERSON_ZH",
    "KIND_GROUPS",
    "mock_scene_summary",
    "mock_screens",
    "render_mock_text",
]
