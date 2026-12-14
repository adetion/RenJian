"""应用配置（pydantic-settings）。

约定（docs/16 §4）：
- 本地默认 SQLite：``sqlite+aiosqlite:///./dev.db``
- 生产（当前）：``mysql+aiomysql://user:pass@host:3306/jiazu?charset=utf8mb4``
- 生产（备用/测试）：``postgresql+psycopg://user:pass@host:5432/jiazu``
- 无 ``DEEPSEEK_API_KEY`` 时自动 MOCK，可离线开发与测试
"""

from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """全部运行期配置；环境变量名与字段名大小写不敏感对应。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,  # .env 里 MOCK_LLM= 空值不应报错
    )

    # --- 实时（多 worker）---
    redis_url: str = Field(default="", description="Redis URL；空=单进程内存房间，生产多 worker 必填")

    # --- 应用 ---
    app_env: str = Field(default="dev", description="dev / staging / prod")
    app_name: str = "renjian-api"
    secret_key: str = Field(default="dev-secret-change-me", description="JWT/签名用，生产必须覆盖")
    dev_auth_prefix: str = Field(default="dev-", description="MVP Bearer 前缀：dev-<player_id>")
    admin_token: str = Field(default="dev-admin", description="运维/卷推进接口的 X-Admin-Token；生产必须覆盖")

    # --- 数据库连接池（30k 在线时按部署规模调大；建议 PgBouncer）---
    db_pool_size: int = Field(default=20, description="每进程常驻连接数")
    db_max_overflow: int = Field(default=40, description="突发溢出连接数")
    db_pool_timeout: float = Field(default=30.0, description="取连接超时秒")
    db_pool_recycle: int = Field(default=1800, description="连接回收秒")

    # --- 数据库 ---
    database_url: str = Field(
        default="sqlite+aiosqlite:///./dev.db",
        description="SQLAlchemy async URL；生产当前 mysql+aiomysql://...?charset=utf8mb4",
    )
    db_echo: bool = False
    db_auto_create: bool = Field(default=True, description="开发期启动时 create_all")

    # --- 安全/商业化前置 ---
    legacy_dev_auth: bool = Field(default=True, description="过渡期是否仍接受 dev-<player_id>；前端会升级为随机 session")
    session_ttl_days: int = Field(default=30, ge=1, le=365)
    # 出生为人物库中真实历史人物的概率（默认 1%）。
    preheat_ends_at: str = Field(default="2026-11-08T00:00:00+08:00", description="正式首发预热倒计时结束时间")
    arrival_demo_seconds: int = Field(default=12, ge=3, le=60)
    historical_birth_rate: float = Field(default=0.01, ge=0.0, le=1.0)
    # --- 一命一史赛季 ---
    season_mode: bool = Field(default=True, description="新角色是否进入当前纪元赛季")
    season_one_life: bool = Field(default=False, description="同一赛季内角色死亡后是否禁止重生（第一赛季关闭）")
    season_length_days: int = Field(default=90, ge=1, le=3650, description="一个纪元的现实天数")
    season_game_years: int = Field(default=3000, ge=1, le=4000, description="一个纪元覆盖的游戏年数（一轮三千年）")
    season_window_count: int = Field(default=20, ge=1, le=60, description="90 天赛季内的可玩窗口数")
    first_season_free: bool = Field(default=True, description="第一赛季完全免费、零收费入口")
    payment_link_founder: str = ""
    payment_link_patron: str = ""
    support_contact: str = "renjian@wop.cc"

    # --- 模型（DeepSeek，OpenAI 兼容） ---
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-flash"
    llm_thinking: str = "auto"  # auto/disabled/enabled；disabled 可显著降低首字延迟
    mock_llm: bool = False
    llm_timeout_seconds: float = 45.0
    llm_max_retries: int = 2

    # --- Web ---
    cors_origins: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "https://renjian.wop.cc",
            "https://www.renjian.wop.cc",
        ]
    )

    # --- 分片/世界 ---
    shard_id: int = 1
    history_review_token: str = ""
    default_location_id: str = "li_feng"
    default_location_label: str = "宗周·镐京·丰邑·丰里"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")
    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")

    @property
    def is_mysql(self) -> bool:
        return self.database_url.startswith("mysql")

    @property
    def use_mock_llm(self) -> bool:
        """无 key 或显式 MOCK_LLM=1 时一律走模板叙事（可离线跑全流程）。"""
        return bool(self.mock_llm) or not bool(self.deepseek_api_key)

    @model_validator(mode="after")
    def _reject_weak_prod_secrets(self) -> "Settings":
        """生产环境拒绝默认弱凭据，并强制关闭 dev- 后门。"""
        if self.app_env in ("prod", "production"):
            if self.secret_key in ("", "dev-secret-change-me"):
                raise ValueError("生产环境必须设置 SECRET_KEY（不能用默认值）")
            if self.admin_token in ("", "dev-admin"):
                raise ValueError("生产环境必须设置 ADMIN_TOKEN（不能用默认值）")
            if self.legacy_dev_auth:
                # 生产一律禁用可猜测的 dev-<player_id>，仅接受随机会话 token。
                self.legacy_dev_auth = False
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings: Settings = get_settings()
