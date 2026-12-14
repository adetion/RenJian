"""calendar.py 回归测试：西周王年、时代粗分、公元纪年、月日与中英格式。

口径（docs/01.3 + docs/16 §2）：game_year 0 = 公元前 1046 年；
calendar_year = game_year - 1046；展示层永不出「公元 0 年」。
"""

from __future__ import annotations

import pytest

from jiazu_kernel.calendar import (
    GAME_DAYS_PER_YEAR,
    GAME_SECONDS_PER_GAME_DAY,
    GAME_SECONDS_PER_GAME_YEAR,
    PERIODS,
    ZHOU_KINGS,
    calendar_year_label,
    calendar_year_of,
    date_label,
    day_of_month,
    day_of_year_of,
    dynasty_label,
    format_calendar_year,
    game_seconds_of,
    game_year_of,
    month_of,
    season_label,
    solar_term_label,
    year_label,
    zh_day,
    zh_number,
)
from jiazu_kernel.contracts import GameTime


# ---------------------------------------------------------------------------
# 年 → 游戏秒 / 反向
# ---------------------------------------------------------------------------


def test_game_year_length_is_integral_seconds() -> None:
    """365.2425 × 86400 恰为整数，历法换算可全程整数运算、无浮点漂移。"""
    assert GAME_SECONDS_PER_GAME_YEAR == 31_556_952
    assert GAME_SECONDS_PER_GAME_YEAR == int(GAME_DAYS_PER_YEAR * GAME_SECONDS_PER_GAME_DAY)


def test_game_year_roundtrip() -> None:
    for year in (0, 1, 3, 6, 124, 265, 275, 1000, 2100, 3072):
        seconds = game_seconds_of(year)
        assert game_year_of(seconds) == year
        assert day_of_year_of(seconds) == pytest.approx(0.0)


def test_day_of_year_roundtrip() -> None:
    for day in (0.0, 1.0, 123.5, 364.0):
        seconds = game_seconds_of(5, day)
        assert day_of_year_of(seconds) == pytest.approx(day, abs=1e-9)


def test_game_seconds_of_accepts_gametime() -> None:
    t = GameTime(game_seconds_of(6, 10.0))
    assert game_year_of(t) == 6
    assert day_of_year_of(t) == pytest.approx(10.0)
    # 显示函数也接受 GameTime
    assert year_label(t) == year_label(t.game_seconds)


def test_game_seconds_of_validates_day() -> None:
    with pytest.raises(ValueError):
        game_seconds_of(0, -0.1)
    with pytest.raises(ValueError):
        game_seconds_of(0, GAME_DAYS_PER_YEAR)
    with pytest.raises(TypeError):
        game_year_of(1.5)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 公元纪年
# ---------------------------------------------------------------------------


def test_calendar_year_of_game_year_zero_is_1046_bc() -> None:
    assert calendar_year_of(0) == -1046
    assert calendar_year_of(1046) == 0
    assert calendar_year_label(0) == "前1046年"
    assert calendar_year_label(0, "en") == "1046 BCE"


def test_format_calendar_year_never_prints_year_zero() -> None:
    labels = [format_calendar_year(i) for i in range(-3, 4)]
    assert labels == ["前3年", "前2年", "前1年", "公元元年", "公元2年", "公元3年", "公元4年"]
    assert all("0年" not in label for label in labels)

    en_labels = [format_calendar_year(i, "en") for i in range(-2, 3)]
    assert en_labels == ["2 BCE", "1 BCE", "1 CE", "2 CE", "3 CE"]


def test_format_calendar_year_rejects_bad_locale() -> None:
    with pytest.raises(ValueError):
        format_calendar_year(0, "fr")
    with pytest.raises(ValueError):
        year_label(0, "jp")


def test_calendar_year_label_later_dynasty() -> None:
    # gy 3072 ≈ 公元 2027（前 1046 起算 3072 年）
    assert calendar_year_label(3072) == "公元2027年"
    assert calendar_year_label(3072, "en") == "2027 CE"


# ---------------------------------------------------------------------------
# 西周王年
# ---------------------------------------------------------------------------


