"""确定性随机（deterministic RNG）：可复现、可 fork、跨进程稳定。

设计（docs/16 §6：时间/随机/ID 必须可注入）：
- 自实现 ``splitmix64`` 播种 + ``xoshiro256**`` 生成，**纯整数运算**，跨 Python 版本 /
  跨平台结果一致；不依赖标准库 ``random``（其算法与版本实现细节不保证稳定）。
- ``fork(stream)`` 按「命名流」确定性派生互不共享状态的子 RNG：
  同一父种子 + 同一 stream 名 → 同一子序列，且与父 RNG 已抽了多少次无关。
  这样「世界」「人生」「叙事」等子系统可以各走各的流，重放时互不干扰。
- ``seed_from_text`` 用 ``hashlib.sha256``（不用内置 ``hash``，后者受 ``PYTHONHASHSEED``
  影响、跨进程不稳定）。

仅实现 ``contracts.Rng`` 协议所需方法 + 少量常用补充；无 I/O。
"""

from __future__ import annotations

import hashlib
import math
from typing import Any, MutableSequence, Sequence

__all__ = ["DeterministicRng", "seed_from_text"]

_MASK64 = (1 << 64) - 1
_GOLDEN_GAMMA = 0x9E3779B97F4A7C15

# 53 位浮点精度（与 IEEE754 double 尾数一致）
_TWO_POW_53 = 1 << 53
_INV_TWO_POW_53 = 1.0 / float(_TWO_POW_53)


# ---------------------------------------------------------------------------
# 基础运算
# ---------------------------------------------------------------------------


def _rotl64(x: int, k: int) -> int:
    """64 位循环左移。"""
    x &= _MASK64
    return ((x << k) | (x >> (64 - k))) & _MASK64


def _mix64(x: int) -> int:
    """splitmix64 的 finalizer：把任意 64 位整数充分混合成另一个 64 位整数。"""
    z = x & _MASK64
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK64
    return (z ^ (z >> 31)) & _MASK64


def _splitmix64_next(state: int) -> tuple:
    """splitmix64 单步：返回 ``(输出, 新状态)``（新状态 = 旧状态 + 黄金分割常数）。"""
    state = (state + _GOLDEN_GAMMA) & _MASK64
    return _mix64(state), state


def seed_from_text(text: str) -> int:
    """稳定文本哈希 → 64 位种子（sha256，跨进程/跨平台一致）。"""
    if not isinstance(text, str):
        raise TypeError(f"seed_from_text 只接受 str，收到 {type(text).__name__}")
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") & _MASK64


def _as_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} 必须是 int，收到 {type(value).__name__}")
    return value


# ---------------------------------------------------------------------------
# 确定性随机数发生器
# ---------------------------------------------------------------------------


