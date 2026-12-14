"""二十朝代官阶阶梯：同一套“军功/乡评/族望”门槛，不同朝代有不同官名。

不是点击升级；这里只换“名”与“秩”，门槛仍由军功、年岁、乡评、族望共同决定。
"""

from __future__ import annotations

from typing import Any, Dict, List

# 每模块四级：入门、佐贰、主官、高位。门槛由 career.OFFICES 统一给出。
LADDERS: Dict[str, List[Dict[str, str]]] = {
    "western_zhou": [{"zh": "下士", "en": "lower knight"}, {"zh": "中士", "en": "middle knight"}, {"zh": "上士", "en": "upper knight"}, {"zh": "大夫", "en": "grand officer"}],
    "spring_autumn": [{"zh": "士", "en": "retainer"}, {"zh": "大夫", "en": "grand officer"}, {"zh": "卿", "en": "minister"}, {"zh": "上卿", "en": "senior minister"}],
    "warring_states": [{"zh": "令史", "en": "clerk"}, {"zh": "县令", "en": "county magistrate"}, {"zh": "郡守", "en": "commandery governor"}, {"zh": "相", "en": "chancellor"}],
    "qin": [{"zh": "佐史", "en": "clerk"}, {"zh": "县令", "en": "county magistrate"}, {"zh": "郡守", "en": "commandery governor"}, {"zh": "御史", "en": "censor"}],
    "western_han": [{"zh": "掾史", "en": "clerk"}, {"zh": "县令", "en": "county magistrate"}, {"zh": "郡守", "en": "commandery governor"}, {"zh": "九卿", "en": "minister"}],
    "eastern_han": [{"zh": "孝廉", "en": "filial and incorrupt"}, {"zh": "郎官", "en": "palace gentleman"}, {"zh": "县令", "en": "county magistrate"}, {"zh": "郡守", "en": "commandery governor"}],
    "three_kingdoms": [{"zh": "军吏", "en": "army clerk"}, {"zh": "都尉", "en": "commandant"}, {"zh": "将军", "en": "general"}, {"zh": "都督", "en": "military governor"}],
    "western_jin": [{"zh": "主簿", "en": "registrar"}, {"zh": "县令", "en": "county magistrate"}, {"zh": "太守", "en": "governor"}, {"zh": "刺史", "en": "inspector"}],
    "eastern_jin": [{"zh": "参军", "en": "staff officer"}, {"zh": "太守", "en": "governor"}, {"zh": "刺史", "en": "inspector"}, {"zh": "将军", "en": "general"}],
    "northern_southern": [{"zh": "主簿", "en": "registrar"}, {"zh": "县令", "en": "county magistrate"}, {"zh": "太守", "en": "governor"}, {"zh": "将军", "en": "general"}],
    "sui": [{"zh": "县尉", "en": "county defender"}, {"zh": "县令", "en": "county magistrate"}, {"zh": "郡守", "en": "commandery governor"}, {"zh": "尚书", "en": "minister"}],
    "tang": [{"zh": "县尉", "en": "county defender"}, {"zh": "县令", "en": "county magistrate"}, {"zh": "刺史", "en": "prefect"}, {"zh": "侍郎", "en": "vice minister"}],
    "five_dynasties": [{"zh": "牙校", "en": "guard officer"}, {"zh": "都尉", "en": "commandant"}, {"zh": "节度使", "en": "military commissioner"}, {"zh": "枢密使", "en": "military commissioner-in-chief"}],
    "northern_song": [{"zh": "选人", "en": "selected official"}, {"zh": "知县", "en": "county magistrate"}, {"zh": "通判", "en": "assistant prefect"}, {"zh": "转运使", "en": "transport commissioner"}],
    "southern_song": [{"zh": "选人", "en": "selected official"}, {"zh": "知县", "en": "county magistrate"}, {"zh": "知州", "en": "prefect"}, {"zh": "宰执", "en": "chief councillor"}],
    "liao_jin_xia": [{"zh": "令史", "en": "clerk"}, {"zh": "县令", "en": "county magistrate"}, {"zh": "节度使", "en": "military commissioner"}, {"zh": "枢密使", "en": "military commissioner-in-chief"}],
    "yuan": [{"zh": "掾史", "en": "clerk"}, {"zh": "达鲁花赤", "en": "darughachi"}, {"zh": "路总管", "en": "circuit governor"}, {"zh": "中书", "en": "secretariat minister"}],
    "ming": [{"zh": "秀才", "en": "licentiate"}, {"zh": "举人", "en": "provincial graduate"}, {"zh": "进士", "en": "metropolitan graduate"}, {"zh": "尚书", "en": "minister"}],
    "qing": [{"zh": "童生", "en": "prefectural candidate"}, {"zh": "秀才", "en": "licentiate"}, {"zh": "举人", "en": "provincial graduate"}, {"zh": "进士", "en": "metropolitan graduate"}],
    "republic": [{"zh": "科员", "en": "clerk"}, {"zh": "县长", "en": "county head"}, {"zh": "厅长", "en": "department head"}, {"zh": "总长", "en": "minister"}],
}


def for_module(module_id: str) -> List[Dict[str, str]]:
    return [dict(x) for x in LADDERS.get(str(module_id or ""), [])]


def audit() -> Dict[str, Any]:
    missing = [m for m, rows in LADDERS.items() if len(rows) != 4 or not all(r.get("zh") and r.get("en") for r in rows)]
    return {"modules": len(LADDERS), "missing": missing, "ok": not missing}
