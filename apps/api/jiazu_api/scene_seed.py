"""千人千面的今日局面：给每场戏一个与本人有关的处境，而不是默认“打水/买盐”。"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional

from . import models

SITUATIONS = [
    {"id": "debt", "min_age": 15, "zh": "里正来催一笔旧账，数额不大，但日子里没有这笔余钱。", "hook": "这笔账是怎么欠下的？家里谁在回避它？"},
    {"id": "sick_kin", "min_age": 3, "home_only": True, "zh": "家里有人咳了一夜，天亮了还没停。药钱和今日的活计撞在一起。", "hook": "你准备先顾哪一头？"},
    {"id": "roof", "min_age": 7, "zh": "昨夜的风掀开了屋顶一角，雨水顺着梁滴在粮囤边。", "hook": "修屋顶要人、要草、要时间。"},
    {"id": "seed", "min_age": 7, "zh": "要下种了，家里的种子却只够一半田。", "hook": "借种、买种，还是少种一垄？"},
    {"id": "letter", "min_age": 7, "zh": "里门送来一封旧信，封泥已经裂了，寄信的人是你没听过的名字。", "hook": "这封信为什么现在才到？"},
    {"id": "guest", "min_age": 3, "zh": "一个远亲天没亮就到了，肩上落着露水，说只住一晚。", "hook": "他为什么来？家里拿什么待客？"},
    {"id": "dispute", "min_age": 7, "zh": "邻家说你家新垒的院墙占了他一尺地，两家人在门口站着。", "hook": "一寸土意味着什么？"},
    {"id": "festival", "min_age": 3, "zh": "社日快到了，里中要凑份子、备祭品，家家都得出一点。", "hook": "出多少，才既不丢脸又不伤家底？"},
    {"id": "animal", "min_age": 3, "zh": "家里的鸡一夜之间病了两只，剩下的也不肯吃食。", "hook": "是病，还是有人动了手？"},
    {"id": "rumor", "min_age": 12, "zh": "市上传来消息，说东边又要征丁，谁也不知道真假。", "hook": "信，还是不信？"},
    {"id": "mother_tired", "min_age": 0, "max_age": 6, "home_only": True, "zh": "母亲今天起得比往常晚，灶火还没生，她的手腕上有一道新勒痕。", "hook": "你只能看着，或发出一点声音。"},
    {"id": "visitor", "min_age": 0, "max_age": 6, "home_only": True, "zh": "有客人进门，带来一股外乡的尘土味。大人让你别出声。", "hook": "你听见了什么？"},
    {"id": "cold", "min_age": 0, "max_age": 6, "home_only": True, "zh": "夜里降温，屋里只有一床薄被。母亲把你往怀里拢了拢。", "hook": "冷从哪里来，谁能挡住？"},
    {"id": "school", "min_age": 7, "max_age": 14, "zh": "族中在商量要不要送孩子去学，名字点到你时，屋里静了一下。", "hook": "你想去吗？家里供得起吗？"},
    {"id": "errand", "min_age": 7, "max_age": 14, "zh": "长辈让你跑一趟腿，路不远，但天阴着，像要下雨。", "hook": "你一个人去，还是找个人同行？"},
    {"id": "friend", "min_age": 7, "max_age": 14, "zh": "同里的孩子约你去河边，说发现了一个地方，不许告诉大人。", "hook": "去，还是不去？"},
]

ACTION_SEEDS = {
    "farm": {"id": "farm", "zh": "田里的活计正到紧要处：水、草、虫，哪一样都不能拖。", "hook": "今日先做哪一件？"},
    "market_go": {"id": "market", "zh": "市上今日人多，价钱却比上回高；有人急着卖，有人急着买。", "hook": "你手里的贝，先换什么？"},
    "read": {"id": "read", "zh": "简上有一段话你反复读不通，越读越觉得它在说你。", "hook": "它说的是谁？"},
    "practice": {"id": "practice", "zh": "你写坏了一片简，手却不听使唤；越急越写不正。", "hook": "继续写，还是停一停？"},
    "salute": {"id": "salute", "zh": "你要见的长辈今日神色不对，屋里的空气比往常沉。", "hook": "他/她在等你说什么？"},
    "greet": {"id": "greet", "zh": "你要招呼的人似乎有心事，回应比平日慢半拍。", "hook": "你问，还是不问？"},
    "cook": {"id": "cook", "zh": "灶上只剩半把柴，锅里的东西却还没熟。", "hook": "先添柴，还是先省着？"},
}


def _hash(key: str) -> int:
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16)


def build(char: models.Character, action_id: str, gs: int, members: Optional[List[models.Character]] = None, at_home: bool = True) -> Dict[str, Any]:
    attrs = dict(char.attributes or {})
    age = float(char.age_gy or 0.0)
    recent = list(attrs.get("recentSeeds") or [])
    action_seed = ACTION_SEEDS.get(action_id)
    if action_seed:
        chosen = dict(action_seed)
    else:
        candidates = [
            s for s in SITUATIONS
            if age >= s.get("min_age", 0) and age <= s.get("max_age", 200)
            and s["id"] not in recent and (at_home or not s.get("home_only"))
        ]
        if not candidates:
            candidates = [
                s for s in SITUATIONS
                if age >= s.get("min_age", 0) and age <= s.get("max_age", 200)
                and (at_home or not s.get("home_only"))
            ]
        if not candidates:
            candidates = [{"id": "waystation", "zh": "你跟着行旅停在一处陌生的檐下，四周的口音和气味都不是家里的。", "hook": "这里的人会怎么看你？"}]
        idx = _hash("{}:{}:{}".format(char.id, gs // 3600, action_id)) % max(1, len(candidates))
        chosen = dict(candidates[idx])
    personal = str(attrs.get("birthPremise") or "").strip()
    text = chosen.get("zh", "")
    if personal:
        text += "你心里还记着一句话：{}。".format(personal[:60])
    if members:
        names = [m.name for m in members if m.id != char.id][:2]
        if names:
            text += "家里有{}。".format("、".join(names))
    recent = (recent + [chosen["id"]])[-6:]
    attrs["recentSeeds"] = recent
    char.attributes = attrs
    return {
        "id": chosen["id"],
        "title": chosen.get("title") or "",
        "situation": text,
        "hook": chosen.get("hook", ""),
    }
