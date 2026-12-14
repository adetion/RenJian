"""真实季节与确定性天气。

季节来自 ``jiazu_kernel.calendar.season_label``（与历法一致）；
天气按地点 + 6 游戏小时窗口做确定性哈希，并按季节偏置。
当前只产出「晴/雨」两种，保持与前端既有展示和测试一致。
"""

from __future__ import annotations

import hashlib

GS_WEATHER_WINDOW = 6 * 3600  # 天气每 6 游戏小时稳定一次
# 各季节降水倾向（0–1）
_RAIN_CHANCE = {"春": 0.34, "夏": 0.30, "秋": 0.16, "冬": 0.06}


def season_of(game_seconds: int, locale: str = "zh") -> str:
    """四时：春/夏/秋/冬（英文 Spring/Summer/Autumn/Winter）。"""
    try:
        from jiazu_kernel.calendar import season_label

        return season_label(int(game_seconds), locale)
    except Exception:  # pragma: no cover - kernel 缺失时兜底
        return "Spring" if str(locale) == "en" else "春"


def is_night(game_seconds: int) -> bool:
    """昼夜：游戏日 6:00–18:00 为昼，其余为夜（供舞台指令/前端昼夜渲染）。"""
    hour = (int(game_seconds) % 86_400) // 3600
    return hour < 6 or hour >= 18


def rain_now(game_seconds: int, location_id: str | None = None) -> bool:
    """确定性判定此刻是否下雨（同一地点同一窗口结果稳定）。"""
    bucket = int(game_seconds) // GS_WEATHER_WINDOW
    seed = "{}:{}".format(location_id or "", bucket).encode("utf-8")
    digest = hashlib.sha256(seed).digest()
    roll = int.from_bytes(digest[:8], "big") % 10_000 / 10_000.0
    return roll < _RAIN_CHANCE.get(season_of(game_seconds, "zh"), 0.2)


def weather_of(game_seconds: int, location_id: str | None = None, locale: str = "zh") -> str:
    """天气：中文晴/雨，英文 Clear/Rain。"""
    rain = rain_now(game_seconds, location_id)
    if str(locale) == "en":
        return "Rain" if rain else "Clear"
    return "雨" if rain else "晴"