class DeterministicRng:
    """splitmix64 播种 + xoshiro256** 生成；实现 ``contracts.Rng``。

    xoshiro256** 是 xoshiro128+ 的 64 位扩展（4×64 位状态），周期 2^256−1；
    取高 53 位作为 ``random()``，分布质量足够模拟使用。
    """

    __slots__ = ("_seed", "_path", "_spare", "_s0", "_s1", "_s2", "_s3")

    def __init__(self, seed: int, path: tuple = ()) -> None:
        seed = _as_int(seed, "seed") & _MASK64
        self._seed = seed
        self._path = tuple(path)
        self._spare = None  # type: float | None
        state = seed
        words: list[int] = []
        for _ in range(4):
            value, state = _splitmix64_next(state)
            words.append(value)
        if not any(words):  # 概率 2^-256，防御性处理，避免全零死状态
            words[0] = 1
        self._s0, self._s1, self._s2, self._s3 = words

    # -- 构造 / 派生 --------------------------------------------------------
    @classmethod
    def from_seed(cls, seed: int | str) -> "DeterministicRng":
        """从整数种子（或直接给文本，内部走 ``seed_from_text``）构造。"""
        if isinstance(seed, str):
            seed = seed_from_text(seed)
        return cls(seed)

    def fork(self, stream: str) -> "DeterministicRng":
        """按命名流确定性派生子 RNG（不共享状态，不消耗父状态）。"""
        if not isinstance(stream, str):
            raise TypeError(f"fork 的 stream 必须是 str，收到 {type(stream).__name__}")
        if not stream:
            raise ValueError("fork 的 stream 不能为空字符串")
        path = self._path + (stream,)
        # 以「完整流路径」派生：同名路径在任何父状态下都得到同一子种子
        material = "\x1f".join(path)
        child_seed = _mix64(self._seed ^ seed_from_text(material))
        return DeterministicRng(child_seed, path)

    # -- 原始输出 -----------------------------------------------------------
    def _next_u64(self) -> int:
        """xoshiro256** 单步，返回 64 位无符号整数。"""
        s0, s1, s2, s3 = self._s0, self._s1, self._s2, self._s3
        result = (_rotl64((s1 * 5) & _MASK64, 7) * 9) & _MASK64
        t = (s1 << 17) & _MASK64
        s2 ^= s0
        s3 ^= s1
        s1 ^= s2
        s0 ^= s3
        s2 ^= t
        s3 = _rotl64(s3, 45)
        self._s0, self._s1, self._s2, self._s3 = (
            s0 & _MASK64,
            s1 & _MASK64,
            s2 & _MASK64,
            s3 & _MASK64,
        )
        return result

    def _randbelow(self, n: int) -> int:
        """均匀返回 [0, n) 的整数（拒绝采样，无模偏差）。"""
        if n <= 0:
            raise ValueError(f"_randbelow 需要正整数，收到 {n!r}")
        if n == 1:
            return 0
        k = (n - 1).bit_length()
        while True:
            candidate = self.getrandbits(k)
            if candidate < n:
                return candidate

    def getrandbits(self, k: int) -> int:
        """返回 k 位随机无符号整数（k=0 返回 0）。"""
        k = _as_int(k, "k")
        if k < 0:
            raise ValueError(f"getrandbits 的位数不能为负：{k!r}")
        if k == 0:
            return 0
        words = (k + 63) // 64
        value = 0
        for _ in range(words):
            value = (value << 64) | self._next_u64()
        return value >> (words * 64 - k)

    # -- contracts.Rng 协议 --------------------------------------------------
    def random(self) -> float:
        """[0.0, 1.0) 均匀浮点（53 位精度）。"""
        return (self._next_u64() >> 11) * _INV_TWO_POW_53

    def randint(self, a: int, b: int) -> int:
        """闭区间 [a, b] 均匀整数（两端可取到）。"""
        a = _as_int(a, "a")
        b = _as_int(b, "b")
        if b < a:
            raise ValueError(f"空区间：randint({a}, {b})")
        return a + self._randbelow(b - a + 1)

    def choice(self, seq: Sequence) -> Any:
        """从非空序列均匀取一个元素。"""
        length = len(seq)
        if length == 0:
            raise IndexError("不能从空序列中 choice")
        return seq[self._randbelow(length)]

    def shuffle(self, seq: MutableSequence) -> None:
        """原地 Fisher–Yates 洗牌（返回 None，同标准库）。"""
        for i in range(len(seq) - 1, 0, -1):
            j = self._randbelow(i + 1)
            seq[i], seq[j] = seq[j], seq[i]

    # -- 常用补充 -----------------------------------------------------------
    def uniform(self, a: float, b: float) -> float:
        """[a, b) 均匀浮点。"""
        return a + (b - a) * self.random()

    def gauss(self, mu: float = 0.0, sigma: float = 1.0) -> float:
        """正态分布（Box–Muller，缓存第二个值以省一次抽取）。"""
        if self._spare is not None:
            z = self._spare
            self._spare = None
        else:
            # 1 - random() ∈ (0, 1]，避免 log(0)
            u1 = 1.0 - self.random()
            u2 = self.random()
            radius = math.sqrt(-2.0 * math.log(u1))
            z = radius * math.cos(2.0 * math.pi * u2)
            self._spare = radius * math.sin(2.0 * math.pi * u2)
        return mu + sigma * z

    # -- 调试 ---------------------------------------------------------------
    def __repr__(self) -> str:  # pragma: no cover - 调试辅助
        stream = "/".join(self._path) if self._path else "-"
        return f"DeterministicRng(seed=0x{self._seed:016x}, stream={stream})"
