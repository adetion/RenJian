"""DeepSeek LLM 客户端（P0）。

约定（docs/16 §4.3）：
- ``POST {DEEPSEEK_BASE_URL}/chat/completions``（OpenAI 兼容）；
- ``model = DEEPSEEK_MODEL``（默认 ``deepseek-flash``）；
- ``Authorization: Bearer $DEEPSEEK_API_KEY``；
- 超时 45s，重试 2 次（指数退避）；
- 无 key 或 ``MOCK_LLM=1`` → ``LlmUnavailable``，由上层 Narrator 降级到模板叙事；
- 每次调用返回 ``LlmResponse``（token 估算 + 成本），可直接落 ``llm_calls`` 表。

本模块是 API 层唯一允许 import ``httpx`` 的地方（内核 ``jiazu_kernel`` 保持纯标准库）。
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, List, Mapping, Optional, Sequence

import httpx

try:  # 内核常量优先；万一运行环境未装内核也不炸（仅影响默认值）
    from jiazu_kernel import balance as _balance
except Exception:  # pragma: no cover - 运行时兜底
    _balance = None  # type: ignore[assignment]


def _balance_attr(name: str, default: Any) -> Any:
    if _balance is None:
        return default
    return getattr(_balance, name, default)


# ---------------------------------------------------------------------------
# 常量（单价见 docs/09 09.2.2 假设表 A：A 档 P_in=8.0、P_out=24.0 元/百万 token）
# ---------------------------------------------------------------------------

DEFAULT_MODEL = "deepseek-flash"
DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_TIMEOUT_SECONDS = 45.0
DEFAULT_MAX_RETRIES = 2
DEFAULT_TEMPERATURE = 0.85
DEFAULT_MAX_TOKENS = 900
DEFAULT_RETRY_BACKOFF_SECONDS = 0.5

DEFAULT_PRICE_INPUT_PER_M_CNY = 8.0
DEFAULT_PRICE_OUTPUT_PER_M_CNY = 24.0

#: 可重试的 HTTP 状态（限流/超时/上游故障）
RETRYABLE_STATUS = frozenset({408, 409, 425, 429, 500, 502, 503, 504})

_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


class LlmUnavailable(RuntimeError):
    """LLM 不可用（无 key / MOCK_LLM=1 / 重试耗尽 / 上游错误）。

    上层（Narrator / routes）必须捕获并降级到 ``narrative.mock``，不得把
    异常抛给玩家，也不得返回未过闸门的文本。
    """

    def __init__(self, message: str, *, reason: str = "unavailable", status_code: int = 0) -> None:
        super().__init__(message)
        self.reason = reason
        self.status_code = status_code


@dataclass(frozen=True)
class LlmResponse:
    """一次完成的调用记录（可直接映射到 ``llm_calls`` 表）。"""

    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model: str = ""
    cost_cny: float = 0.0
    latency_ms: float = 0.0
    streamed: bool = False
    finish_reason: Optional[str] = None
    raw_usage: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# token 估算与成本
# ---------------------------------------------------------------------------


def estimate_tokens(text: Optional[str]) -> int:
    """字符估算 token：中文（CJK）按 /1.6，其余字符按 /4（docs/16 §4.3 记录口径）。"""

    if not text:
        return 0
    cjk = len(_CJK_RE.findall(text))
    others = max(0, len(text) - cjk)
    return max(1, int(round(cjk / 1.6 + others / 4.0)))


def estimate_messages_tokens(messages: Sequence[Mapping[str, Any]]) -> int:
    """消息级 token 估算：每条消息 4 token 结构开销 + 内容估算。"""

    total = 0
    for message in messages or ():
        if isinstance(message, Mapping):
            content = message.get("content", "")
        else:  # 容错：允许 (role, content) 元组
            content = message[1] if len(message) > 1 else ""
        if isinstance(content, list):  # 多段内容
            content = "".join(
                str(part.get("text", "")) if isinstance(part, Mapping) else str(part)
                for part in content
            )
        total += 4 + estimate_tokens(str(content))
    return total


def estimate_cost_cny(
    prompt_tokens: int,
    completion_tokens: int,
    price_input_per_m_cny: float = DEFAULT_PRICE_INPUT_PER_M_CNY,
    price_output_per_m_cny: float = DEFAULT_PRICE_OUTPUT_PER_M_CNY,
) -> float:
    """成本 = 输入 tokens × P_in/10⁶ + 输出 tokens × P_out/10⁶。"""

    if not prompt_tokens and not completion_tokens:
        return 0.0
    cost = prompt_tokens / 1_000_000.0 * float(price_input_per_m_cny)
    cost += completion_tokens / 1_000_000.0 * float(price_output_per_m_cny)
    return round(cost, 8)


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "") or default)
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "") or default)
    except ValueError:
        return default


def _truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


def _get_setting(settings: Any, *names: str, default: Any = None) -> Any:
    """同时兼容 pydantic-settings 对象（小写字段）、dict 与纯属性对象。"""

    if settings is None:
        return default
    for name in names:
        value = None
        if isinstance(settings, Mapping):
            value = settings.get(name)
        else:
            value = getattr(settings, name, None)
            if value is None:
                value = getattr(settings, name.upper(), None)
        if value is not None:
            return value
    return default


# ---------------------------------------------------------------------------
# 客户端
# ---------------------------------------------------------------------------


class DeepSeekClient:
    """OpenAI 兼容的 DeepSeek 异步客户端。

    用法::

        client = DeepSeekClient(api_key="sk-...", transport=httpx.MockTransport(handler))
        resp = await client.complete([{"role": "user", "content": "hi"}])
        resp.text, resp.prompt_tokens, resp.cost_cny

    无 key / MOCK_LLM=1 时 ``complete`` 直接抛 ``LlmUnavailable``（不发起网络请求）。
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        *,
        timeout_seconds: Optional[float] = None,
        max_retries: Optional[int] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        mock: Optional[bool] = None,
        thinking: Optional[str] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
        price_input_per_m_cny: Optional[float] = None,
        price_output_per_m_cny: Optional[float] = None,
        retry_backoff_seconds: float = DEFAULT_RETRY_BACKOFF_SECONDS,
        recorder: Optional[Callable[[LlmResponse], Any]] = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("DEEPSEEK_API_KEY", "")
        self.base_url = (base_url or _balance_attr("LLM_BASE_URL", DEFAULT_BASE_URL) or DEFAULT_BASE_URL).rstrip("/")
        self.model = model or _balance_attr("LLM_MODEL", DEFAULT_MODEL) or DEFAULT_MODEL
        self.timeout_seconds = float(
            timeout_seconds if timeout_seconds is not None else _balance_attr("LLM_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS)
        )
        self.max_retries = int(
            max_retries if max_retries is not None else _balance_attr("LLM_MAX_RETRIES", DEFAULT_MAX_RETRIES)
        )
        self.temperature = float(
            temperature if temperature is not None else _balance_attr("LLM_TEMPERATURE", DEFAULT_TEMPERATURE)
        )
        self.max_tokens = int(max_tokens if max_tokens is not None else _balance_attr("LLM_MAX_TOKENS", DEFAULT_MAX_TOKENS))
        self.mock = mock if mock is not None else _truthy(os.environ.get("MOCK_LLM", ""))
        raw_thinking = (thinking if thinking is not None else os.environ.get("LLM_THINKING", "auto")).strip().lower()
        self.thinking = raw_thinking if raw_thinking in ("enabled", "disabled") else "auto"
        self.transport = transport
        self.price_input_per_m_cny = float(
            price_input_per_m_cny
            if price_input_per_m_cny is not None
            else _env_float("LLM_PRICE_INPUT_PER_M", DEFAULT_PRICE_INPUT_PER_M_CNY)
        )
        self.price_output_per_m_cny = float(
            price_output_per_m_cny
            if price_output_per_m_cny is not None
            else _env_float("LLM_PRICE_OUTPUT_PER_M", DEFAULT_PRICE_OUTPUT_PER_M_CNY)
        )
        self.retry_backoff_seconds = max(0.0, float(retry_backoff_seconds))
        self.recorder = recorder
        self.last_response: Optional[LlmResponse] = None

    # -- 状态 ------------------------------------------------------------

    @property
    def available(self) -> bool:
        """是否可发起真实调用（有 key 且未强制 mock）。"""

        return bool(self.api_key) and not self.mock

    @property
    def mock_configured(self) -> bool:
        return bool(self.mock) or not bool(self.api_key)

    @property
    def endpoint(self) -> str:
        return self.base_url + "/chat/completions"

    # -- 公共 API --------------------------------------------------------

    async def complete(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> LlmResponse:
        """发起一次补全，返回 ``LlmResponse``（含 token 估算与成本）。

        失败策略：可重试错误共尝试 ``max_retries + 1`` 次（指数退避）；最终
        失败统一抛 ``LlmUnavailable``，由上层降级到模板叙事。
        """

        if not self.available:
            reason = "mock_mode" if self.mock else "missing_api_key"
            raise LlmUnavailable(
                "DeepSeek 不可用（%s）；请设置 DEEPSEEK_API_KEY 或使用 MOCK_LLM=1 走模板叙事" % reason,
                reason=reason,
            )

        model_name = model or self.model
        payload = {
            "model": model_name,
            "messages": [dict(message) for message in messages],
            "temperature": float(self.temperature if temperature is None else temperature),
            "max_tokens": int(self.max_tokens if max_tokens is None else max_tokens),
            "stream": bool(stream),
        }
        headers = {
            "Authorization": "Bearer %s" % self.api_key,
            "Content-Type": "application/json",
        }
        if self.thinking in ("enabled", "disabled"):
            payload["thinking"] = {"type": self.thinking}

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            started = time.perf_counter()
            try:
                response = await self._request(payload, headers, model_name, stream)
            except _RetryableError as exc:
                last_error = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_backoff_seconds * (2**attempt))
                continue
            except LlmUnavailable:
                raise
            else:
                response = LlmResponse(
                    text=response.text,
                    prompt_tokens=response.prompt_tokens,
                    completion_tokens=response.completion_tokens,
                    model=model_name,
                    cost_cny=estimate_cost_cny(
                        response.prompt_tokens,
                        response.completion_tokens,
                        self.price_input_per_m_cny,
                        self.price_output_per_m_cny,
                    ),
                    latency_ms=round((time.perf_counter() - started) * 1000.0, 2),
                    streamed=bool(stream),
                    finish_reason=response.finish_reason,
                    raw_usage=response.raw_usage,
                )
                self.last_response = response
                if self.recorder is not None:
                    try:
                        self.recorder(response)
                    except Exception:  # 落库失败不得影响叙事
                        pass
                return response

        raise LlmUnavailable(
            "DeepSeek 调用失败（已重试 %d 次）：%s" % (self.max_retries, str(last_error)[:200]),
            reason="retry_exhausted",
        )

    async def complete_text(self, messages: Sequence[Mapping[str, Any]], **kwargs: Any) -> str:
        """``complete`` 的字符串便捷版（与 contracts.LlmClient.complete -> str 对齐）。"""

        response = await self.complete(messages, **kwargs)
        return response.text

    async def complete_stream(
        self,
        messages: Sequence[Mapping[str, Any]],
        on_delta: Callable[[str], Awaitable[None]],
        *,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LlmResponse:
        """流式补全：每收到一段增量文本就 ``await on_delta(text)``，最后返回完整响应。

        不重试（避免把已展示的半截文本重复给玩家）；失败抛 ``LlmUnavailable``，
        由 Narrator 降级模板。
        """

        if not self.available:
            reason = "mock_mode" if self.mock else "missing_api_key"
            raise LlmUnavailable("DeepSeek 不可用（%s）" % reason, reason=reason)
        model_name = model or self.model
        payload = {
            "model": model_name,
            "messages": [dict(message) for message in messages],
            "temperature": float(self.temperature if temperature is None else temperature),
            "max_tokens": int(self.max_tokens if max_tokens is None else max_tokens),
            "stream": True,
        }
        headers = {"Authorization": "Bearer %s" % self.api_key, "Content-Type": "application/json"}
        if self.thinking in ("enabled", "disabled"):
            payload["thinking"] = {"type": self.thinking}
        started = time.perf_counter()
        try:
            timeout = httpx.Timeout(self.timeout_seconds)
            async with httpx.AsyncClient(timeout=timeout, transport=self.transport) as client:
                response = await self._stream(client, payload, headers, model_name, on_delta=on_delta)
        except _RetryableError as exc:
            raise LlmUnavailable("DeepSeek 流式调用失败：%s" % str(exc)[:200], reason="stream_error") from exc
        except httpx.HTTPError as exc:
            raise LlmUnavailable("DeepSeek 网络错误：%s" % type(exc).__name__, reason="network") from exc
        response = LlmResponse(
            text=response.text,
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            model=model_name,
            cost_cny=estimate_cost_cny(
                response.prompt_tokens,
                response.completion_tokens,
                self.price_input_per_m_cny,
                self.price_output_per_m_cny,
            ),
            latency_ms=round((time.perf_counter() - started) * 1000.0, 2),
            streamed=True,
            finish_reason=response.finish_reason,
            raw_usage=response.raw_usage,
        )
        self.last_response = response
        if self.recorder is not None:
            try:
                self.recorder(response)
            except Exception:
                pass
        return response

    # -- 内部实现 --------------------------------------------------------

    async def _request(
        self,
        payload: Dict[str, Any],
        headers: Dict[str, str],
        model_name: str,
        stream: bool,
    ) -> LlmResponse:
        timeout = httpx.Timeout(self.timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout, transport=self.transport) as client:
            if stream:
                return await self._stream(client, payload, headers, model_name)
            response = await client.post(self.endpoint, json=payload, headers=headers)
            self._raise_for_status(response)
            try:
                data = response.json()
            except Exception as exc:  # 上游返回非 JSON
                raise _RetryableError("invalid JSON: %s" % exc) from exc
            return _parse_completion(data, payload["messages"])

    async def _stream(
        self,
        client: httpx.AsyncClient,
        payload: Dict[str, Any],
        headers: Dict[str, str],
        model_name: str,
        *,
        on_delta: Optional[Callable[[str], Awaitable[None]]] = None,
    ) -> LlmResponse:
        collected: List[str] = []
        usage: Dict[str, Any] = {}
        finish_reason: Optional[str] = None
        async with client.stream("POST", self.endpoint, json=payload, headers=headers) as response:
            if response.status_code >= 400:
                body = (await response.aread()).decode("utf-8", "replace")
                self._raise_for_status(response, body=body)
            async for line in response.aiter_lines():
                line = (line or "").strip()
                if not line or line.startswith(":"):
                    continue
                if line.startswith("data:"):
                    data_str = line[5:].strip()
                else:  # 兼容部分网关直接返回 JSON 行
                    data_str = line
                if data_str == "[DONE]":
                    break
                try:
                    chunk = json.loads(data_str)
                except ValueError:
                    continue
                choices = chunk.get("choices") or []
                if choices:
                    delta = choices[0].get("delta") or {}
                    content = delta.get("content")
                    if isinstance(content, list):
                        content = "".join(
                            str(part.get("text", "")) if isinstance(part, Mapping) else str(part)
                            for part in content
                        )
                    if content:
                        text_piece = str(content)
                        collected.append(text_piece)
                        if on_delta is not None:
                            await on_delta(text_piece)
                    finish_reason = choices[0].get("finish_reason") or finish_reason
                if chunk.get("usage"):
                    usage = chunk["usage"]
        text = "".join(collected).strip()
        if not text:
            raise _RetryableError("empty streamed completion")
        prompt_tokens = int(usage.get("prompt_tokens") or estimate_messages_tokens(payload["messages"]))
        completion_tokens = int(usage.get("completion_tokens") or estimate_tokens(text))
        return LlmResponse(
            text=text,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            model=model_name,
            streamed=True,
            finish_reason=finish_reason,
            raw_usage=usage or None,
        )

    def _raise_for_status(self, response: httpx.Response, *, body: Optional[str] = None) -> None:
        status = response.status_code
        if 200 <= status < 300:
            return
        if body is None:
            try:
                body = response.text
            except Exception:  # pragma: no cover
                body = ""
        if status in RETRYABLE_STATUS:
            raise _RetryableError("HTTP %d: %s" % (status, (body or "")[:160]))
        raise LlmUnavailable(
            "DeepSeek HTTP %d：%s" % (status, (body or "")[:160]),
            reason="http_error",
            status_code=status,
        )


class _RetryableError(RuntimeError):
    """内部：可重试的上游错误（429/5xx/超时/空响应）。"""


def _parse_completion(data: Mapping[str, Any], messages: Sequence[Mapping[str, Any]]) -> LlmResponse:
    choices = data.get("choices") or []
    if not choices:
        raise _RetryableError("no choices in completion response")
    choice = choices[0]
    message = choice.get("message") or {}
    content: Any = message.get("content")
    if content is None:
        content = choice.get("text")
    if isinstance(content, list):
        content = "".join(
            str(part.get("text", "")) if isinstance(part, Mapping) else str(part)
            for part in content
        )
    text = str(content or "").strip()
    if not text:
        raise _RetryableError("empty completion text")
    usage = data.get("usage") or {}
    prompt_tokens = int(usage.get("prompt_tokens") or estimate_messages_tokens(messages))
    completion_tokens = int(usage.get("completion_tokens") or estimate_tokens(text))
    return LlmResponse(
        text=text,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        finish_reason=choice.get("finish_reason"),
        raw_usage=dict(usage) if usage else None,
    )


# ---------------------------------------------------------------------------
# 工厂
# ---------------------------------------------------------------------------


def make_llm_client(
    settings: Any = None,
    *,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    recorder: Optional[Callable[[LlmResponse], Any]] = None,
    **overrides: Any,
) -> DeepSeekClient:
    """从 ``config.Settings``（或 dict / env）构造客户端；永不因缺 key 抛错。

    可覆盖字段：``api_key``、``base_url``、``model``、``timeout_seconds``、
    ``max_retries``、``mock``、``temperature``、``max_tokens``。
    """

    api_key = overrides.pop(
        "api_key",
        _get_setting(settings, "deepseek_api_key", "DEEPSEEK_API_KEY", default=os.environ.get("DEEPSEEK_API_KEY", "")),
    )
    base_url = overrides.pop(
        "base_url",
        _get_setting(
            settings,
            "deepseek_base_url",
            "DEEPSEEK_BASE_URL",
            default=os.environ.get("DEEPSEEK_BASE_URL") or DEFAULT_BASE_URL,
        ),
    )
    model = overrides.pop(
        "model",
        _get_setting(
            settings,
            "deepseek_model",
            "DEEPSEEK_MODEL",
            default=os.environ.get("DEEPSEEK_MODEL") or _balance_attr("LLM_MODEL", DEFAULT_MODEL),
        ),
    )
    mock_setting = _get_setting(settings, "mock_llm", "MOCK_LLM", default=None)
    mock = _truthy(os.environ.get("MOCK_LLM", "")) if mock_setting is None else _truthy(mock_setting)
    timeout_seconds = overrides.pop(
        "timeout_seconds", _get_setting(settings, "llm_timeout_seconds", default=None)
    )
    max_retries = overrides.pop("max_retries", _get_setting(settings, "llm_max_retries", default=None))
    temperature = overrides.pop("temperature", _get_setting(settings, "llm_temperature", default=None))
    max_tokens = overrides.pop("max_tokens", _get_setting(settings, "llm_max_tokens", default=None))
    thinking = overrides.pop("thinking", _get_setting(settings, "llm_thinking", "LLM_THINKING", default=None))

    return DeepSeekClient(
        api_key=str(api_key or ""),
        base_url=str(base_url or DEFAULT_BASE_URL),
        model=str(model or DEFAULT_MODEL),
        timeout_seconds=float(timeout_seconds) if timeout_seconds is not None else None,
        max_retries=int(max_retries) if max_retries is not None else None,
        temperature=float(temperature) if temperature is not None else None,
        max_tokens=int(max_tokens) if max_tokens is not None else None,
        mock=bool(mock),
        thinking=str(thinking) if thinking is not None else None,
        transport=transport,
        recorder=recorder,
        **overrides,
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
