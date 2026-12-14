"""服务端轻量「舞台指令」：把一次交互 → Three.js 世界舞台的布景参数。

3D 是表现层，权威状态仍在服务端；这里只产出可缓存的静态描述（道具/焦点/在场者/
区划/天气/昼夜），供任何交互接口随响应附带，让世界舞台在“所有交互”后实时变化。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from . import environment, models, openworld_map, sublocations

_EFFECT_PROPS = {
    "time": "time", "grain": "grain", "item": "item", "wealth": "coin",
    "water": "water", "move": "road", "satiety": "fire", "study": "scroll",
    "relation": "people", "blocked": "blocked",
}
_ACTION_PROPS = {
    "farm": ["field", "hoe", "grain"], "irrigate": ["field", "water"],
    "cook": ["fire", "pot", "grain"], "fetch_water": ["water", "bucket"],
    "cut_wood": ["wood", "axe"], "read": ["scroll", "lamp"],
    "practice": ["scroll", "brush"], "market_go": ["stall", "grain", "scale"],
    "salute": ["people"], "sit": ["people"], "sleep": ["lamp"],
    "mend": ["cloth", "needle"], "play": ["people"],
    "ask": ["people"], "greet": ["people"], "consult": ["people"],
    "comfort": ["people"], "visit": ["people"], "help": ["people"],
    "ritual_ancestors": ["lamp"], "ritual_elder": ["people"],
    "walk": ["road"], "travel": ["road"], "matchmaker": ["people"],
}
_SOCIAL = ("ask", "greet", "salute", "consult", "comfort", "visit", "help")


def build_stage(
    char: models.Character,
    game_seconds: int,
    *,
    action_id: str = "",
    effects: Optional[List[Dict[str, Any]]] = None,
    present: Optional[List[Dict[str, Any]]] = None,
    locale: str = "zh",
    focus_label: str = "",
    event: str = "",
    seed: str = "",
) -> Dict[str, Any]:
    try:
        node = openworld_map.get_region(char.location_id)
        if node is None:
            return {}
        district = sublocations.current(char, node)
        profile = openworld_map.region_profile(node) or {}
        props: List[str] = []
        for e in effects or []:
            p = _EFFECT_PROPS.get(str((e or {}).get("kind") or ""))
            if p and p not in props:
                props.append(p)
        for p in _ACTION_PROPS.get(action_id, []):
            if p not in props:
                props.append(p)
        if action_id in _SOCIAL and "people" not in props:
            props.append("people")
        if (district or {}).get("kind") == "market" and "stall" not in props:
            props.append("stall")
        actors: List[str] = []
        for x in present or []:
            if isinstance(x, dict) and x.get("name"):
                actors.append(str(x["name"])[:24])
        try:
            night = environment.is_night(game_seconds)
        except Exception:
            night = False
        return {
            "version": 2,
            "shot": "street",
            "regionId": node.get("regionId"),
            "districtId": (district or {}).get("districtId"),
            "districtKind": (district or {}).get("kind"),
            "terrain": profile.get("terrain"),
            "weather": environment.weather_of(game_seconds, char.location_id, locale),
            "season": environment.season_of(game_seconds, locale),
            "event": str(event or ""),
            "night": night,
            "seed": str(seed or ""),
            "actionId": action_id,
            "focus": str(focus_label or "")[:32],
            "props": props[:8],
            "actors": actors[:6],
        }
    except Exception:
        return {}
