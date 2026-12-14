"""风物志：151 节点的地形、习俗、物产与史源。"""

from __future__ import annotations

from typing import Any, Dict, List

from . import market, openworld_map, stages, sublocations

MODULE_NAMES = {mid: name for mid, name, _, _, _ in stages.MODULES}


def region_entry(node: Dict[str, Any], locale: str = "zh") -> Dict[str, Any]:
    profile = openworld_map.region_profile(node)
    special = market.REGION_SPECIALTY.get(str(node.get("regionId") or ""))
    en = locale == "en"
    return {
        "regionId": node["regionId"],
        "moduleId": node["moduleId"],
        "moduleName": MODULE_NAMES.get(node["moduleId"], node["moduleId"]),
        "name": node["nameEn"] if en and node.get("nameEn") else node["nameZh"],
        "nameZh": node["nameZh"],
        "kind": node["kind"],
        "terrain": profile["terrain"],
        "terrainLabel": profile["terrainEn"] if en else profile["terrainZh"],
        "customs": profile["customs"],
        "note": node["noteEn"] if en else node["noteZh"],
        "source": node["sourceNote"],
        "specialty": (special or {}).get("name" if not en else "nameEn", "") if special else "",
        "districtCount": len(sublocations.for_region(node)),
        "startYear": node["startYear"],
        "endYear": node["endYear"],
    }


def overview(locale: str = "zh", module: str = "") -> Dict[str, Any]:
    rows = [region_entry(n, locale) for n in openworld_map.REGIONS.values()]
    if module:
        rows = [r for r in rows if r["moduleId"] == module]
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for r in rows:
        grouped.setdefault(r["moduleName"], []).append(r)
    return {
        "count": len(rows),
        "modules": [
            {"module": k, "regions": sorted(v, key=lambda x: x["nameZh"])}
            for k, v in grouped.items()
        ],
    }


def detail(region_id: str, locale: str = "zh") -> Dict[str, Any]:
    node = openworld_map.get_region(region_id)
    if node is None:
        return {}
    entry = region_entry(node, locale)
    entry["districts"] = [
        {
            "districtId": d["districtId"],
            "name": d["en"] if locale == "en" else d["zh"],
            "nameZh": d["zh"],
            "kind": d["kind"],
            "scope": d.get("scope", "city"),
            "note": d["note"],
            "sourceNote": d.get("sourceNote", ""),
        }
        for d in sublocations.for_region(node)
    ]
    entry["neighbors"] = [
        {"regionId": nid, "name": (openworld_map.get_region(nid) or {}).get("nameZh", nid)}
        for nid in node.get("neighbors", [])
    ]
    return entry
