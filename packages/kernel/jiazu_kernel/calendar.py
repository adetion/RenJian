"""历法显示：西周王年 / 时代粗分 / 公元纪年换算（P0 简化版）。

口径（docs/01.3 + docs/16 §2）：
- ``game_year 0`` = 西周元年 ≈ 公元前 1046 年（武王克商）。
- ``calendar_year = game_year - 1046``（连续索引，可能为负；负 = 公元前）。
- **展示层永不出「公元 0 年」**：内部连续索引 0 对应公元 1 年，展示时 +1 修正；
  索引 −1 = 公元前 1 年。即内部索引只是便于线性换算，不是天文纪年。
- 西周王年表为**〔推定〕**：诸王在位年数采通行约数，且各王年数合计（266 年）略少于
  西周实际跨年（前 1046–前 771 = 275 年），故西周末年有约 10 年标记为「王年未详」。
  本模块只负责**显示**，不承担考据权威；数据以 docs/01 为准，改动需同步。

本模块纯函数、无 I/O；一切输入为世界历游戏秒（自 gy 0-01-01 00:00 起算）。
"""

from __future__ import annotations

import operator
from typing import Optional, Tuple, Union

from . import balance
from .reigns import to_reigns
from .contracts import GameTime, Locale

__all__ = [
    "GAME_DAYS_PER_YEAR",
    "GAME_SECONDS_PER_GAME_DAY",
    "GAME_SECONDS_PER_GAME_YEAR",
    "GAME_YEAR_ZERO_CALENDAR_YEAR",
    "ZHOU_KINGS",
    "PERIODS",
    "calendar_year_label",
    "calendar_year_of",
    "date_label",
    "day_of_month",
    "day_of_year_of",
    "dynasty_label",
    "era_tag_of",
    "format_calendar_year",
    "game_seconds_of",
    "game_year_of",
    "month_of",
    "season_label",
    "solar_term_label",
    "year_label",
    "zh_day",
    "zh_number",
]

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

GAME_SECONDS_PER_GAME_DAY: int = 86_400
GAME_DAYS_PER_YEAR: float = balance.GAME_DAYS_PER_YEAR          # 365.2425（儒略年）
GAME_SECONDS_PER_GAME_YEAR: int = 31_556_952                    # 365.2425 × 86400，恰为整数
GAME_YEAR_ZERO_CALENDAR_YEAR: int = balance.GAME_YEAR_ZERO_CALENDAR_YEAR  # -1046
MONTHS_PER_GAME_YEAR: int = 12
GAME_DAYS_PER_MONTH: float = GAME_DAYS_PER_YEAR / MONTHS_PER_GAME_YEAR
GAME_DAYS_PER_SEASON: float = GAME_DAYS_PER_YEAR / 4.0
GAME_DAYS_PER_SOLAR_TERM: float = GAME_DAYS_PER_YEAR / 24.0

# 西周王年表〔推定〕：(起始 game_year, 结束 game_year（含）, 中文, 英文)
# 与 01.3 的「game_year 0 = 前 1046」对齐；示例表允许简化，但区间必须首尾相接、无重叠。
ZHOU_KINGS: Tuple[Tuple[int, int, str, str], ...] = (
    (0, 3, "武王", "King Wu"),
    (4, 25, "成王", "King Cheng"),
    (26, 50, "康王", "King Kang"),
    (51, 69, "昭王", "King Zhao"),
    (70, 124, "穆王", "King Mu"),
    (125, 136, "共王", "King Gong"),
    (137, 144, "懿王", "King Yih"),
    (145, 150, "孝王", "King Xiao"),
    (151, 157, "夷王", "King Yi"),
    (158, 194, "厉王", "King Li"),
    (195, 208, "共和", "Gonghe Regency"),
    (209, 254, "宣王", "King Xuan"),
    (255, 265, "幽王", "King You"),
)

