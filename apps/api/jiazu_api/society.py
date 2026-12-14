"""世相总览：农桑、阶层、名望、民风、节庆、气象地理、商贸、金融、职业、政体军事。

这一层不是另起一套数值游戏，而是把历史制度、家户经济、职业与名望
组织成可读、可行动、可验证的社会界面。当前实现为 P1 可玩骨架：
- 农桑/金融有真实家户字段与结算；
- 职业/名望/军政有状态与接口；
- 节庆/地理/商贸/民风以当前时代/地点的制度卡呈现。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from . import locations, market, models, protocol
from .repositories import new_id

GS_YEAR = 31_556_952
GS_DAY = 86_400

CLASSES = {
    "noble": {"zh": "贵族", "en": "noble", "note": "宗秩/封邑在身，礼数与赋役不同"},
    "commoner": {"zh": "庶人", "en": "commoner", "note": "编户齐民，农桑为本"},
    "servant": {"zh": "臣役", "en": "servant", "note": "隶属主家，行动受主家约束"},
}

OCCUPATIONS: Dict[str, Dict[str, Any]] = {
    "shi": {"zh": "士", "en": "scholar-official", "income": 1.2, "workplace": "官署/学宫", "classes": {"noble", "commoner"}, "min_age": 7},
    "nong": {"zh": "农", "en": "farmer", "income": 0.8, "workplace": "田间", "classes": {"commoner", "servant"}, "min_age": 7},
    "gong": {"zh": "工", "en": "artisan", "income": 0.9, "workplace": "工坊", "classes": {"commoner", "servant"}, "min_age": 7},
    "shang": {"zh": "商", "en": "merchant", "income": 1.1, "workplace": "市集", "classes": {"commoner"}, "min_age": 12},
    "yi": {"zh": "医", "en": "physician", "income": 0.9, "workplace": "闾里/药庐", "classes": {"commoner"}, "min_age": 12},
    "li": {"zh": "吏", "en": "clerk", "income": 0.8, "workplace": "里门/官署", "classes": {"commoner", "noble"}, "min_age": 15},
    "jun": {"zh": "军", "en": "soldier", "income": 0.7, "workplace": "营地", "classes": {"commoner", "noble"}, "min_age": 15},
    "wu": {"zh": "巫", "en": "diviner", "income": 0.8, "workplace": "宗庙", "classes": {"commoner"}, "min_age": 12},
    "yi_servant": {"zh": "役", "en": "servant", "income": 0.4, "workplace": "主家", "classes": {"servant"}, "min_age": 7},
}

CUSTOMS = [
    {"zh": "孝", "en": "filial piety", "note": "晨昏定省、父母在不敢远游"},
    {"zh": "义", "en": "righteousness", "note": "重然诺、报恩、护族"},
    {"zh": "礼", "en": "rites", "note": "称谓、座次、婚丧、乡饮酒"},
    {"zh": "面子", "en": "face", "note": "不揭短、不当众辱人"},
    {"zh": "忍", "en": "endurance", "note": "能忍饥寒、能等时势"},
    {"zh": "命", "en": "fate", "note": "敬天时、畏鬼神，不强求"},
]

FESTIVALS = [
    {"id": "chunshe", "month": 2, "day": 1, "zh": "春社", "en": "Spring Earth Rite", "effect": "祭社、祈年；市集稍盛"},
    {"id": "shangsi", "month": 3, "day": 3, "zh": "上巳", "en": "Shangsi", "effect": "临水祓禊；青年男女可远足"},
    {"id": "changxin", "month": 7, "day": 1, "zh": "尝新", "en": "First Harvest", "effect": "荐新于祖；农事忙"},
    {"id": "qiushe", "month": 8, "day": 1, "zh": "秋社", "en": "Autumn Earth Rite", "effect": "报秋、宴饮；婚配议亲"},
    {"id": "laji", "month": 12, "day": 8, "zh": "腊祭", "en": "La Rite", "effect": "祭祖、驱疫、岁终结算"},
]

GEO = {
    "li_feng": {"terrain": "渭水平原", "terrainEn": "Wei River plain", "climate": "温带半湿润", "products": ["粟", "麻", "陶"]},
    "hao_jing": {"terrain": "王畿都城", "terrainEn": "royal capital", "climate": "温带半湿润", "products": ["青铜", "丝", "贝"]},
    "luo_yi": {"terrain": "伊洛河谷", "terrainEn": "Yi-Luo valley", "climate": "温带半湿润", "products": ["粟", "漆", "陶"]},
    "qi_yingqiu": {"terrain": "滨海盐碱地", "terrainEn": "coastal salt flats", "climate": "海洋性", "products": ["盐", "鱼", "麻"]},
    "lu_qufu": {"terrain": "泗水丘陵", "terrainEn": "Si River hills", "climate": "温带", "products": ["桑", "粟", "礼器"]},
    "jin_tang": {"terrain": "汾河谷地", "terrainEn": "Fen River valley", "climate": "大陆性", "products": ["马", "盐", "戎器"]},
}

TRADE_ROUTES = [
    {"from": "li_feng", "to": "hao_jing", "goods": ["粟", "麻布"], "days": 1},
    {"from": "hao_jing", "to": "luo_yi", "goods": ["青铜", "贝"], "days": 3},
    {"from": "luo_yi", "to": "qi_yingqiu", "goods": ["盐", "鱼"], "days": 6},
    {"from": "luo_yi", "to": "jin_tang", "goods": ["马", "戎器"], "days": 5},
]


def _attr(char: models.Character) -> Dict[str, Any]:
    return dict(char.attributes or {})


def _soc(char: models.Character) -> Dict[str, Any]:
    attrs = _attr(char)
    return dict(attrs.get("society") or {})


def _save_soc(char: models.Character, soc: Dict[str, Any]) -> None:
    attrs = _attr(char)
    attrs["society"] = soc
    char.attributes = attrs


def current_occupation(char: models.Character, rank: str) -> str:
    key = str(_soc(char).get("occupation") or "")
    if key in OCCUPATIONS:
        return key
    return "shi" if rank == "noble" else ("yi_servant" if rank == "servant" else "nong")


def festival(gs: int, locale: str = "zh") -> Optional[Dict[str, Any]]:
    # reuse simple month/day from clock labels via kernel? avoid routes cycle
    year = int(gs // GS_YEAR)
    rem = gs % GS_YEAR
    month = int((rem / GS_DAY) // 30.44) + 1
    day = int(((rem / GS_DAY) - (month - 1) * 30.44)) + 1
    for f in FESTIVALS:
        if f["month"] == month and abs(f["day"] - day) <= 1:
            return {**f, "label": f["en"] if locale == "en" else f["zh"]}
    return None


async def state(session: AsyncSession, char: models.Character, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    social = await protocol.social_state(session, char)
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    identity = await session.get(models.Identity, char.identity_id)
    zong = await session.get(models.Zong, char.zong_id) if char.zong_id else None
    rank = social.get("rank") or "commoner"
    occ_key = current_occupation(char, rank)
    occ = OCCUPATIONS[occ_key]
    soc = _soc(char)
    reputation = dict(soc.get("reputation") or {})
    reputation.setdefault("local", 50)
    reputation.setdefault("clan", 50)
    reputation.setdefault("fame", 30)
    reputation.setdefault("honor", 50)
    geo = GEO.get(char.location_id, GEO["li_feng"])
    fest = festival(gs, locale)
    career_data: Dict[str, Any] = {}
    try:
        from . import career as career_mod

        career_data = await career_mod.state(session, char, locale)
    except Exception:
        career_data = {}
    weather = "Rain" if (gs // GS_DAY) % 7 == 0 else "Clear"
    # 农桑：田亩、存粮、季节
    month = int(((gs % GS_YEAR) / GS_DAY) // 30.44) + 1
    season_factor = 0.0 if month in (11, 12, 1) else (0.55 if month in (2, 3) else (1.0 if month in (4, 5, 6, 7) else 0.75))
    try:
        from . import fiscal as fiscal_mod
        fiscal_data = await fiscal_mod.current(session, char, gs, locale)
    except Exception:
        fiscal_data = {"known": False}
    try:
        from . import era_law, openworld
        _module = str((openworld.era_context(char, int(gs)) or {}).get("moduleId") or "")
        law_data = era_law.for_module(_module)
    except Exception:
        law_data = {"known": False}
    try:
        from . import exam as exam_mod
        exam_data = await exam_mod.current(session, char, gs, locale)
    except Exception:
        exam_data = {"known": False}
    try:
        from . import military as military_mod
        military_data = await military_mod.current(session, char, gs, locale)
    except Exception:
        military_data = {"known": False}
    try:
        from . import ritual as ritual_mod
        ritual_data = await ritual_mod.current(session, char, gs, locale)
    except Exception:
        ritual_data = {"known": False}
    try:
        from . import school as school_mod
        school_data = await school_mod.current(session, char, gs, locale)
    except Exception:
        school_data = {"known": False}
    try:
        from . import banquet as banquet_mod
        banquet_data = await banquet_mod.current(session, char, gs, locale)
    except Exception:
        banquet_data = {"known": False}
    try:
        from . import censor as censor_mod
        censor_data = await censor_mod.current(session, char, gs, locale)
    except Exception:
        censor_data = {"known": False}
    try:
        from . import frontier as frontier_mod
        frontier_data = await frontier_mod.current(session, char, gs, locale)
    except Exception:
        frontier_data = {"known": False}
    try:
        from . import disaster as disaster_mod
        disaster_data = await disaster_mod.current(session, char, gs, locale)
    except Exception:
        disaster_data = {"known": False}
    try:
        from . import caravan_expedition as caravan_mod
        caravan_data = await caravan_mod.current(session, char, gs, locale)
    except Exception:
        caravan_data = {"known": False}
    try:
        from . import shipping as shipping_mod
        shipping_data = await shipping_mod.current(session, char, gs, locale)
    except Exception:
        shipping_data = {"known": False}
    try:
        from . import achievements as ach_mod
        achievements_data = await ach_mod.state(session, char, gs, locale)
    except Exception:
        achievements_data = {"achievements": [], "total": 0}
    try:
        from . import battle as battle_mod
        battle_data = await battle_mod.current(session, char, gs, locale)
    except Exception:
        battle_data = {"known": False}
    try:
        from . import festival_activity as festival_mod
        festival_data = await festival_mod.current(session, char, gs, locale)
    except Exception:
        festival_data = {"festival": None, "canJoin": False}
    try:
        from . import calendar as calendar_mod
        calendar_data = calendar_mod.overview(gs, locale)
    except Exception:
        calendar_data = {"next": []}
    try:
        from . import publicevents as public_mod
        public_event_data = await public_mod.current(session, char, gs, locale)
    except Exception:
        public_event_data = {"active": False}
    try:
        from . import clan as clan_mod
        clan_data = await clan_mod.current(session, char)
    except Exception:
        clan_data = {"active": False}
    return {
        "class": rank,
        "classLabel": CLASSES.get(rank, CLASSES["commoner"])[ "en" if en else "zh"],
        "classNote": CLASSES.get(rank, CLASSES["commoner"])["note"],
        "identityTier": social.get("identityTier"),
        "occupation": occ_key,
        "occupationLabel": occ["en" if en else "zh"],
        "workplace": occ["workplace"],
        "allowedOccupations": [
            {"id": k, "label": v["en" if en else "zh"], "workplace": v["workplace"], "income": v["income"]}
            for k, v in OCCUPATIONS.items()
            if rank in v["classes"] and float(char.age_gy or 0) >= v["min_age"]
        ],
        "reputation": {k: int(v) for k, v in reputation.items()},
        "reputationLabel": {
            "local": "乡评" if not en else "local standing",
            "clan": "族望" if not en else "clan standing",
            "fame": "名声" if not en else "fame",
            "honor": "德行" if not en else "virtue",
        },
        "agriculture": {
            "landMu": round(float(getattr(household, "land_mu", 0) or 0), 2),
            "grainDou": round(float(getattr(household, "grain_dou", 0) or 0), 2),
            "month": month,
            "seasonFactor": round(season_factor, 2),
            **agrarian_of(household),
            "note": "冬月不耕；春耕、夏耘、秋收。佃田须交租，水浇地增产。" if not en else "No ploughing in deep winter; tenant land pays rent, irrigated land yields more.",
        },
        "festival": fest,
        "festivals": [
            {"id": f["id"], "label": f["en" if en else "zh"], "month": f["month"], "effect": f["effect"]}
            for f in FESTIVALS
        ],
        "geography": {
            "locationId": char.location_id,
            "name": locations.location_label(char.location_id, locale),
            "terrain": geo["terrainEn"] if en else geo["terrain"],
            "climate": geo["climate"],
            "products": geo["products"],
        },
        "weather": "Rain" if en and weather == "Rain" else ("雨" if weather == "Rain" else ("Clear" if en else "晴")),
        "commerce": {
            "goods": market.priced_goods(identity.era_tag if identity else "pre_qin", gs),
            "routes": TRADE_ROUTES,
            "marketState": market.harvest_label_en(gs) if en else market.harvest_label(gs),
        },
        "finance": _finance_payload(household, gs),
        "fiscal": fiscal_data,
        "law": law_data,
        "exam": exam_data,
        "militarySystem": military_data,
        "ritual": ritual_data,
        "school": school_data,
        "banquet": banquet_data,
        "censor": censor_data,
        "frontier": frontier_data,
        "disaster": disaster_data,
        "caravan": caravan_data,
        "shipping": shipping_data,
        "achievements": achievements_data,
        "battle": battle_data,
        "festivalActivity": festival_data,
        "calendar": calendar_data,
        "publicEvent": public_event_data,
        "clanEstate": clan_data,
        "polity": {
            "state": "西周王畿" if not en else "Western Zhou royal domain",
            "rank": social.get("rankLabel"),
            "office": career_data.get("officeLabel") or soc.get("office") or ("无" if not en else "none"),
            "officeKey": career_data.get("office", "none"),
            "merit": career_data.get("merit", int(soc.get("merit") or 0)),
            "nextOffice": career_data.get("nextOffice"),
            "military": soc.get("military") or ("未役" if not en else "not serving"),
            "canServe": bool(char.gender == "male" and float(char.age_gy or 0) >= 15 and rank != "servant"),
            "canDrill": bool(career_data.get("canDrill")),
            "tax": "什一税/籍田" if not en else "tithe / royal field levy",
        },
        "customs": CUSTOMS,
        "note": "制度卡不是任务清单：同一制度对不同阶层/年龄/地域的人意味着不同的事。" if not en else "Institutions are not quests; they mean different things to different classes, ages and places.",
    }


async def set_occupation(session: AsyncSession, char: models.Character, occupation_id: str, gs: int, locale: str = "zh") -> Dict[str, Any]:
    social = await protocol.social_state(session, char)
    rank = social.get("rank") or "commoner"
    occ = OCCUPATIONS.get(occupation_id)
    if occ is None or rank not in occ["classes"] or float(char.age_gy or 0) < occ["min_age"]:
        raise ValueError("NOT_ALLOWED")
    soc = _soc(char)
    soc["occupation"] = occupation_id
    _save_soc(char, soc)
    attrs = dict(char.attributes or {})
    attrs["occupation"] = occ["zh"]
    char.attributes = attrs
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="society.occupation",
        payload={"occupation": occupation_id, "label": occ["zh"]}, game_seconds=int(gs),
    ))
    return await state(session, char, gs, locale)


def _loan_rate(char: models.Character, gs: int) -> float:
    """月息：按当代经济/物价水平给出一个保守区间，约 1.5%–4.5%/月。"""
    try:
        from . import era_economy, openworld
        module_id = str((openworld.era_context(char, gs) or {}).get("moduleId") or "")
        econ = era_economy.for_module(module_id)
        idx = float(econ.get("priceIndex") or 1.0)
        return round(min(0.045, max(0.015, 0.015 + (idx - 1.0) * 0.035)), 4)
    except Exception:
        return 0.02


def _finance_payload(household: Any, gs: int) -> Dict[str, Any]:
    debt = round(float(getattr(household, "debt_bei", 0) or 0), 2) if household is not None else 0.0
    credit = round(float(getattr(household, "credit_score", 0.5) or 0.5), 2) if household is not None else 0.5
    wealth = float(getattr(household, "wealth_bei", 0) or 0) if household is not None else 0.0
    fin = dict(getattr(household, "finance", {}) or {}) if household is not None else {}
    loan = dict(fin.get("loan") or {}) if isinstance(fin.get("loan"), dict) else {}
    due_gs = int(loan.get("dueGs") or 0)
    overdue_days = max(0, int((gs - due_gs) // GS_DAY)) if due_gs and gs > due_gs else 0
    due_in_days = max(0, int((due_gs - gs) // GS_DAY)) if due_gs and gs <= due_gs else 0
    return {
        "debtBei": debt,
        "credit": credit,
        "loanLimitBei": round(max(0.0, (wealth + 10) * credit), 2),
        "instruments": ["族产借贷", "合会", "典当", "赊买"],
        "currency": (lambda: "")(),
        "loan": {
            "active": bool(loan and debt > 0),
            "principal": round(float(loan.get("principal") or 0), 2),
            "rateMonthly": round(float(loan.get("rate") or 0), 4),
            "dueInDays": due_in_days,
            "overdueDays": overdue_days,
            "dueGs": due_gs,
        },
    }


async def finance(session: AsyncSession, char: models.Character, action: str, amount: float, gs: int, locale: str = "zh") -> Dict[str, Any]:
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    amount = round(abs(float(amount)), 2)
    fin = dict(household.finance or {})
    loan = dict(fin.get("loan") or {}) if isinstance(fin.get("loan"), dict) else {}
    now = int(gs)
    # 逾期：下一次办理钱法时先结逾期罚息，避免在 GET 状态里偷偷改数据。
    if loan and now > int(loan.get("dueGs") or 0) and float(household.debt_bei or 0) > 0:
        penalty = round(float(household.debt_bei or 0) * 0.05, 2)
        household.debt_bei = round(float(household.debt_bei or 0) + penalty, 2)
        household.credit_score = round(max(0.1, float(household.credit_score or 0.5) - 0.08), 2)
        loan["penalty"] = round(float(loan.get("penalty") or 0) + penalty, 2)
        loan["dueGs"] = now + 30 * GS_DAY
        fin["loan"] = loan
        household.finance = fin
    if action == "borrow":
        limit = max(0.0, (float(household.wealth_bei or 0) + 10) * float(household.credit_score or 0.5))
        if amount <= 0 or amount > limit:
            raise ValueError("LIMIT")
        rate = _loan_rate(char, now)
        principal = round(float(loan.get("principal") or 0) + amount, 2) if loan else amount
        due_gs = int(loan.get("dueGs") or 0) if loan and int(loan.get("dueGs") or 0) > now else now + 30 * GS_DAY
        fin["loan"] = {"principal": principal, "rate": rate, "dueGs": due_gs, "borrowGs": int(loan.get("borrowGs") or now)}
        household.finance = fin
        household.debt_bei = round(float(household.debt_bei or 0) + amount, 2)
        household.wealth_bei = round(float(household.wealth_bei or 0) + amount, 2)
        household.credit_score = round(max(0.1, float(household.credit_score or 0.5) - 0.02), 2)
        action_label = "借入"
    elif action == "repay":
        debt = float(household.debt_bei or 0)
        if amount <= 0 or amount > debt or amount > float(household.wealth_bei or 0):
            raise ValueError("CANNOT_REPAY")
        household.debt_bei = round(debt - amount, 2)
        household.wealth_bei = round(float(household.wealth_bei or 0) - amount, 2)
        household.credit_score = round(min(1.0, float(household.credit_score or 0.5) + 0.03), 2)
        if float(household.debt_bei or 0) <= 0.009:
            fin.pop("loan", None)
            household.debt_bei = 0.0
        elif loan:
            loan["principal"] = round(max(0.0, float(loan.get("principal") or 0) - amount), 2)
            fin["loan"] = loan
        household.finance = fin
        action_label = "偿还"
    else:
        raise ValueError("BAD_ACTION")
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="society.finance",
        payload={"action": action, "amount": amount, "debt": household.debt_bei, "rate": (household.finance or {}).get("loan", {}).get("rate")}, game_seconds=int(gs),
    ))
    return await state(session, char, gs, locale)


def agrarian_of(household: Optional[models.Household]) -> Dict[str, Any]:
    if household is None:
        return {"ownedMu": 0.0, "tenantMu": 0.0, "irrigatedMu": 0.0, "irrigationLevel": 0, "rentRate": 0.5}
    fin = dict(household.finance or {})
    total = float(household.land_mu or 0)
    owned = float(fin.get("ownedMu") if fin.get("ownedMu") is not None else total)
    tenant = float(fin.get("tenantMu") or 0)
    if owned + tenant <= 0:
        owned = max(0.0, total)
    return {
        "ownedMu": round(max(0.0, owned), 2),
        "tenantMu": round(max(0.0, tenant), 2),
        "irrigatedMu": round(max(0.0, float(fin.get("irrigatedMu") or 0)), 2),
        "irrigationLevel": int(fin.get("irrigationLevel") or 0),
        "rentRate": round(max(0.0, min(1.0, float(fin.get("rentRate") if fin.get("rentRate") is not None else 0.5))), 2),
    }


async def lease(session: AsyncSession, char: models.Character, action: str, mu: float, gs: int, locale: str = "zh") -> Dict[str, Any]:
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    mu = round(abs(float(mu)), 2)
    if mu <= 0 or mu > 200:
        raise ValueError("BAD_AMOUNT")
    ag = agrarian_of(household)
    fin = dict(household.finance or {})
    if action == "take":
        deposit = round(mu * 0.5, 2)
        if float(household.wealth_bei or 0) < deposit:
            raise ValueError("NOT_ENOUGH")
        household.wealth_bei = round(float(household.wealth_bei or 0) - deposit, 2)
        ag["tenantMu"] = round(ag["tenantMu"] + mu, 2)
        fin["leaseDeposit"] = round(float(fin.get("leaseDeposit") or 0) + deposit, 2)
        message = "你佃入{}亩田，押贝{}。秋收后按{}成租。".format(mu, deposit, int(ag["rentRate"] * 10))
    elif action == "release":
        if ag["tenantMu"] < mu:
            raise ValueError("TOO_MUCH")
        ag["tenantMu"] = round(ag["tenantMu"] - mu, 2)
        message = "你退佃{}亩田。".format(mu)
    else:
        raise ValueError("BAD_ACTION")
    fin.update(ag)
    fin["tenancy"] = "tenant" if ag["tenantMu"] > 0 else "owner"
    household.finance = fin
    household.land_mu = round(ag["ownedMu"] + ag["tenantMu"], 2)
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="agrarian.lease",
                             payload={"action": action, "mu": mu, "agrarian": ag}, game_seconds=int(gs)))
    return {"agrarian": ag, "message": message}


async def irrigate(session: AsyncSession, char: models.Character, mu: float, gs: int, locale: str = "zh") -> Dict[str, Any]:
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        raise ValueError("NO_HOUSEHOLD")
    if float(char.age_gy or 0.0) < 15.0:
        raise ValueError("TOO_YOUNG")
    mu = round(abs(float(mu)), 2)
    if mu <= 0 or mu > 100:
        raise ValueError("BAD_AMOUNT")
    ag = agrarian_of(household)
    if ag["irrigatedMu"] + mu > ag["ownedMu"] + ag["tenantMu"] + 0.001:
        raise ValueError("TOO_MUCH")
    cost = round(mu * 2.0, 2)
    if float(household.wealth_bei or 0) < cost:
        raise ValueError("NOT_ENOUGH")
    household.wealth_bei = round(float(household.wealth_bei or 0) - cost, 2)
    ag["irrigatedMu"] = round(ag["irrigatedMu"] + mu, 2)
    ag["irrigationLevel"] = max(ag["irrigationLevel"], int(ag["irrigatedMu"] // 5))
    fin = dict(household.finance or {})
    fin.update(ag)
    fin["waterWorks"] = int(fin.get("waterWorks") or 0) + 1
    household.finance = fin
    session.add(models.Event(id=new_id("ev"), character_id=char.id, type="agrarian.irrigate",
                             payload={"mu": mu, "cost": cost, "irrigation": ag}, game_seconds=int(gs)))
    return {"agrarian": ag, "message": "你修了{}亩水浇地，耗贝{}。".format(mu, cost)}


async def work_land(session: AsyncSession, char: models.Character, gs: int) -> Dict[str, Any]:
    household = await session.get(models.Household, char.household_id) if char.household_id else None
    if household is None:
        return {"ok": False, "reason": "NO_HOUSEHOLD"}
    month = int(((gs % GS_YEAR) / GS_DAY) // 30.44) + 1
    if month in (11, 12, 1):
        return {"ok": False, "reason": "WINTER"}
    # 每游戏日最多一次农事结算
    fin = dict(household.finance or {})
    last = int(fin.get("lastFarmGs") or 0)
    if last and int(gs) - last < GS_DAY:
        return {"ok": False, "reason": "ALREADY"}
    ag = agrarian_of(household)
    factor = 0.55 if month in (2, 3) else (1.0 if month in (4, 5, 6, 7) else 0.75)
    irrigated = min(ag["irrigatedMu"], ag["ownedMu"] + ag["tenantMu"])
    water_bonus = 1.0 + 0.12 * irrigated
    gross = round((ag["ownedMu"] + ag["tenantMu"]) * 1.6 * factor * water_bonus, 2)
    rent = round(ag["tenantMu"] * 1.6 * factor * ag["rentRate"], 2)
    gain = round(max(0.0, gross - rent), 2)
    household.grain_dou = round(float(household.grain_dou or 0) + gain, 2)
    fin["lastFarmGs"] = int(gs)
    fin.update(ag)
    fin["rentPaidTotal"] = round(float(fin.get("rentPaidTotal") or 0) + rent, 2)
    household.finance = fin
    session.add(models.Event(
        id=new_id("ev"), character_id=char.id, type="society.harvest",
        payload={"grossDou": gross, "rentDou": rent, "gainDou": gain, "month": month, "irrigatedMu": irrigated},
        game_seconds=int(gs),
    ))
    return {"ok": True, "gainDou": gain, "grossDou": gross, "rentDou": rent, "reason": ""}


async def add_reputation(session: AsyncSession, char: models.Character, local: int = 0, clan: int = 0, fame: int = 0, honor: int = 0) -> None:
    soc = _soc(char)
    rep = dict(soc.get("reputation") or {})
    for key, delta in (("local", local), ("clan", clan), ("fame", fame), ("honor", honor)):
        if delta:
            rep[key] = max(0, min(100, int(rep.get(key, 50)) + int(delta)))
    soc["reputation"] = rep
    _save_soc(char, soc)


async def military(session: AsyncSession, char: models.Character, action: str, gs: int, locale: str = "zh") -> Dict[str, Any]:
    en = locale == "en"
    social = await protocol.social_state(session, char)
    if action == "join":
        if char.gender != "male" or float(char.age_gy or 0) < 15 or social.get("rank") == "servant":
            raise ValueError("NOT_ALLOWED")
        soc = _soc(char)
        soc["military"] = "服役"
        _save_soc(char, soc)
        await add_reputation(session, char, local=1, fame=2, honor=2)
        session.add(models.Event(id=new_id("ev"), character_id=char.id, type="society.military",
                                 payload={"action": "join"}, game_seconds=int(gs)))
    elif action == "leave":
        soc = _soc(char)
        soc["military"] = "归田"
        _save_soc(char, soc)
        session.add(models.Event(id=new_id("ev"), character_id=char.id, type="society.military",
                                 payload={"action": "leave"}, game_seconds=int(gs)))
    else:
        raise ValueError("BAD_ACTION")
    return await state(session, char, gs, locale)
