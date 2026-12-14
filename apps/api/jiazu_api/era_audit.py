"""按朝代的制度内容覆盖审计：任务/赛季事件/里中公事/社团公事/市集货品。"""

from __future__ import annotations

from typing import Any, Dict, List

from . import associations, era_community, era_craft, era_events, era_tasks, market, openworld_map, stages


def audit() -> Dict[str, Any]:
    errors: List[str] = []
    module_ids = [m[0] for m in stages.MODULES]
    for module_id in module_ids:
        if module_id not in era_tasks.ERA_TASK_TEMPLATES:
            errors.append("{} missing era tasks".format(module_id))
        if module_id not in era_events.ERA_EVENTS:
            errors.append("{} missing era events".format(module_id))
        if module_id not in era_community.ERA_COMMUNITY:
            errors.append("{} missing era community".format(module_id))
        if module_id not in associations.PROJECTS_BY_MODULE:
            errors.append("{} missing era projects".format(module_id))
        if module_id not in market.MODULE_GOODS:
            errors.append("{} missing era market goods".format(module_id))
        if module_id not in era_craft.MODULE_CRAFT:
            errors.append("{} missing era craft item".format(module_id))
    for rid in market.REGION_SPECIALTY:
        if openworld_map.get_region(rid) is None:
            errors.append("market specialty references missing region {}".format(rid))
    errors.extend(era_tasks.validate())
    errors.extend(era_events.validate())
    errors.extend(era_community.validate())
    errors.extend(era_craft.validate())
    return {
        "ok": not errors,
        "errors": errors,
        "modules": len(module_ids),
        "tasks": sum(len(v) for v in era_tasks.ERA_TASK_TEMPLATES.values()),
        "seasonEvents": sum(len(v) for v in era_events.ERA_EVENTS.values()),
        "communityEvents": sum(len(v) for v in era_community.ERA_COMMUNITY.values()),
        "projectKinds": sum(len(v) for v in associations.PROJECTS_BY_MODULE.values()),
        "marketGoods": sum(len(v) for v in market.MODULE_GOODS.values()),
        "regionSpecialties": len(market.REGION_SPECIALTY),
        "craftItems": len(era_craft.MODULE_CRAFT),
    }