# 时代粗分〔推定〕：(起始 game_year, 结束 game_year（含，None=至今）, 中文, 英文)
# 西周段结束于 gy 275（前 771），春秋始于 gy 276（前 770），与「前 1046 = gy 0」线性对齐。
PERIODS: Tuple[Tuple[int, Optional[int], str, str], ...] = (
    (0, 275, "西周", "Western Zhou"),
    (276, 570, "春秋", "Spring and Autumn"),
    (571, 824, "战国", "Warring States"),
    (825, 840, "秦", "Qin"),
    (841, 1070, "西汉", "Western Han"),
    (1071, 1265, "东汉", "Eastern Han"),
    (1266, 1325, "三国", "Three Kingdoms"),
    (1326, 1465, "两晋", "Jin"),
    (1466, 1635, "南北朝", "Northern and Southern Dynasties"),
    (1636, 1663, "隋", "Sui"),
    (1664, 1953, "唐", "Tang"),
    (1954, 2005, "五代十国", "Five Dynasties and Ten Kingdoms"),
    (2006, 2325, "宋辽金西夏", "Song-Liao-Jin-Western Xia"),
    (2326, 2413, "元", "Yuan"),
    (2414, 2690, "明", "Ming"),
    (2691, 2957, "清", "Qing"),
    (2958, 2995, "中华民国", "Republic of China"),
    (2996, None, "现代", "Modern"),
)

_SEASONS_ZH: Tuple[str, ...] = ("春", "夏", "秋", "冬")
_SEASONS_EN: Tuple[str, ...] = ("Spring", "Summer", "Autumn", "Winter")

# 二十四节气〔推定〕：把 game_year 起点粗定为「立春」，仅用于展示，不做历法推算。
_SOLAR_TERMS_ZH: Tuple[str, ...] = (
    "立春", "雨水", "惊蛰", "春分", "清明", "谷雨",
    "立夏", "小满", "芒种", "夏至", "小暑", "大暑",
    "立秋", "处暑", "白露", "秋分", "寒露", "霜降",
    "立冬", "小雪", "大雪", "冬至", "小寒", "大寒",
)
_SOLAR_TERMS_EN: Tuple[str, ...] = (
    "Beginning of Spring", "Rain Water", "Awakening of Insects", "Spring Equinox",
    "Clear and Bright", "Grain Rain", "Beginning of Summer", "Grain Buds",
    "Grain in Ear", "Summer Solstice", "Minor Heat", "Major Heat",
    "Beginning of Autumn", "End of Heat", "White Dew", "Autumn Equinox",
    "Cold Dew", "Frost Descent", "Beginning of Winter", "Minor Snow",
    "Major Snow", "Winter Solstice", "Minor Cold", "Major Cold",
)

_MONTHS_ZH: Tuple[str, ...] = (
    "正月", "二月", "三月", "四月", "五月", "六月",
    "七月", "八月", "九月", "十月", "十一月", "十二月",
)

_HANZI_DIGITS: Tuple[str, ...] = ("零", "一", "二", "三", "四", "五", "六", "七", "八", "九")

UNKNOWN_REGNAL_ZH = "王年未详"
UNKNOWN_REGNAL_EN = "regnal year unknown"


# ---------------------------------------------------------------------------
# 输入归一 / 校验
# ---------------------------------------------------------------------------


def _to_game_seconds(value: Union[int, GameTime]) -> int:
    """接受整数游戏秒或 ``contracts.GameTime``（两者都用世界历游戏秒）。"""
    if isinstance(value, GameTime):
        return value.game_seconds
    if isinstance(value, bool):
        raise TypeError("时间参数不能是 bool")
    try:
        return operator.index(value)
    except TypeError:
        raise TypeError(
            f"时间参数必须是世界历游戏秒（int）或 GameTime，收到 {type(value).__name__}"
        )


def _normalize_locale(locale: Union[str, Locale]) -> str:
    if isinstance(locale, Locale):
        return locale.value
    if locale in ("zh", "en"):
        return str(locale)
    raise ValueError(f"locale 只能是 'zh' 或 'en'，收到 {locale!r}")


def _king_for(game_year: int) -> Optional[Tuple[int, int, str, str]]:
    for start, end, name_zh, name_en in ZHOU_KINGS:
        if start <= game_year <= end:
            return start, end, name_zh, name_en
    return None


def _period_for(game_year: int) -> Optional[Tuple[int, Optional[int], str, str]]:
    for start, end, name_zh, name_en in PERIODS:
        if game_year >= start and (end is None or game_year <= end):
            return start, end, name_zh, name_en
    return None


