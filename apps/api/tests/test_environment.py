"""真实季节/天气：与历法一致、确定性、仍只产出晴/雨。"""

from __future__ import annotations

from jiazu_api import environment


def test_season_matches_kernel():
    from jiazu_kernel.calendar import season_label

    for gs in (0, 100 * 86400, 300 * 86400, 500 * 86400):
        assert environment.season_of(gs, "zh") == season_label(gs, "zh")
        assert environment.season_of(gs, "en") == season_label(gs, "en")


def test_weather_deterministic_and_binary():
    loc = "loc_fengli"
    for gs in (0, 86400, 123456, 987654):
        first = environment.weather_of(gs, loc, "zh")
        assert first == environment.weather_of(gs, loc, "zh")
        assert first in ("晴", "雨")
        assert environment.weather_of(gs, loc, "en") in ("Clear", "Rain")


def test_weather_stable_within_window():
    loc = "loc_a"
    base = environment.GS_WEATHER_WINDOW * 37
    assert environment.rain_now(base, loc) == environment.rain_now(base + 100, loc)
