#!/usr/bin/env python3
"""P0 内核演示：用纯内核跑「一条命」的时间骨架（不连数据库/网络）。

    .venv/bin/python scripts/run_demo.py --seed 42
    .venv/bin/python scripts/run_demo.py --seed 7 --years 60
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages" / "kernel"))

from jiazu_kernel import balance  # noqa: E402
from jiazu_kernel.clock import Clock  # noqa: E402
from jiazu_kernel.identity import Identity, IdentityLedger  # noqa: E402
from jiazu_kernel.person import (  # noqa: E402
    Character,
    Soul,
    age_gy,
    death_roll,
    first_life_grace_active,
    life_stage,
    roll_innate,
)
from jiazu_kernel.rng import DeterministicRng  # noqa: E402

STAGE_CN = {
    "infant": "婴孩",
    "child": "孩童",
    "youth": "少年",
    "adult": "壮年",
    "middle": "中年",
    "elder": "老年",
}
SECONDS_PER_YEAR = 365.2425 * 86_400.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--years", type=float, default=60.0, help="一生游戏年（默认 60）")
    args = ap.parse_args()

    rng = DeterministicRng(args.seed)
    clock = Clock(balance.CLOCK)

    print("=" * 64)
    print("《人间》P0 内核演示 · 双时钟 · 身份登记册 · 一条命")
    print("=" * 64)
    print(f"世界历速率    : {clock.world_rate_gd_per_hour:.4f} 游戏日 / 现实小时")
    print(f"场景历速率    : {clock.scene_rate_gd_per_hour:.4f} 游戏日 / 现实小时")
    print(f"一条命换算    : {clock.config.life_span_gy:.0f} 游戏年 ≈ {clock.life_span_real_days():.1f} 现实天")
    print(f"1 现实小时    : 世界 {clock.world_game_days(3600):.3f} 游戏日；场景 {clock.scene_game_days(3600):.3f} 游戏日")
    print(f"时泡 1 小时债 : {clock.time_debt(3600).game_days:.3f} 游戏日（世界-场景）")
    print()

    ledger = IdentityLedger()
    ident = Identity(
        identity_id="idl_demo_0001",
        tier="presumed",
        name="禾",
        surname="姬",
        clan_name="井",
        gender="female",
        birthplace="宗周·丰邑·丰里",
        birth_game_year=4,
        father_name="井伯",
        volume_id="V01",
    )
    ledger.add(ident)
    claim = ledger.reserve(ident.identity_id, "soul_demo_1", now_epoch=0)
    ledger.activate(claim.claim_id)
    ledger.birth(claim.claim_id)
    print(f"[IDL] {ident.display_name} 状态={ident.status.value} 四元组={ident.quad_hash[:16]}…")

    soul = Soul(soul_id="soul_demo_1", innate_wisdom=roll_innate(rng))
    birth_seconds = 4 * SECONDS_PER_YEAR
    char = Character(
        id="ch_demo_1",
        identity_id=ident.identity_id,
        soul_id=soul.soul_id,
        name=ident.display_name,
        gender=ident.gender,
        birth_game_seconds=int(birth_seconds),
        is_first_life=True,
        life_no=1,
        attributes={"constitution": 0.62},
    )
    print(f"[降生] 第 {soul.life_no} 世 · {char.name} · 首世={char.is_first_life} · 宿慧={soul.innate_wisdom}")
    print()

    total_years = int(args.years)
    print(f"{'龄':>4}  {'阶段':<4}  {'首世护':<4}  {'世界历现实天':>12}")
    print("-" * 40)
    died_at = None
    for year in range(0, total_years):
        now = birth_seconds + (year + 1) * SECONDS_PER_YEAR
        age = age_gy(now, birth_seconds)
        grace = first_life_grace_active(char, age=age)
        if year in (0, 2, 6, 11, 17, 29, 44, 54) or year == total_years - 1:
            real_day = (age / clock.config.life_span_gy) * clock.life_span_real_days()
            print(f"{age:>4.0f}  {STAGE_CN[life_stage(age).value]:<4}  {'在' if grace else '-':<4}  {real_day:>12.1f}")
        if death_roll(char, now, rng):
            died_at = age
            break
    if died_at is None:
        died_at = total_years
    real_days = (died_at / clock.config.life_span_gy) * clock.life_span_real_days()
    print("-" * 40)
    print(f"[死亡] 享年 {died_at:.0f} 游戏岁 ≈ {real_days:.1f} 现实天（目标 {clock.life_span_real_days():.1f} 天）")
    ledger.die(ident.identity_id)
    ledger.seal(ident.identity_id)
    print(f"[IDL] 封存状态={ident.status.value}（吸收态，永不复用）")

    kept = soul.keep_k(previous_life_span_gy=died_at)
    soul.record_life({"game_years": died_at, "real_days": round(real_days, 1)})
    print(f"[轮回] 记忆整理：保留 {kept} 条宿世之忆；魂已历 {soul.incarnation_count} 世")
    print()
    print("OK：双时钟、IDL 六态、首世之护、死亡、记忆保留均已跑通。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