# ---------------------------------------------------------------------------
# 基本换算
# ---------------------------------------------------------------------------


def game_year_of(game_seconds: Union[int, GameTime]) -> int:
    """世界历游戏秒 → game_year（整数，用整数除法，不受浮点误差影响）。"""
    return _to_game_seconds(game_seconds) // GAME_SECONDS_PER_GAME_YEAR


def day_of_year_of(game_seconds: Union[int, GameTime]) -> float:
    """世界历游戏秒 → 该年内的第几天（0.0 起算的 float）。"""
    seconds = _to_game_seconds(game_seconds)
    year = seconds // GAME_SECONDS_PER_GAME_YEAR
    remain = seconds - year * GAME_SECONDS_PER_GAME_YEAR
    return remain / GAME_SECONDS_PER_GAME_DAY


def game_seconds_of(game_year: int, day_of_year: float = 0.0) -> int:
    """(game_year, 年内第几天) → 世界历游戏秒。"""
    year = operator.index(game_year)
    day = float(day_of_year)
    if not 0.0 <= day < GAME_DAYS_PER_YEAR:
        raise ValueError(
            f"day_of_year 必须落在 [0, {GAME_DAYS_PER_YEAR})，收到 {day_of_year!r}"
        )
    return year * GAME_SECONDS_PER_GAME_YEAR + int(round(day * GAME_SECONDS_PER_GAME_DAY))


def calendar_year_of(game_year: int) -> int:
    """game_year → 连续公元索引（= game_year - 1046；负值 = 公元前）。"""
    return operator.index(game_year) + GAME_YEAR_ZERO_CALENDAR_YEAR


def format_calendar_year(calendar_year: int, locale: Union[str, Locale] = "zh") -> str:
    """把连续公元索引格式化为「前 1046 年」/「公元 1 年」/英文 BCE、CE。

    展示层永不出「公元 0 年」：索引 0 → 公元 1 年，索引 −1 → 公元前 1 年。
    """
    index = operator.index(calendar_year)
    lang = _normalize_locale(locale)
    if index <= -1:
        year = -index
        return f"前{year}年" if lang == "zh" else f"{year} BCE"
    # 连续索引 0 对应公元 1 年（历法无 0 年）
    year = index + 1
    if lang == "zh":
        return "公元元年" if year == 1 else f"公元{year}年"
    return "1 CE" if year == 1 else f"{year} CE"


def calendar_year_label(game_year: int, locale: Union[str, Locale] = "zh") -> str:
    """game_year → 公元纪年显示（如「前1046年」/「公元2026年」）。"""
    return format_calendar_year(calendar_year_of(game_year), locale)


# ---------------------------------------------------------------------------
# 中文数字 / 月日
# ---------------------------------------------------------------------------


def zh_number(n: int) -> str:
    """0–99 的中文数字（用于王年、月份等；超过 99 明确报错，避免静默错写）。"""
    value = operator.index(n)
    if not 0 <= value <= 99:
        raise ValueError(f"zh_number 目前只支持 0–99，收到 {n!r}")
    if value < 10:
        return _HANZI_DIGITS[value]
    tens, ones = divmod(value, 10)
    prefix = "十" if tens == 1 else _HANZI_DIGITS[tens] + "十"
    return prefix + (_HANZI_DIGITS[ones] if ones else "")


def zh_day(n: int) -> str:
    """1–31 的中文日名（初一…初十、十一…十九、二十、廿一…廿九、三十、三十一）。"""
    value = operator.index(n)
    if not 1 <= value <= 31:
        raise ValueError(f"zh_day 只支持 1–31，收到 {n!r}")
    if value <= 10:
        return "初" + zh_number(value)
    if value < 20:
        return "十" + zh_number(value - 10)
    if value == 20:
        return "二十"
    if value < 30:
        return "廿" + zh_number(value - 20)
    return zh_number(value)


