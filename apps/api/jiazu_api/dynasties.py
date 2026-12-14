"""第一世可选朝代（西周—民国）。只用于「第一世穿越时代」，不是共享世界跳转。"""

from __future__ import annotations

from typing import Dict, Optional, Tuple

# label, 起始 game_year, 时代档位
DYNASTIES: Dict[str, Tuple[str, int, str]] = {
    "western_zhou": ("西周", 0, "pre_qin"),
    "spring_autumn": ("春秋", 276, "pre_qin"),
    "warring_states": ("战国", 571, "pre_qin"),
    "qin": ("秦", 825, "han_wei"),
    "western_han": ("西汉", 841, "han_wei"),
    "xin": ("新莽", 1055, "han_wei"),
    "eastern_han": ("东汉", 1071, "han_wei"),
    "cao_wei": ("曹魏", 1266, "han_wei"),
    "shu_han": ("蜀汉", 1267, "han_wei"),
    "dong_wu": ("东吴", 1275, "han_wei"),
    "three_kingdoms": ("三国", 1266, "han_wei"),
    "western_jin": ("西晋", 1326, "han_wei"),
    "eastern_jin": ("东晋", 1362, "han_wei"),
    "sixteen_kingdoms": ("十六国", 1350, "han_wei"),
    "northern_southern": ("南北朝", 1466, "han_wei"),
    "southern_dynasties": ("南朝", 1466, "han_wei"),
    "northern_dynasties": ("北朝", 1432, "han_wei"),
    "sui": ("隋", 1636, "tang_song"),
    "tang": ("唐", 1664, "tang_song"),
    "five_dynasties": ("五代十国", 1954, "tang_song"),
    "five_only": ("五代", 1953, "tang_song"),
    "ten_kingdoms": ("十国", 1953, "tang_song"),
    "northern_song": ("北宋", 2006, "tang_song"),
    "liao": ("辽", 1962, "tang_song"),
    "western_xia": ("西夏", 2084, "tang_song"),
    "jin": ("金", 2161, "tang_song"),
    "southern_song": ("南宋", 2173, "tang_song"),
    "yuan": ("元", 2326, "ming_qing"),
    "ming": ("明", 2414, "ming_qing"),
    "qing": ("清", 2691, "ming_qing"),
    "republic": ("民国", 2958, "modern"),
}


def get(key: Optional[str]) -> Optional[Tuple[str, int, str]]:
    return DYNASTIES.get(str(key or ""))


def label(key: str) -> str:
    row = get(key)
    return row[0] if row else key


def start_year(key: str) -> int:
    row = get(key)
    return int(row[1]) if row else 0
