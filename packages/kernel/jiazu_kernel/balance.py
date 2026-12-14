"""平衡常数与派生参数（唯一来源）。

原则：
- 所有可调数值集中在此（或 yaml），领域代码不得散落魔法数字。
- 环境变量可覆盖时间相关参数；其余为代码内常量，改动需同步 docs。

时间：v2.2 双速率（见 docs/16 §2）。
"""

from __future__ import annotations

import os

from .contracts import ClockConfig


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "") or default)
    except ValueError:
        return default


# ---------------------------------------------------------------------------
# 时间
# ---------------------------------------------------------------------------

LIFE_SPAN_GY: float = _env_float("LIFE_SPAN_GY", 60.0)
LIFE_TARGET_REAL_DAYS: float = _env_float("LIFE_TARGET_REAL_DAYS", 90.0)
SCENE_RATE_GD_PER_HOUR: float = _env_float("SCENE_RATE_GD_PER_HOUR", 1.0)
BUBBLE_QUOTA_REAL_HOURS: float = _env_float("BUBBLE_QUOTA_REAL_HOURS", 6.0)

CLOCK = ClockConfig(
    life_span_gy=LIFE_SPAN_GY,
    life_target_real_days=LIFE_TARGET_REAL_DAYS,
    scene_rate_gd_per_hour=SCENE_RATE_GD_PER_HOUR,
    bubble_quota_real_hours=BUBBLE_QUOTA_REAL_HOURS,
)

# 世界历：游戏日 / 现实小时（默认 ≈10.146）
WORLD_RATE_GD_PER_HOUR: float = CLOCK.world_rate_gd_per_hour
# 世界历：游戏日 / 现实秒（默认 ≈0.002818)
WORLD_RATE_GD_PER_SECOND: float = WORLD_RATE_GD_PER_HOUR / 3600.0
# 场景历：游戏日 / 现实秒
SCENE_RATE_GD_PER_SECOND: float = SCENE_RATE_GD_PER_HOUR / 3600.0

GAME_DAYS_PER_YEAR: float = 365.2425
REAL_SECONDS_PER_WORLD_GAME_DAY: float = 1.0 / (WORLD_RATE_GD_PER_HOUR / 3600.0)
REAL_HOURS_PER_WORLD_GAME_YEAR: float = GAME_DAYS_PER_YEAR / WORLD_RATE_GD_PER_HOUR

BUBBLE_QUOTA_GAME_DAYS: float = BUBBLE_QUOTA_REAL_HOURS * SCENE_RATE_GD_PER_HOUR

# 人生里程碑（游戏年，世界历）
STAGE_BOUNDS_GY = {
    "infant": (0.0, 3.0),
    "child": (3.0, 12.0),
    "youth": (12.0, 18.0),
    "adult": (18.0, 40.0),
    "middle": (40.0, 55.0),
    "elder": (55.0, 120.0),
}
FIRST_LIFE_GRACE_GY: float = 12.0
MORTALITY_INFANT: float = 0.29          # 婴幼儿死亡概率（非首世）
MORTALITY_CHILD: float = 0.08
MORTALITY_ADULT_PER_GY: float = 0.012
LIFESPAN_MEAN_GY: float = 45.0
LIFESPAN_MAX_GY: float = 92.0

# ---------------------------------------------------------------------------
# 身份登记册
# ---------------------------------------------------------------------------

IDL_RESERVE_TTL_SECONDS: int = 60
IDL_MAX_ACTIVE_CLAIMS = 1               # 一个魂同时只占一个身份
SOUL_MAX_INCARNATIONS: int = 10_000

# ---------------------------------------------------------------------------
# 记忆 / 宿慧（03.9）
# ---------------------------------------------------------------------------

INNATE_WISDOM_RATE: float = 0.005
INNATE_AWAKEN_AGE_GY = (3.0, 7.0)
MEMORY_KEEP_DEFAULT: int = 8
MEMORY_KEEP_INNATE: int = 16
MEMORY_KEEP_SHORT_LIFE: int = 5
PAST_LIFE_RETENTION = {
    "persona": 0.70,
    "values": 0.50,
    "kinship": 0.40,
    "skill_echo": 0.15,
    "events": 0.50,
    "emotion": 0.60,
}

# ---------------------------------------------------------------------------
# 叙事 / LLM（deepseek-flash）
# ---------------------------------------------------------------------------

LLM_MODEL: str = os.environ.get("DEEPSEEK_MODEL", "deepseek-flash")
LLM_BASE_URL: str = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
LLM_TIMEOUT_SECONDS: float = 45.0
LLM_MAX_RETRIES: int = 2
LLM_TEMPERATURE: float = 0.85
LLM_MAX_TOKENS: int = 1200

# MOCK 模式：无 key 时走 templated narrator
MOCK_LLM: bool = (os.environ.get("MOCK_LLM", "") == "1") or not os.environ.get("DEEPSEEK_API_KEY")

# 单屏文本预算（05.6.6）：视口档 -> 汉字上限
SCREEN_BUDGET_HANZI = {
    "S1": 300,   # 手机竖屏
    "S2": 600,   # 平板 / 横屏
    "S3": 1200,  # 桌面
}
SCENE_TOTAL_MAX_HANZI = 2000
PARAGRAPH_MAX_HANZI = 120
DIALOGUE_MAX_HANZI = 80

# ---------------------------------------------------------------------------
# 社交（16.3）
# ---------------------------------------------------------------------------

ENCOUNTERS_PER_GAME_DAY_MAX: int = 3
ENCOUNTER_BASE_RATE: float = 0.12       # 每次「在场」判定
STRANGER_APPROACH_COST: int = 1         # 社交行动力（P1 引入）
LETTER_MAX_HANZI: int = 400
BOARD_POST_MAX_HANZI: int = 200
RELATION_DECAY_HALF_LIFE_GAME_DAYS = {
    "acquainted": 180.0,
    "familiar": 900.0,
    "bonded": 3650.0,
}

# ---------------------------------------------------------------------------
# 世界
# ---------------------------------------------------------------------------

GAME_YEAR_ZERO_CALENDAR_YEAR: int = -1046   # game_year 0 = 前 1046
VOLUME_DEFAULT_GAME_YEARS = (4.0, 8.0)
VOLUME_MAX_GAME_YEARS: float = 15.0
DESTINY_CHOICES_PER_VOLUME: int = 3