def month_of(game_seconds: Union[int, GameTime]) -> int:
    """游戏月（1–12，每月 365.2425/12 日）。"""
    doy = day_of_year_of(game_seconds)
    return int(doy // GAME_DAYS_PER_MONTH) + 1


def day_of_month(game_seconds: Union[int, GameTime]) -> int:
    """游戏月内的第几日（1–31）。"""
    doy = day_of_year_of(game_seconds)
    month_index = int(doy // GAME_DAYS_PER_MONTH)
    return int(doy - month_index * GAME_DAYS_PER_MONTH) + 1


# ---------------------------------------------------------------------------
# 王年 / 朝代 / 季节 / 节气
# ---------------------------------------------------------------------------


def dynasty_label(game_seconds: Union[int, GameTime], locale: Union[str, Locale] = "zh") -> str:
    """时代粗分（超出任何分期时返回「王年未详」/「unknown era」）。"""
    year = game_year_of(game_seconds)
    lang = _normalize_locale(locale)
    period = _period_for(year)
    if period is None:
        return UNKNOWN_REGNAL_ZH if lang == "zh" else "unknown era"
    return period[2] if lang == "zh" else period[3]


#: 时代档位（docs C6 / 05.9）：用于叙事闸门与语体档，不是史学分期的替代
_ERA_BOUNDS: Tuple[Tuple[int, Optional[int], str], ...] = (
    (0, 824, "pre_qin"),
    (825, 1465, "han_wei"),
    (1466, 2324, "tang_song"),
    (2325, 2957, "ming_qing"),
    (2958, None, "modern"),
)


def era_tag_of(game_seconds: Union[int, GameTime]) -> str:
    """世界历 → 叙事时代档位（pre_qin/han_wei/tang_song/ming_qing/modern）。"""
    year = game_year_of(game_seconds)
    for start, end, tag in _ERA_BOUNDS:
        if year >= start and (end is None or year <= end):
            return tag
    return "pre_qin"


def year_label(game_seconds: Union[int, GameTime], locale: Union[str, Locale] = "zh") -> str:
    """显示年标签：西周王年内给「成王三年」；其余按朝代粗分（王年未详）。"""
    year = game_year_of(game_seconds)
    lang = _normalize_locale(locale)
    king = _king_for(year)
    if king is not None:
        start, _end, name_zh, name_en = king
        regnal_year = year - start + 1
        if lang == "zh":
            return f"{name_zh}{'元年' if regnal_year == 1 else zh_number(regnal_year) + '年'}"
        return f"{name_en}, Year {regnal_year}"
    reign = reign_label(game_seconds, lang)
    if reign is not None:
        return reign
    period = _period_for(year)
    if period is not None:
        name_zh, name_en = period[2], period[3]
        return f"{name_zh}（{UNKNOWN_REGNAL_ZH}）" if lang == "zh" else f"{name_en} ({UNKNOWN_REGNAL_EN})"
    return UNKNOWN_REGNAL_ZH if lang == "zh" else "unknown regnal year"


def season_label(game_seconds: Union[int, GameTime], locale: Union[str, Locale] = "zh") -> str:
    """四时粗分（春/夏/秋/冬；以 game_year 起点为春分附近，仅展示用〔推定〕）。"""
    index = int(day_of_year_of(game_seconds) // GAME_DAYS_PER_SEASON)
    index = min(index, 3)
    return _SEASONS_ZH[index] if _normalize_locale(locale) == "zh" else _SEASONS_EN[index]


def solar_term_label(game_seconds: Union[int, GameTime], locale: Union[str, Locale] = "zh") -> str:
    """二十四节气粗分〔推定〕（把 game_year 起点定为立春，仅展示用）。"""
    index = int(day_of_year_of(game_seconds) // GAME_DAYS_PER_SOLAR_TERM)
    index = min(index, 23)
    return _SOLAR_TERMS_ZH[index] if _normalize_locale(locale) == "zh" else _SOLAR_TERMS_EN[index]


def date_label(game_seconds: Union[int, GameTime], locale: Union[str, Locale] = "zh") -> str:
    """日期标签：年 + 月 + 日；英文为 Year + Month/Day。"""
    lang = _normalize_locale(locale)
    month = month_of(game_seconds)
    day = day_of_month(game_seconds)
    if lang == "zh":
        return f"{year_label(game_seconds, 'zh')} {_MONTHS_ZH[month - 1]}{zh_day(day)}"
    return f"{year_label(game_seconds, 'en')} · Month {month}, Day {day}"

# ---------------------------------------------------------------------------
# 四层时间：年号纪年（Ming/Qing 已考订的常用年号）
# game_year = 公元年 + 1046；起始年为元年。
# ---------------------------------------------------------------------------
REIGNS: Tuple[Tuple[int, int, str, str, str, str], ...] = (
    # (start_gy, end_gy, dynasty_zh, reign_zh, dynasty_en, reign_en)
    (2414, 2444, "明", "洪武", "Ming", "Hongwu"),
    (2445, 2446, "明", "建文", "Ming", "Jianwen"),
    (2449, 2470, "明", "永乐", "Ming", "Yongle"),
    (2470, 2470, "明", "洪熙", "Ming", "Hongxi"),
    (2472, 2481, "明", "宣德", "Ming", "Xuande"),
    (2482, 2495, "明", "正统", "Ming", "Zhengtong"),
    (2496, 2503, "明", "景泰", "Ming", "Jingtai"),
    (2504, 2510, "明", "天顺", "Ming", "Tianshun"),
    (2511, 2533, "明", "成化", "Ming", "Chenghua"),
    (2534, 2551, "明", "弘治", "Ming", "Hongzhi"),
    (2552, 2567, "明", "正德", "Ming", "Zhengde"),
    (2568, 2612, "明", "嘉靖", "Ming", "Jiajing"),
    (2613, 2618, "明", "隆庆", "Ming", "Longqing"),
    (2619, 2665, "明", "万历", "Ming", "Wanli"),
    (2666, 2666, "明", "泰昌", "Ming", "Taichang"),
    (2667, 2673, "明", "天启", "Ming", "Tianqi"),
    (2674, 2689, "明", "崇祯", "Ming", "Chongzhen"),
    (2690, 2707, "清", "顺治", "Qing", "Shunzhi"),
    (2708, 2768, "清", "康熙", "Qing", "Kangxi"),
    (2769, 2781, "清", "雍正", "Qing", "Yongzheng"),
    (2782, 2841, "清", "乾隆", "Qing", "Qianlong"),
    (2842, 2866, "清", "嘉庆", "Qing", "Jiaqing"),
    (2867, 2896, "清", "道光", "Qing", "Daoguang"),
    (2897, 2907, "清", "咸丰", "Qing", "Xianfeng"),
    (2908, 2920, "清", "同治", "Qing", "Tongzhi"),
    (2921, 2954, "清", "光绪", "Qing", "Guangxu"),
    (2955, 2957, "清", "宣统", "Qing", "Xuantong"),
)


REIGNS = REIGNS + to_reigns()


def reign_label(game_seconds: Union[int, GameTime], locale: Union[str, Locale] = "zh") -> Optional[str]:
    """年号纪年；没有考订年号时返回 None（调用方继续使用阶段/公元）。"""
    year = game_year_of(game_seconds)
    lang = _normalize_locale(locale)
    best = None
    for row in REIGNS:
        start, end = row[0], row[1]
        if start <= year <= end and (best is None or start > best[0]):
            best = row
    if best is not None:
        start, _end, reign_zh, _dyn_zh, reign_en, _dyn_en = best[0], best[1], best[3], best[2], best[5], best[4]
        n = year - start + 1
        if lang == "zh":
            return f"{reign_zh}{'元年' if n == 1 else zh_number(n) + '年'}"
        return f"{reign_en}, Year {n}"
    return None


def four_layer_label(game_seconds: Union[int, GameTime], locale: Union[str, Locale] = "zh") -> dict:
    """四层时间：纪元/朝代/阶段/年号。阶段由 API 层叠加。"""
    year = game_year_of(game_seconds)
    lang = _normalize_locale(locale)
    era = "第一纪元" if lang == "zh" else "First Epoch"
    period = _period_for(year)
    dynasty = (period[2] if lang == "zh" else period[3]) if period else (UNKNOWN_REGNAL_ZH if lang == "zh" else "unknown era")
    r = reign_label(game_seconds, lang)
    return {
        "era": era,
        "dynasty": dynasty,
        "year": year,
        "reign": r or year_label(game_seconds, lang),
        "reignVerified": bool(r),
    }