def test_year_label_king_boundaries() -> None:
    assert year_label(game_seconds_of(0)) == "武王元年"
    assert year_label(game_seconds_of(3)) == "武王四年"
    assert year_label(game_seconds_of(4)) == "成王元年"
    assert year_label(game_seconds_of(6)) == "成王三年"
    assert year_label(game_seconds_of(25)) == "成王二十二年"
    assert year_label(game_seconds_of(26)) == "康王元年"
    assert year_label(game_seconds_of(124)) == "穆王五十五年"
    assert year_label(game_seconds_of(125)) == "共王元年"
    assert year_label(game_seconds_of(194)) == "厉王三十七年"
    assert year_label(game_seconds_of(195)) == "共和元年"
    assert year_label(game_seconds_of(208)) == "共和十四年"
    assert year_label(game_seconds_of(209)) == "宣王元年"
    assert year_label(game_seconds_of(265)) == "幽王十一年"


def test_year_label_english() -> None:
    assert year_label(game_seconds_of(0), "en") == "King Wu, Year 1"
    assert year_label(game_seconds_of(6), "en") == "King Cheng, Year 3"
    assert year_label(game_seconds_of(124), "en") == "King Mu, Year 55"
    assert year_label(game_seconds_of(195), "en") == "Gonghe Regency, Year 1"


def test_year_label_outside_west_zhou_uses_coarse_period() -> None:
    # 西周王年表终点（幽王十一年）之后、平王东迁之前：王年未详
    late_zhou = year_label(game_seconds_of(270))
    assert "西周" in late_zhou and "王年未详" in late_zhou
    assert year_label(game_seconds_of(270), "en") == "Western Zhou (regnal year unknown)"

    assert year_label(game_seconds_of(276)).startswith("春秋")
    assert year_label(game_seconds_of(1000)).startswith("西汉")
    # 宋已有逐帝年号表；不再回落到朝代粗分
    assert year_label(game_seconds_of(2100)) == "至和元年"
    assert year_label(game_seconds_of(2621)) == "万历三年"
    assert year_label(game_seconds_of(1695)) == "贞观二十三年"
    assert year_label(game_seconds_of(3000)).startswith("现代")


def test_year_label_unknown_era() -> None:
    # gy < 0（前 1046 之前）不属于任何分期
    assert year_label(GameTime(-1)) == "王年未详"
    assert year_label(GameTime(-1), "en") == "unknown regnal year"


def test_west_zhou_king_table_is_contiguous() -> None:
    assert ZHOU_KINGS[0][0] == 0
    for previous, current in zip(ZHOU_KINGS, ZHOU_KINGS[1:]):
        assert current[0] == previous[1] + 1, "王年区间必须首尾相接"
        assert current[1] >= current[0]
    assert ZHOU_KINGS[-1][1] <= 275  # 西周 = gy 0–275（前 1046–前 771）


def test_periods_are_contiguous_and_cover_timeline() -> None:
    assert PERIODS[0][0] == 0
    for previous, current in zip(PERIODS, PERIODS[1:]):
        assert previous[1] is not None
        assert current[0] == previous[1] + 1, "时代区间必须首尾相接、无重叠"
    assert PERIODS[-1][1] is None  # 最后一段（现代）开放
    assert PERIODS[0][:2] == (0, 275)  # 西周 = 前 1046–前 771
    assert PERIODS[1][0] == 276  # 春秋 = 前 770（平王东迁）起


def test_dynasty_label() -> None:
    assert dynasty_label(game_seconds_of(0)) == "西周"
    assert dynasty_label(game_seconds_of(1300)) == "三国"
    assert dynasty_label(game_seconds_of(2100), "en") == "Song-Liao-Jin-Western Xia"
    assert dynasty_label(GameTime(-1)) == "王年未详"


# ---------------------------------------------------------------------------
# 月 / 日 / 季节 / 节气
# ---------------------------------------------------------------------------


def test_date_label_chinese() -> None:
    assert date_label(0) == "武王元年 正月初一"
    assert date_label(game_seconds_of(6, 10.0)) == "成王三年 正月十一"
    assert date_label(game_seconds_of(0, 100.0)) == "武王元年 四月初九"
    assert date_label(game_seconds_of(270)) == "西周（王年未详） 正月初一"


