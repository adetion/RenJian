"""游魂旁观：不降生也能读的公开历史切片（不含玩家私密场景）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import models, stages
from . import clock_labels, game_seconds_now, get_db, request_locale

router = APIRouter(tags=["spectate"])


@router.get("/v1/spectate")
async def spectate(
    session: AsyncSession = Depends(get_db),
    locale: str = Depends(request_locale),
    limit: int = Query(default=6, ge=1, le=12),
) -> dict:
    gs = game_seconds_now()
    year = int(gs // 31_556_952)
    worlds = list(
        (
            await session.execute(
                select(models.WorldEvent)
                .where(models.WorldEvent.game_year <= year)
                .order_by(models.WorldEvent.game_year.desc())
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    stories = [
        {
            "id": "we_" + w.id,
            "kind": "world",
            "title": w.title_en if locale == "en" else w.title_zh,
            "era": "{}年".format(w.game_year) if locale != "en" else "Year {}".format(w.game_year),
            "excerpt": (w.summary_en if locale == "en" else w.summary_zh) or "",
            "source": w.source_ref,
        }
        for w in worlds
    ]
    labels = clock_labels(gs)
    stage = stages.current(int(labels.get("gameYear") or 0), labels.get("yearLabel", ""), labels.get("eraTag", ""))
    en = locale == "en"
    demo = {
        "title": "A life in the mortal world" if en else "一个人的一生",
        "era": "{} · {}".format(stage.get("dynasty", ""), stage.get("stage", "")),
        "intro": (
            "You are a soul before birth. Walk through one ordinary life first; nothing here is saved."
            if en else "你是一个尚未降生的游魂。先看一个普通人的一生；这里发生的事不会保存。"
        ),
        "steps": [
            {
                "id": "birth",
                "age": "0",
                "scene": "A thatched house at dusk. The stove is low; someone is washing a newborn in warm water." if en else "黄昏的茅屋，灶火将熄。有人在温水里洗一个刚出生的孩子。",
                "choices": [
                    {"id": "grab", "label": "Grab your father's sleeve" if en else "抓住父亲的衣角", "result": "His hand stops. He looks down at you for the first time." if en else "父亲的手停住了。他第一次低头看你。"},
                    {"id": "cry", "label": "Cry at the cold" if en else "被冷风激得哭出声", "result": "Your mother wraps you tighter. The room remembers your voice." if en else "母亲把你裹紧。屋子里从此记住了你的声音。"},
                    {"id": "watch", "label": "Watch the stove fire" if en else "盯着灶火看", "result": "You cannot speak yet, but the fire is the first thing you truly see." if en else "你还不会说话，但灶火是你真正看见的第一样东西。"},
                ],
            },
            {
                "id": "child",
                "age": "7",
                "scene": "Spring. The field is wet. Your father is mending a plough; a neighbour's boy is going to the market." if en else "春天，田里还湿。父亲在修耒耜，邻家的孩子要去市集。",
                "choices": [
                    {"id": "field", "label": "Follow your father to the field" if en else "跟父亲下田", "result": "Your palms blister before noon. In the evening he says nothing, but gives you the larger bowl." if en else "不到中午你的手心就磨出了泡。晚上父亲没说话，只把大碗推给你。"},
                    {"id": "school", "label": "Ask to learn characters" if en else "求母亲让你识字", "result": "The old scribe draws your name in the dirt. You copy it until the light goes." if en else "老书吏把你的名字画在土上。你描到天黑。"},
                    {"id": "market", "label": "Sneak to the market" if en else "偷偷跟去市集", "result": "You see cowries change hands and understand, for the first time, that things have prices." if en else "你看见贝币换手，第一次明白东西是有价钱的。"},
                ],
            },
            {
                "id": "adult",
                "age": "15",
                "scene": "A bad harvest. The household has one last measure of millet; the village asks for grain for the dyke." if en else "荒年。家里只剩最后一斗粟，里中却来问修渠的粮。",
                "choices": [
                    {"id": "home", "label": "Keep the grain for the family" if en else "把粮留给自己家", "result": "Your family eats. The dyke is not repaired. Next spring, the water comes." if en else "你家吃上了。渠没有修。第二年春天，水来了。"},
                    {"id": "village", "label": "Give the grain to the village" if en else "把粮交给里中", "result": "The dyke is repaired. Your name is remembered in the local record, and your family goes hungry." if en else "渠修成了。里志记下了你的名字，你家却饿了一冬。"},
                    {"id": "leave", "label": "Take your share and leave" if en else "带上自己那份，离开", "result": "You walk out of the hamlet at dawn. You do not know yet whether you will come back." if en else "天没亮你就出了里门。你还不知道会不会回来。"},
                ],
            },
            {
                "id": "elder",
                "age": "50",
                "scene": "Your son is called for service. The road is long; the household needs him. Your own back aches when you stand." if en else "你的儿子被点了服役。路很远，家里也需要他。你站起来时，自己的背先疼了。",
                "choices": [
                    {"id": "hide", "label": "Hide him in the house" if en else "把他藏在屋里", "result": "The clerks search twice. They take the neighbour's son instead. You do not sleep that night." if en else "里吏搜了两遍，带走了邻家的儿子。你一夜没睡。"},
                    {"id": "serve", "label": "Let him go and give him your coat" if en else "让他去，把自己的旧衣给他", "result": "He leaves at dawn. You stand at the village gate until the road is empty." if en else "天没亮他就走了。你在里门口站到路上没人。"},
                    {"id": "substitute", "label": "Go in his place" if en else "替他去了", "result": "Your name is written on the roll. The road is as long as you feared." if en else "名字写上了役册。路和你怕的一样长。"},
                ],
            },
            {
                "id": "legacy",
                "age": "70",
                "scene": "Snow. You sit by the stove. A grandchild asks what you did when you were young. The local record is being copied again." if en else "雪。你坐在灶边。孙辈问你年轻时做过什么。里志正在被重新抄写。",
                "choices": [
                    {"id": "tell", "label": "Tell the child the whole story" if en else "把整件事讲给孩子听", "result": "The child remembers a version of it. Years later, that version is what survives." if en else "孩子记住了其中一个版本。很多年后，留下来的就是那个版本。"},
                    {"id": "silent", "label": "Say nothing" if en else "什么也不说", "result": "The room is quiet. Outside, someone is carving a name into stone." if en else "屋里很静。外面有人在石头上刻名字。"},
                    {"id": "record", "label": "Ask them to write it down" if en else "让他们写下来", "result": "A brush is found. The ink is thin. Only one line fits." if en else "找来了笔。墨很淡。只写得下一行。"},
                ],
            },
        ],
        "artifact": {
            "title": "里志残页" if not en else "A torn local record",
            "text": "…某年，里人共修渠，出粟者三户，姓名漫漶。…" if not en else "…in that year the hamlet repaired the dyke; three households gave grain. The names are blurred…",
        },
        "cta": "This is a demo. Nothing is saved. Descend to begin your own life." if en else "以上只是演示，不会保存。降生后，才是你自己的这一生。",
    }
    return {
        "count": len(stories),
        "stories": stories,
        "demo": demo,
        "stage": {"dynasty": stage.get("dynasty"), "stage": stage.get("stage")},
        "note": "Public history only; no private scenes, names or identities are exposed."
        if en
        else "只呈现公开历史切片，不暴露玩家私密场景、姓名或身份。",
    }
