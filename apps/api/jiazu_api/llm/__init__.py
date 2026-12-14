"""LLM 接入层（API 侧唯一允许 import httpx 的位置）。

对外只暴露三样东西：
- ``DeepSeekClient``：OpenAI 兼容的 DeepSeek 客户端（无 key → ``LlmUnavailable``）；
- ``LlmResponse``：一次调用的 token / 成本记录，可直接落 ``llm_calls`` 表；
- ``make_llm_client(settings)``：从配置构造客户端，永不因缺 key 抛错。
"""

from __future__ import annotations

from .client import (
    DEFAULT_BASE_URL,
    DEFAULT_MAX_RETRIES,
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL,
    DEFAULT_PRICE_INPUT_PER_M_CNY,
    DEFAULT_PRICE_OUTPUT_PER_M_CNY,
    DEFAULT_TEMPERATURE,
    DEFAULT_TIMEOUT_SECONDS,
    DeepSeekClient,
    LlmResponse,
    LlmUnavailable,
    estimate_cost_cny,
    estimate_messages_tokens,
    estimate_tokens,
    make_llm_client,
)

__all__ = [
    "DEFAULT_BASE_URL",
    "DEFAULT_MAX_RETRIES",
    "DEFAULT_MAX_TOKENS",
    "DEFAULT_MODEL",
    "DEFAULT_PRICE_INPUT_PER_M_CNY",
    "DEFAULT_PRICE_OUTPUT_PER_M_CNY",
    "DEFAULT_TEMPERATURE",
    "DEFAULT_TIMEOUT_SECONDS",
    "DeepSeekClient",
    "LlmResponse",
    "LlmUnavailable",
    "estimate_cost_cny",
    "estimate_messages_tokens",
    "estimate_tokens",
    "make_llm_client",
]