def test_date_label_english() -> None:
    assert date_label(0, "en") == "King Wu, Year 1 · Month 1, Day 1"
    assert date_label(game_seconds_of(0, 100.0), "en") == "King Wu, Year 1 · Month 4, Day 9"


def test_month_and_day_ranges() -> None:
    for offset in (0.0, 30.0, 90.0, 180.0, 270.0, 350.0):
        seconds = game_seconds_of(3, offset)
        assert 1 <= month_of(seconds) <= 12
        assert 1 <= day_of_month(seconds) <= 31
    # 年首与年末
    assert (month_of(game_seconds_of(0, 0.0)), day_of_month(game_seconds_of(0, 0.0))) == (1, 1)
    last = game_seconds_of(0, GAME_DAYS_PER_YEAR - 0.0001)
    assert (month_of(last), day_of_month(last)) == (12, 31)


def test_season_and_solar_term() -> None:
    assert season_label(game_seconds_of(0, 0.0)) == "春"
    assert season_label(game_seconds_of(0, 100.0)) == "夏"
    assert season_label(game_seconds_of(0, 200.0)) == "秋"
    assert season_label(game_seconds_of(0, 300.0)) == "冬"
    assert season_label(game_seconds_of(0, 0.0), "en") == "Spring"

    assert solar_term_label(game_seconds_of(0, 0.0)) == "立春"
    assert solar_term_label(game_seconds_of(0, 0.0), "en") == "Beginning of Spring"
    assert solar_term_label(game_seconds_of(0, 200.0)) == "处暑"


# ---------------------------------------------------------------------------
# 中文数字工具
# ---------------------------------------------------------------------------


def test_zh_number() -> None:
    assert [zh_number(n) for n in (0, 1, 9, 10, 11, 19, 20, 21, 55, 99)] == [
        "零", "一", "九", "十", "十一", "十九", "二十", "二十一", "五十五", "九十九",
    ]
    with pytest.raises(ValueError):
        zh_number(100)
    with pytest.raises(ValueError):
        zh_number(-1)


def test_zh_day() -> None:
    assert [zh_day(n) for n in (1, 2, 9, 10, 11, 19, 20, 21, 29, 30, 31)] == [
        "初一", "初二", "初九", "初十", "十一", "十九",
        "二十", "廿一", "廿九", "三十", "三十一",
    ]
    with pytest.raises(ValueError):
        zh_day(0)
    with pytest.raises(ValueError):
        zh_day(32)


# ---------------------------------------------------------------------------
# 纯函数 / 无挂钟
# ---------------------------------------------------------------------------


def test_calendar_has_no_wall_clock_dependency() -> None:
    import jiazu_kernel.calendar as calendar_module

    source = open(calendar_module.__file__, "r", encoding="utf-8").read()
    assert "import datetime" not in source
    assert "from datetime" not in source
    assert "import time" not in source
    assert "time.time(" not in source


def test_calendar_is_pure() -> None:
    seconds = game_seconds_of(17, 42.0)
    assert date_label(seconds) == date_label(seconds)
    assert year_label(seconds) == year_label(seconds)
    assert month_of(seconds) == month_of(seconds)


def test_era_tag_of_maps_periods_to_five_coarse_eras():
    from jiazu_kernel import calendar as c

    def at(gy: int) -> int:
        return gy * c.GAME_SECONDS_PER_GAME_YEAR

    assert c.era_tag_of(at(0)) == "pre_qin"
    assert c.era_tag_of(at(824)) == "pre_qin"
    assert c.era_tag_of(at(825)) == "han_wei"
    assert c.era_tag_of(at(1465)) == "han_wei"
    assert c.era_tag_of(at(1466)) == "tang_song"
    assert c.era_tag_of(at(2324)) == "tang_song"
    assert c.era_tag_of(at(2325)) == "ming_qing"
    assert c.era_tag_of(at(2957)) == "ming_qing"
    assert c.era_tag_of(at(2958)) == "modern"
