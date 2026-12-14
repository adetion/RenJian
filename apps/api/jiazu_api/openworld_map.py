"""开放世界地图：按朝代模块提供真实历史都邑/重镇与道路。

原则：
- 朝代边界只引用 ``stages.MODULES``，不另造年表；
- 节点使用史书/考古可考的都邑、郡治、关津、港口常用名；
- x/y 只是 MUD 地图布局，不是地理坐标；邻接关系服务于行路，不声称精确里程；
- 任何新增地点必须写 source_note，不写真实墓葬、未公开文物或盗掘信息。
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from .stages import MODULES, module_for

Node = Dict[str, Any]


def _n(module: str, key: str, zh: str, en: str, kind: str, x: int, y: int, source: str, note_zh: str = "", note_en: str = "") -> Node:
    return {
        "regionId": key,
        "moduleId": module,
        "nameZh": zh,
        "nameEn": en,
        "kind": kind,
        "x": x,
        "y": y,
        "sourceNote": source,
        "noteZh": note_zh,
        "noteEn": note_en,
    }


# 每个朝代模块的真实历史节点。key 全局唯一；西周沿用旧 location_id 以兼容现有角色。
_RAW: List[Node] = [
    # 西周：宗周/成周与主要封国都邑（史记·周本纪、左传）
    _n("western_zhou", "li_feng", "宗周·丰邑·丰里", "Feng Hamlet, Zongzhou", "hamlet", 2, 5, "《史记·周本纪》丰镐", "丰、镐为西周都邑；丰里为丰邑之里。", "Feng and Hao were Western Zhou capitals."),
    _n("western_zhou", "hao_jing", "宗周·镐京", "Haojing, Zongzhou", "capital", 3, 4, "《诗经·文王有声》", "周武王所都镐京，与丰京隔沣水相望。", "Haojing, capital of King Wu, across the Feng river from Feng."),
    _n("western_zhou", "luo_yi", "成周·洛邑", "Luoyi, Chengzhou", "capital", 6, 5, "《尚书·洛诰》", "周公营洛邑，为成周都城。", "The Duke of Zhou founded Chengzhou at Luoyi."),
    _n("western_zhou", "qi_yingqiu", "齐·营丘", "Yingqiu of Qi", "capital", 9, 3, "《史记·齐太公世家》", "太公望封于齐，都营丘。", "Jiang Ziya was enfeoffed at Qi, capital Yingqiu."),
    _n("western_zhou", "lu_qufu", "鲁·曲阜", "Qufu of Lu", "capital", 8, 7, "《史记·鲁周公世家》", "周公封鲁，都曲阜。", "The Duke of Zhou's state of Lu, capital Qufu."),
    _n("western_zhou", "jin_tang", "晋·唐", "Tang of Jin", "capital", 5, 1, "《史记·晋世家》", "唐叔虞封于唐，后为晋国都邑。", "Tang Shuyu was enfeoffed at Tang, later Jin."),
    _n("western_zhou", "wei_chaoge", "卫·朝歌", "Chaoge of Wei", "capital", 7, 2, "《史记·卫康叔世家》", "康叔封卫，都朝歌。", "Kangshu was enfeoffed at Wei, capital Chaoge."),
    _n("western_zhou", "song_shangqiu", "宋·商丘", "Shangqiu of Song", "capital", 8, 9, "《史记·宋微子世家》", "微子启封宋，都商丘。", "Weizi Qi was enfeoffed at Song, capital Shangqiu."),

    # 春秋：周室衰微，五霸都邑
    _n("spring_autumn", "sa_luoyi", "周·洛邑", "Luoyi of Zhou", "capital", 4, 5, "《左传》", "春秋周王室仍都洛邑。", "The Zhou royal house still held Luoyi."),
    _n("spring_autumn", "sa_linzi", "齐·临淄", "Linzi of Qi", "capital", 9, 3, "《左传·僖公》", "齐桓公时齐都临淄。", "Qi under Duke Huan was centred on Linzi."),
    _n("spring_autumn", "sa_jiang", "晋·绛", "Jiang of Jin", "capital", 5, 1, "《左传·僖公》", "晋献公、晋文公时晋都绛。", "Jin's capital at Jiang in the eras of Xian and Wen."),
    _n("spring_autumn", "sa_ying", "楚·郢", "Ying of Chu", "capital", 4, 9, "《左传·文公》", "楚文王迁郢，楚庄王时仍都郢。", "Chu moved its capital to Ying; Duke Zhuang ruled from Ying."),
    _n("spring_autumn", "sa_yong", "秦·雍", "Yong of Qin", "capital", 1, 2, "《史记·秦本纪》", "秦德公居雍，春秋秦人旧都。", "Yong was the old Qin capital from Duke De."),
    _n("spring_autumn", "sa_shangqiu", "宋·商丘", "Shangqiu of Song", "capital", 8, 9, "《左传》", "宋国都商丘。", "Song's capital was Shangqiu."),
    _n("spring_autumn", "sa_xinzheng", "郑·新郑", "Xinzheng of Zheng", "capital", 6, 7, "《左传》", "郑庄公都新郑。", "Zheng under Duke Zhuang was centred on Xinzheng."),
    _n("spring_autumn", "sa_qufu", "鲁·曲阜", "Qufu of Lu", "capital", 8, 7, "《左传》", "鲁国都曲阜，孔子生于此地。", "Lu's capital Qufu, home region of Confucius."),

    # 战国：七雄都邑
    _n("warring_states", "ws_xianyang", "秦·咸阳", "Xianyang of Qin", "capital", 1, 2, "《史记·秦本纪》", "秦孝公迁咸阳，商鞅变法后为秦都。", "Qin moved its capital to Xianyang under Duke Xiao."),
    _n("warring_states", "ws_linzi", "齐·临淄", "Linzi of Qi", "capital", 9, 3, "《战国策·齐策》", "战国齐都临淄，稷下学宫所在。", "Linzi was Qi's capital and home of the Jixia academy."),
    _n("warring_states", "ws_ying", "楚·郢", "Ying of Chu", "capital", 4, 9, "《史记·楚世家》", "战国楚都郢。", "Ying remained Chu's capital in the Warring States."),
    _n("warring_states", "ws_handan", "赵·邯郸", "Handan of Zhao", "capital", 7, 1, "《史记·赵世家》", "赵敬侯迁邯郸，为赵国都城。", "Zhao moved its capital to Handan under Marquis Jing."),
    _n("warring_states", "ws_daliang", "魏·大梁", "Daliang of Wei", "capital", 6, 4, "《史记·魏世家》", "魏惠王迁都大梁。", "Wei moved its capital to Daliang under King Hui."),
    _n("warring_states", "ws_ji", "燕·蓟", "Ji of Yan", "capital", 9, 1, "《史记·燕召公世家》", "燕国都蓟。", "Ji was the capital of Yan."),
    _n("warring_states", "ws_luoyi", "周·洛邑", "Luoyi of Zhou", "capital", 4, 5, "《战国策》", "战国时周王室都洛邑。", "The Zhou royal house held Luoyi."),
    _n("warring_states", "ws_shouchun", "楚·寿春", "Shouchun of Chu", "capital", 7, 9, "《史记·楚世家》", "楚考烈王迁都寿春。", "Chu moved its capital to Shouchun under King Kaolie."),

    # 秦：郡县制下的关键郡治
    _n("qin", "qin_xianyang", "内史·咸阳", "Xianyang, Neishi", "capital", 3, 3, "《史记·秦始皇本纪》", "秦统一后都咸阳，内史领京畿。", "Qin's capital and the Neishi metropolitan commandery."),
    _n("qin", "qin_luoyang", "三川·洛阳", "Luoyang, Sanchuan", "commandery", 6, 4, "《史记·秦本纪》", "秦置三川郡，洛阳为其地重镇；郡治所在史料有异说，不写死。", "Qin's Sanchuan commandery included Luoyang; its seat is disputed in the sources."),
    _n("qin", "qin_handan", "邯郸·邯郸", "Handan, Handan Commandery", "commandery", 8, 1, "《史记·秦始皇本纪》", "秦灭赵，置邯郸郡。", "After conquering Zhao, Qin established Handan commandery."),
    _n("qin", "qin_ji", "燕·蓟", "Ji of Yan", "city", 10, 1, "《史记·秦始皇本纪》", "蓟为燕国旧都，秦灭燕后入秦；不把汉广阳国当作秦郡。", "Ji was the old Yan capital and came under Qin after the conquest; Han Guangyang is not equated with a Qin commandery."),
    _n("qin", "qin_kuaiji", "会稽·吴", "Wu, Kuaiji", "commandery", 9, 8, "《史记·秦始皇本纪》", "秦置会稽郡，治吴县。", "Qin's Kuaiji commandery was seated at Wu."),
    _n("qin", "qin_linzi", "齐郡·临淄", "Linzi, Qi Commandery", "commandery", 9, 4, "《史记·秦始皇本纪》", "秦灭齐，置齐郡，临淄为齐地都会。", "After conquering Qi, Qin established Qi commandery; Linzi was its chief city."),

    # 西汉：长安与郡国
    _n("western_han", "wh_changan", "京兆·长安", "Chang'an, Jingzhao", "capital", 2, 4, "《汉书·地理志》", "汉高祖都长安，京兆尹治长安。", "Han Gaozu made Chang'an the capital; Jingzhao was seated there."),
    _n("western_han", "wh_luoyang", "河南·洛阳", "Luoyang, Henan", "commandery", 6, 4, "《汉书·地理志》", "河南郡治洛阳，为东都。", "Luoyang was the seat of Henan commandery and the eastern capital."),
    _n("western_han", "wh_linzi", "齐郡·临淄", "Linzi, Qi", "commandery", 9, 4, "《汉书·地理志》", "齐郡治临淄，齐鲁富庶之地。", "Linzi was the seat of Qi commandery."),
    _n("western_han", "wh_handan", "赵国·邯郸", "Handan, Zhao", "kingdom", 8, 1, "《汉书·地理志》", "邯郸为赵国都。", "Handan was the capital of the kingdom of Zhao."),
    _n("western_han", "wh_chengdu", "蜀郡·成都", "Chengdu, Shu", "commandery", 1, 9, "《汉书·地理志》", "蜀郡治成都，西南都会。", "Chengdu was the seat of Shu commandery."),
    _n("western_han", "wh_wan", "南阳·宛", "Wan, Nanyang", "commandery", 5, 7, "《汉书·地理志》", "南阳郡治宛，汉末为南北要冲。", "Wan was the seat of Nanyang commandery."),
    _n("western_han", "wh_pengcheng", "楚国·彭城", "Pengcheng, Chu", "kingdom", 8, 6, "《汉书·地理志》", "彭城为楚国都，交通四达。", "Pengcheng was the capital of the kingdom of Chu."),

    # 东汉：洛阳为中心
    _n("eastern_han", "eh_luoyang", "河南·洛阳", "Luoyang, Henan", "capital", 6, 4, "《后汉书·郡国志》", "光武帝定都洛阳，东汉政治中心。", "Emperor Guangwu made Luoyang the Eastern Han capital."),
    _n("eastern_han", "eh_changan", "京兆·长安", "Chang'an, Jingzhao", "commandery", 2, 4, "《后汉书·郡国志》", "长安为西京旧都，董卓迁都于此。", "Chang'an was the old western capital; Dong Zhuo moved the court there."),
    _n("eastern_han", "eh_xuchang", "颍川·许", "Xu, Yingchuan", "county", 7, 5, "《后汉书·郡国志》", "许县属颍川郡，汉末为许都。", "Xu county became the Han capital under Cao Cao."),
    _n("eastern_han", "eh_ye", "魏郡·邺", "Ye, Wei Commandery", "commandery", 7, 1, "《后汉书·郡国志》", "邺为魏郡治，冀州重镇。", "Ye was the seat of Wei commandery and a major Hebei centre."),
    _n("eastern_han", "eh_chengdu", "蜀郡·成都", "Chengdu, Shu", "commandery", 1, 9, "《后汉书·郡国志》", "益州蜀郡治成都。", "Chengdu was the seat of Shu commandery in Yi province."),
    _n("eastern_han", "eh_xiangyang", "南郡·襄阳", "Xiangyang, Nan", "county", 5, 8, "《后汉书·郡国志》", "襄阳为南郡重镇，荆州北门。", "Xiangyang guarded the northern approach to Jing province."),
    _n("eastern_han", "eh_wu", "吴郡·吴", "Wu, Kuaiji", "commandery", 9, 8, "《后汉书·郡国志》", "吴县属吴郡，江东都会。", "Wu county was the seat of Wu commandery in the lower Yangtze."),

    # 三国：魏蜀吴
    _n("three_kingdoms", "tk_luoyang", "魏·洛阳", "Luoyang of Wei", "capital", 4, 4, "《三国志·魏书》", "曹魏都洛阳。", "Cao Wei's capital was Luoyang."),
    _n("three_kingdoms", "tk_xuchang", "魏·许昌", "Xuchang of Wei", "city", 6, 5, "《三国志·魏书》", "许昌为汉魏旧都、曹魏五都之一，非曹魏正式国都。", "Xuchang was an old Han-Wei capital and one of Cao Wei's five capitals, not its formal capital."),
    _n("three_kingdoms", "tk_chengdu", "蜀·成都", "Chengdu of Shu Han", "capital", 1, 9, "《三国志·蜀书》", "蜀汉都成都。", "Shu Han's capital was Chengdu."),
    _n("three_kingdoms", "tk_jianye", "吴·建业", "Jianye of Wu", "capital", 8, 8, "《三国志·吴书》", "孙权都建业。", "Sun Quan's capital was Jianye."),
    _n("three_kingdoms", "tk_xiangyang", "荆·襄阳", "Xiangyang", "commandery", 5, 8, "《三国志》", "襄阳为荆襄争夺要地。", "Xiangyang was contested across Jing and Xiang."),
    _n("three_kingdoms", "tk_hefei", "魏·合肥", "Hefei of Wei", "county", 8, 6, "《三国志·魏书》", "合肥为魏吴对峙重镇。", "Hefei was a Wei-Wu frontier stronghold."),

    # 西晋
    _n("western_jin", "wj_luoyang", "晋·洛阳", "Luoyang of Jin", "capital", 5, 4, "《晋书·地理志》", "西晋都洛阳。", "Western Jin's capital was Luoyang."),
    _n("western_jin", "wj_changan", "晋·长安", "Chang'an of Jin", "commandery", 2, 4, "《晋书·地理志》", "长安为西晋西都重镇。", "Chang'an was the western centre of Western Jin."),
    _n("western_jin", "wj_jianye", "晋·建业", "Jianye of Jin", "commandery", 8, 8, "《晋书·地理志》", "灭吴后建业入晋。", "Jianye came under Jin after the conquest of Wu."),
    _n("western_jin", "wj_chengdu", "晋·成都", "Chengdu of Jin", "commandery", 1, 9, "《晋书·地理志》", "成都为益州治所。", "Chengdu was the seat of Yi province."),
    _n("western_jin", "wj_xiangyang", "晋·襄阳", "Xiangyang of Jin", "commandery", 5, 8, "《晋书·地理志》", "襄阳为荆州军事重镇。", "Xiangyang was a key Jing province garrison."),

    # 东晋十六国
    _n("eastern_jin", "ej_jiankang", "东晋·建康", "Jiankang of Eastern Jin", "capital", 8, 8, "《晋书·地理志》", "东晋都建康。", "Eastern Jin's capital was Jiankang."),
    _n("eastern_jin", "ej_luoyang", "后赵·洛阳", "Luoyang under Later Zhao", "city", 5, 4, "《晋书·载记》", "永嘉后洛阳屡经战乱，后赵据之。", "Luoyang changed hands repeatedly after the Yongjia turmoil."),
    _n("eastern_jin", "ej_xiangyang", "东晋·襄阳", "Xiangyang", "commandery", 5, 8, "《晋书》", "襄阳为东晋荆襄防线核心。", "Xiangyang anchored the Eastern Jin Jing-Xiang defence."),
    _n("eastern_jin", "ej_chengdu", "成汉·成都", "Chengdu under Cheng-Han", "city", 1, 9, "《晋书·载记》", "成汉都成都。", "Cheng-Han was seated at Chengdu."),
    _n("eastern_jin", "ej_guangzhou", "东晋·广州", "Guangzhou of Eastern Jin", "port", 8, 11, "《晋书·地理志》", "广州为南海郡治，海上贸易重镇。", "Guangzhou was the Nanhai commandery seat and a maritime trade port."),
    _n("eastern_jin", "ej_kuaiji", "东晋·会稽", "Kuaiji of Eastern Jin", "commandery", 9, 9, "《晋书·地理志》", "会稽为江南士族聚居地。", "Kuaiji was a major Jiangnan gentry centre."),

    # 南北朝
    _n("northern_southern", "ns_jiankang", "南朝·建康", "Jiankang of the Southern Dynasties", "capital", 8, 8, "《宋书》《南齐书》", "宋齐梁陈皆都建康。", "The Southern Dynasties all ruled from Jiankang."),
    _n("northern_southern", "ns_pingcheng", "北魏·平城", "Pingcheng of Northern Wei", "capital", 5, 1, "《魏书·太祖纪》", "北魏道武帝都平城，孝文帝迁洛前旧都。", "Pingcheng was the Northern Wei capital before the move to Luoyang."),
    _n("northern_southern", "ns_luoyang", "北魏·洛阳", "Luoyang of Northern Wei", "capital", 5, 4, "《魏书·高祖纪》", "孝文帝迁都洛阳。", "Emperor Xiaowen moved the Northern Wei capital to Luoyang."),
    _n("northern_southern", "ns_ye", "东魏北齐·邺", "Ye of Eastern Wei and Northern Qi", "capital", 7, 1, "《北齐书》", "东魏、北齐皆都邺。", "Eastern Wei and Northern Qi ruled from Ye."),
    _n("northern_southern", "ns_xiangyang", "南北朝·襄阳", "Xiangyang", "commandery", 5, 8, "《梁书》", "襄阳为南北争夺重镇。", "Xiangyang was a major north-south contested stronghold."),
    _n("northern_southern", "ns_chengdu", "南朝·成都", "Chengdu of the Southern Dynasties", "commandery", 1, 9, "《梁书》", "成都为益州治所。", "Chengdu was the seat of Yi province."),
    _n("northern_southern", "ns_guangzhou", "南朝·广州", "Guangzhou", "port", 8, 11, "《梁书》", "广州为南海贸易港。", "Guangzhou was a maritime trade port."),

    # 隋
    _n("sui", "sui_daxing", "隋·大兴", "Daxing, Sui capital", "capital", 2, 4, "《隋书·地理志》", "隋文帝营大兴城，为隋都，即唐长安前身。", "Daxing was the Sui capital, predecessor of Tang Chang'an."),
    _n("sui", "sui_luoyang", "隋·洛阳", "Luoyang of Sui", "capital", 6, 4, "《隋书·炀帝纪》", "隋炀帝营东都洛阳。", "Emperor Yang of Sui built the eastern capital at Luoyang."),
    _n("sui", "sui_jiangdu", "隋·江都", "Jiangdu of Sui", "city", 8, 7, "《隋书·炀帝纪》", "江都为大运河枢纽，炀帝南巡所至。", "Jiangdu was a Grand Canal hub and Emperor Yang's southern residence."),
    _n("sui", "sui_zhuojun", "隋·涿郡", "Zhuojun", "commandery", 9, 1, "《隋书·地理志》", "涿郡为隋征高句丽的后方重镇。", "Zhuojun was a rear base for Sui campaigns in the northeast."),
    _n("sui", "sui_taiyuan", "隋·太原", "Taiyuan of Sui", "commandery", 6, 1, "《隋书·地理志》", "太原为并州治所，李渊起兵之地。", "Taiyuan was the seat of Bing province and Li Yuan's base."),
    _n("sui", "sui_chengdu", "隋·成都", "Chengdu of Sui", "commandery", 1, 9, "《隋书·地理志》", "成都为蜀郡治所。", "Chengdu was the seat of Shu commandery."),

    # 唐
    _n("tang", "tang_changan", "唐·长安", "Chang'an of Tang", "capital", 2, 4, "《旧唐书·地理志》", "唐都长安，西市为国际贸易市场。", "Tang's capital Chang'an, with the West Market for foreign trade."),
    _n("tang", "tang_luoyang", "唐·洛阳", "Luoyang of Tang", "capital", 6, 4, "《旧唐书·地理志》", "洛阳为东都，武周神都。", "Luoyang was the eastern capital and Wu Zhou's Shen du."),
    _n("tang", "tang_yangzhou", "唐·扬州", "Yangzhou of Tang", "city", 8, 7, "《旧唐书·地理志》", "扬州为运河与海贸枢纽。", "Yangzhou was a Grand Canal and maritime trade hub."),
    _n("tang", "tang_chengdu", "唐·成都", "Chengdu of Tang", "city", 1, 9, "《旧唐书·地理志》", "成都号益州，西南都会。", "Chengdu, seat of Yi province, was the southwest metropolis."),
    _n("tang", "tang_guangzhou", "唐·广州", "Guangzhou of Tang", "port", 8, 11, "《旧唐书·地理志》", "广州置市舶使，海上丝路起点之一。", "Guangzhou hosted the maritime trade commissioner and the sea route."),
    _n("tang", "tang_youzhou", "唐·幽州", "Youzhou of Tang", "commandery", 9, 1, "《旧唐书·地理志》", "幽州为范阳节度使治所，安史之乱起兵地。", "Youzhou was the seat of Fanyang and the starting point of the An Lushan rebellion."),
    _n("tang", "tang_taiyuan", "唐·太原", "Taiyuan of Tang", "city", 6, 1, "《旧唐书·地理志》", "太原为北都，河东重镇。", "Taiyuan was the northern capital and Hedong stronghold."),

    # 五代十国
    _n("five_dynasties", "fd_kaifeng", "后梁—后周·开封", "Kaifeng", "capital", 6, 4, "《旧五代史·地理志》", "后梁、后晋、后汉、后周皆都开封。", "Kaifeng was the capital of Later Liang, Jin, Han and Zhou."),
    _n("five_dynasties", "fd_luoyang", "后唐·洛阳", "Luoyang", "capital", 5, 4, "《旧五代史·地理志》", "后唐都洛阳。", "Later Tang ruled from Luoyang."),
    _n("five_dynasties", "fd_jinling", "十国·金陵", "Jinling of the Ten Kingdoms", "city", 8, 7, "《新五代史》", "南唐都金陵。", "Southern Tang was seated at Jinling."),
    _n("five_dynasties", "fd_taiyuan", "北汉·太原", "Taiyuan of Northern Han", "city", 6, 1, "《新五代史》", "北汉据太原一隅。", "Northern Han held Taiyuan."),
    _n("five_dynasties", "fd_chengdu", "前蜀后蜀·成都", "Chengdu", "city", 1, 9, "《新五代史》", "前蜀、后蜀皆都成都。", "Former and Later Shu ruled from Chengdu."),
    _n("five_dynasties", "fd_hangzhou", "吴越·杭州", "Hangzhou of Wuyue", "city", 9, 8, "《新五代史》", "吴越国都杭州。", "Wuyue was seated at Hangzhou."),

    # 北宋
    _n("northern_song", "nsong_kaifeng", "北宋·东京开封", "Kaifeng, Eastern Capital", "capital", 6, 4, "《宋史·地理志》", "北宋都东京开封府。", "The Northern Song capital was Kaifeng."),
    _n("northern_song", "nsong_luoyang", "北宋·西京洛阳", "Luoyang, Western Capital", "capital", 5, 4, "《宋史·地理志》", "洛阳为北宋西京。", "Luoyang was the western capital of Northern Song."),
    _n("northern_song", "nsong_yingtian", "北宋·南京应天", "Yingtian, Southern Capital", "capital", 7, 6, "《宋史·地理志》", "应天府为北宋南京。", "Yingtian was the southern capital of Northern Song."),
    _n("northern_song", "nsong_daming", "北宋·北京大名", "Daming, Northern Capital", "capital", 7, 1, "《宋史·地理志》", "大名府为北宋北京。", "Daming was the northern capital of Northern Song."),
    _n("northern_song", "nsong_chengdu", "北宋·成都", "Chengdu", "city", 1, 9, "《宋史·地理志》", "成都府为西南都会，交子发源地。", "Chengdu was the southwest metropolis and birthplace of paper money."),
    _n("northern_song", "nsong_hangzhou", "北宋·杭州", "Hangzhou", "city", 9, 8, "《宋史·地理志》", "杭州为两浙路都会。", "Hangzhou was the Liangzhe circuit metropolis."),
    _n("northern_song", "nsong_taiyuan", "北宋·太原", "Taiyuan", "city", 6, 1, "《宋史·地理志》", "太原为河东路治所。", "Taiyuan was the seat of Hedong circuit."),

    # 南宋
    _n("southern_song", "ssong_linan", "南宋·临安", "Lin'an, Southern Song capital", "capital", 9, 8, "《宋史·地理志》", "南宋行在临安府，实为都城。", "Lin'an was the Southern Song imperial residence."),
    _n("southern_song", "ssong_jiankang", "南宋·建康", "Jiankang", "city", 8, 7, "《宋史·地理志》", "建康为江南东路治所，军事重镇。", "Jiankang was the seat of Jiangnan East circuit."),
    _n("southern_song", "ssong_quanzhou", "南宋·泉州", "Quanzhou", "port", 9, 10, "《宋史·食货志》", "泉州为市舶司所在，海上贸易大港。", "Quanzhou hosted a maritime trade office and major port."),
    _n("southern_song", "ssong_xiangyang", "南宋·襄阳", "Xiangyang", "city", 5, 8, "《宋史·地理志》", "襄阳为京湖防线核心。", "Xiangyang anchored the Jinghu defence line."),
    _n("southern_song", "ssong_chengdu", "南宋·成都", "Chengdu", "city", 1, 9, "《宋史·地理志》", "成都为四川制置司驻地。", "Chengdu hosted the Sichuan military commission."),
    _n("southern_song", "ssong_guangzhou", "南宋·广州", "Guangzhou", "port", 8, 11, "《宋史·食货志》", "广州为市舶贸易港口。", "Guangzhou was a maritime trade port."),

    # 辽金西夏（与宋并立，按模块年代取节点）
    _n("liao_jin_xia", "ljx_shangjing", "辽·上京临潢", "Shangjing, Liao", "capital", 8, 0, "《辽史·地理志》", "辽上京临潢府。", "The Liao supreme capital was Shangjing in Linhuang."),
    _n("liao_jin_xia", "ljx_yanjing", "辽金·燕京", "Yanjing", "capital", 7, 2, "《辽史·地理志》《金史·地理志》", "辽南京、金中都皆在燕京。", "Yanjing served as Liao's southern capital and Jin's central capital."),
    _n("liao_jin_xia", "ljx_xingqing", "西夏·兴庆", "Xingqing, Western Xia", "capital", 2, 3, "《宋史·夏国传》", "西夏都兴庆府。", "Western Xia's capital was Xingqing."),
    _n("liao_jin_xia", "ljx_huining", "金·会宁", "Huining, Jin", "capital", 10, 1, "《金史·地理志》", "金上京会宁府，海陵王迁燕前旧都。", "Huining was the Jin supreme capital before the move to Yanjing."),
    _n("liao_jin_xia", "ljx_datong", "辽金·大同", "Datong", "city", 5, 2, "《辽史》《金史》", "大同为辽金西京。", "Datong was the western capital of Liao and Jin."),
    _n("liao_jin_xia", "ljx_kaifeng", "金·开封", "Kaifeng under Jin", "city", 7, 5, "《金史·地理志》", "金灭北宋后据开封。", "Jin held Kaifeng after the fall of Northern Song."),

    # 元
    _n("yuan", "yuan_dadu", "元·大都", "Dadu of Yuan", "capital", 7, 1, "《元史·地理志》", "元世祖定都大都。", "Kublai Khan made Dadu the Yuan capital."),
    _n("yuan", "yuan_shangdu", "元·上都", "Shangdu of Yuan", "capital", 8, 0, "《元史·地理志》", "上都为元夏都。", "Shangdu was the Yuan summer capital."),
    _n("yuan", "yuan_hangzhou", "元·杭州", "Hangzhou", "city", 9, 8, "《元史·地理志》", "杭州为江浙行省治所。", "Hangzhou was the seat of Jiangzhe province."),
    _n("yuan", "yuan_quanzhou", "元·泉州", "Quanzhou", "port", 9, 10, "《元史·食货志》", "泉州为元代海上贸易大港。", "Quanzhou was a major Yuan maritime port."),
    _n("yuan", "yuan_jinan", "元·济南", "Jinan", "city", 9, 4, "《元史·地理志》", "济南为山东东西道重镇。", "Jinan was a key Shandong centre."),
    _n("yuan", "yuan_taiyuan", "元·太原", "Taiyuan", "city", 6, 1, "《元史·地理志》", "太原为冀宁路治所。", "Taiyuan was the seat of Jining circuit."),

    # 明
    _n("ming", "ming_yingtian", "明·应天南京", "Yingtian, Nanjing", "capital", 8, 7, "《明史·地理志》", "明初都应天府，永乐后为留都。", "Yingtian was the early Ming capital and later the southern capital."),
    _n("ming", "ming_shuntian", "明·顺天北京", "Shuntian, Beijing", "capital", 7, 1, "《明史·地理志》", "永乐迁都北京顺天府。", "Yongle moved the capital to Shuntian, Beijing."),
    _n("ming", "ming_jinan", "明·济南", "Jinan", "city", 9, 4, "《明史·地理志》", "济南为山东布政使司治所。", "Jinan was the seat of Shandong provincial administration."),
    _n("ming", "ming_hangzhou", "明·杭州", "Hangzhou", "city", 9, 8, "《明史·地理志》", "杭州为浙江布政使司治所。", "Hangzhou was the seat of Zhejiang provincial administration."),
    _n("ming", "ming_chengdu", "明·成都", "Chengdu", "city", 1, 9, "《明史·地理志》", "成都为四川布政使司治所。", "Chengdu was the seat of Sichuan provincial administration."),
    _n("ming", "ming_xian", "明·西安", "Xi'an", "city", 3, 3, "《明史·地理志》", "西安为陕西布政使司治所。", "Xi'an was the seat of Shaanxi provincial administration."),
    _n("ming", "ming_guangzhou", "明·广州", "Guangzhou", "port", 8, 11, "《明史·地理志》", "广州为广东布政使司治所，市舶要地。", "Guangzhou was the Guangdong provincial seat and maritime trade centre."),

    # 清
    _n("qing", "qing_beijing", "清·京师", "Beijing, Qing capital", "capital", 7, 1, "《清史稿·地理志》", "清入关后定都京师。", "The Qing court was seated in Beijing after 1644."),
    _n("qing", "qing_shengjing", "清·盛京", "Shengjing", "capital", 10, 0, "《清史稿·地理志》", "盛京为清朝旧都。", "Shengjing was the Qing old capital."),
    _n("qing", "qing_jiangning", "清·江宁", "Jiangning", "city", 8, 7, "《清史稿·地理志》", "江宁为两江总督驻地。", "Jiangning hosted the Viceroy of Liangjiang."),
    _n("qing", "qing_hangzhou", "清·杭州", "Hangzhou", "city", 9, 8, "《清史稿·地理志》", "杭州为浙江首府。", "Hangzhou was the Zhejiang provincial capital."),
    _n("qing", "qing_chengdu", "清·成都", "Chengdu", "city", 1, 9, "《清史稿·地理志》", "成都为四川总督驻地。", "Chengdu hosted the Viceroy of Sichuan."),
    _n("qing", "qing_guangzhou", "清·广州", "Guangzhou", "port", 8, 11, "《清史稿·地理志》", "广州为粤海关与十三行所在。", "Guangzhou hosted the Canton customs and the Thirteen Factories."),

    # 民国
    _n("republic", "roc_beijing", "民国·北京", "Beijing of the Republic", "capital", 7, 1, "《中华民国史》", "北洋政府时期北京为首都。", "Beijing was the capital during the Beiyang government."),
    _n("republic", "roc_nanjing", "民国·南京", "Nanjing of the Republic", "capital", 8, 7, "《中华民国史》", "国民政府定都南京。", "The Nationalist government made Nanjing its capital."),
    _n("republic", "roc_shanghai", "民国·上海", "Shanghai", "port", 9, 8, "《上海通史》", "上海为通商口岸与远东金融中心。", "Shanghai was a treaty port and financial centre."),
    _n("republic", "roc_wuhan", "民国·武汉", "Wuhan", "city", 6, 7, "《中华民国史》", "武汉为辛亥首义之地与长江中游枢纽。", "Wuhan was the site of the 1911 uprising and a Yangtze hub."),
    _n("republic", "roc_guangzhou", "民国·广州", "Guangzhou", "city", 8, 11, "《中华民国史》", "广州为南方革命与通商中心。", "Guangzhou was a southern revolutionary and trade centre."),
    _n("republic", "roc_chongqing", "民国·重庆", "Chongqing", "city", 2, 9, "《中华民国史》", "抗战时期重庆为陪都。", "Chongqing served as the wartime provisional capital."),
]

# 每个模块再补一处可考都邑/关津，扩大可走范围；仍只写史书可考的建置，不编具体事件。
_RAW.extend([
    _n("western_zhou", "wz_ji", "燕·蓟", "Ji of Yan", "capital", 10, 1, "《史记·燕召公世家》", "召公封燕，蓟为燕国北土都邑；早期燕都具体所在仍有考古讨论。", "The Duke of Shao was enfeoffed at Yan; Ji was its northern capital, though the earliest Yan seat is still debated archaeologically."),
    _n("spring_autumn", "sa_gusu", "吴·姑苏", "Gusu of Wu", "capital", 10, 9, "《史记·吴太伯世家》", "吴王阖闾筑姑苏，都于此。", "King Helü of Wu made Gusu his capital."),
    _n("warring_states", "ws_xinzheng", "韩·新郑", "Xinzheng of Han", "capital", 6, 6, "《史记·韩世家》", "韩哀侯灭郑，迁都新郑。", "Marquis Ai of Han took Zheng and moved the capital to Xinzheng."),
    _n("qin", "qin_chengdu", "蜀郡·成都", "Chengdu, Shu Commandery", "commandery", 1, 9, "《史记·秦始皇本纪》", "秦灭蜀，置蜀郡，成都是蜀地都会。", "After conquering Shu, Qin established Shu commandery; Chengdu was its chief city."),
    _n("western_han", "wh_dunhuang", "敦煌郡·敦煌", "Dunhuang", "commandery", 0, 5, "《汉书·地理志》", "汉武帝置敦煌郡，为河西四郡之一。", "Emperor Wu of Han established Dunhuang, one of the four Hexi commanderies."),
    _n("eastern_han", "eh_dunhuang", "敦煌郡·敦煌", "Dunhuang", "commandery", 0, 5, "《后汉书·郡国志》", "敦煌为河西四郡之一，西域通道。", "Dunhuang was one of the Hexi commanderies and the road to the Western Regions."),
    _n("three_kingdoms", "tk_ye", "魏·邺", "Ye of Wei", "city", 7, 1, "《三国志·魏书》", "曹操封魏公，都邺；曹魏五都之一。", "Cao Cao was enfeoffed as Duke of Wei at Ye, one of Cao Wei's five capitals."),
    _n("western_jin", "wj_guzang", "凉州·姑臧", "Guzang, Liangzhou", "commandery", 1, 2, "《晋书·地理志》", "凉州刺史治姑臧，河西重镇。", "Guzang was the seat of the Liangzhou governor and a Hexi stronghold."),
    _n("eastern_jin", "ej_wu", "吴郡·吴", "Wu, Wu Commandery", "commandery", 9, 8, "《晋书·地理志》", "吴郡治吴县，江东都会。", "Wu county was the seat of Wu commandery in the lower Yangtze."),
    _n("northern_southern", "ns_changan", "西魏北周·长安", "Chang'an of Western Wei and Northern Zhou", "capital", 2, 4, "《周书·文帝纪》", "西魏、北周都长安。", "Western Wei and Northern Zhou ruled from Chang'an."),
    _n("sui", "sui_hangzhou", "隋·杭州", "Hangzhou of Sui", "city", 9, 8, "《隋书·地理志》", "隋置杭州，治钱唐，运河与海贸相接。", "Sui established Hangzhou at Qiantang, linking canal and maritime trade."),
    _n("tang", "tang_mingzhou", "唐·明州", "Mingzhou of Tang", "port", 9, 9, "《旧唐书·地理志》", "明州治鄮县，为东海贸易港。", "Mingzhou, seated at Mao county, was an East China Sea trade port."),
    _n("five_dynasties", "fd_changsha", "楚·长沙", "Changsha of Chu", "city", 5, 9, "《新五代史·楚世家》", "马楚都长沙，据湖南。", "Ma Chu ruled Hunan from Changsha."),
    _n("northern_song", "nsong_quanzhou", "北宋·泉州", "Quanzhou", "port", 9, 10, "《宋史·食货志》", "泉州置市舶司，为北宋海贸大港。", "Quanzhou hosted a maritime trade office in the Northern Song."),
    _n("southern_song", "ssong_ezhou", "南宋·鄂州", "Ezhou", "city", 6, 6, "《宋史·地理志》", "鄂州为长江中游重镇，荆湖北路要地；路治所在不写死。", "Ezhou was a major middle-Yangtze stronghold in Jinghu North circuit; its circuit seat is left open."),
    _n("liao_jin_xia", "ljx_zhongjing", "辽·中京大定府", "Zhongjing, Liao", "capital", 7, 1, "《辽史·地理志》", "辽中京大定府，为辽五京之一。", "Zhongjing was one of the Liao five capitals."),
    _n("yuan", "yuan_guangzhou", "元·广州", "Guangzhou of Yuan", "port", 8, 11, "《元史·地理志》", "广州为南海贸易港，元时仍通海舶。", "Guangzhou remained a South China Sea trade port under the Yuan."),
    _n("ming", "ming_ningbo", "明·宁波", "Ningbo", "port", 9, 9, "《明史·地理志》", "宁波为市舶司所在，东海口岸。", "Ningbo hosted a maritime trade office on the East China Sea."),
    _n("qing", "qing_shanghai", "清·上海", "Shanghai", "port", 9, 8, "《清史稿·地理志》", "上海为江海关与近代通商口岸之一。", "Shanghai hosted the Jianghai customs and became a treaty port."),
    _n("republic", "roc_shenyang", "民国·沈阳", "Shenyang", "city", 10, 0, "《中华民国史》", "沈阳为奉系经营中心，东北重镇。", "Shenyang was the Fengtian clique's base and the northeast stronghold."),
])

_EXTRA_LINKS: Dict[str, List[tuple]] = {
    "western_zhou": [("luo_yi", "wz_ji")],
    "spring_autumn": [("sa_ying", "sa_gusu"), ("sa_qufu", "sa_gusu")],
    "warring_states": [("ws_luoyi", "ws_xinzheng"), ("ws_xinzheng", "ws_daliang")],
    "qin": [("qin_xianyang", "qin_chengdu")],
    "western_han": [("wh_changan", "wh_dunhuang")],
    "eastern_han": [("eh_changan", "eh_dunhuang")],
    "three_kingdoms": [("tk_luoyang", "tk_ye"), ("tk_xuchang", "tk_ye")],
    "western_jin": [("wj_luoyang", "wj_guzang")],
    "eastern_jin": [("ej_jiankang", "ej_wu")],
    "northern_southern": [("ns_luoyang", "ns_changan")],
    "sui": [("sui_jiangdu", "sui_hangzhou")],
    "tang": [("tang_yangzhou", "tang_mingzhou")],
    "five_dynasties": [("fd_jinling", "fd_changsha")],
    "northern_song": [("nsong_hangzhou", "nsong_quanzhou")],
    "southern_song": [("ssong_xiangyang", "ssong_ezhou"), ("ssong_ezhou", "ssong_jiankang")],
    "liao_jin_xia": [("ljx_shangjing", "ljx_zhongjing"), ("ljx_zhongjing", "ljx_yanjing")],
    "yuan": [("yuan_hangzhou", "yuan_guangzhou")],
    "ming": [("ming_hangzhou", "ming_ningbo")],
    "qing": [("qing_jiangning", "qing_shanghai")],
    "republic": [("roc_beijing", "roc_shenyang")],
}


# 邻接：朝代内部按道路/水路连通；每模块为一条干线 + 支线，足够 MUD 行路，不冒充精确驿程。
_LINKS: Dict[str, List[str]] = {
    "western_zhou": [("li_feng","hao_jing"),("hao_jing","luo_yi"),("luo_yi","qi_yingqiu"),("luo_yi","lu_qufu"),("luo_yi","jin_tang"),("luo_yi","wei_chaoge"),("luo_yi","song_shangqiu")],
    "spring_autumn": [("sa_luoyi","sa_linzi"),("sa_luoyi","sa_jiang"),("sa_luoyi","sa_yong"),("sa_luoyi","sa_qufu"),("sa_luoyi","sa_shangqiu"),("sa_luoyi","sa_xinzheng"),("sa_xinzheng","sa_ying"),("sa_ying","sa_shangqiu")],
    "warring_states": [("ws_xianyang","ws_luoyi"),("ws_luoyi","ws_linzi"),("ws_luoyi","ws_daliang"),("ws_luoyi","ws_handan"),("ws_handan","ws_ji"),("ws_ying","ws_shouchun"),("ws_ying","ws_luoyi")],
    "qin": [("qin_xianyang","qin_luoyang"),("qin_luoyang","qin_handan"),("qin_luoyang","qin_linzi"),("qin_handan","qin_ji"),("qin_luoyang","qin_kuaiji")],
    "western_han": [("wh_changan","wh_luoyang"),("wh_luoyang","wh_linzi"),("wh_luoyang","wh_wan"),("wh_wan","wh_pengcheng"),("wh_luoyang","wh_handan"),("wh_changan","wh_chengdu")],
    "eastern_han": [("eh_luoyang","eh_changan"),("eh_luoyang","eh_ye"),("eh_luoyang","eh_xuchang"),("eh_xuchang","eh_xiangyang"),("eh_luoyang","eh_wu"),("eh_changan","eh_chengdu")],
    "three_kingdoms": [("tk_luoyang","tk_xuchang"),("tk_xuchang","tk_hefei"),("tk_hefei","tk_jianye"),("tk_hefei","tk_xiangyang"),("tk_xiangyang","tk_chengdu"),("tk_xuchang","tk_xiangyang")],
    "western_jin": [("wj_luoyang","wj_changan"),("wj_luoyang","wj_jianye"),("wj_luoyang","wj_xiangyang"),("wj_changan","wj_chengdu"),("wj_xiangyang","wj_chengdu")],
    "eastern_jin": [("ej_jiankang","ej_kuaiji"),("ej_jiankang","ej_xiangyang"),("ej_xiangyang","ej_luoyang"),("ej_xiangyang","ej_chengdu"),("ej_kuaiji","ej_guangzhou")],
    "northern_southern": [("ns_jiankang","ns_guangzhou"),("ns_jiankang","ns_xiangyang"),("ns_xiangyang","ns_luoyang"),("ns_luoyang","ns_pingcheng"),("ns_luoyang","ns_ye"),("ns_xiangyang","ns_chengdu")],
    "sui": [("sui_daxing","sui_luoyang"),("sui_luoyang","sui_jiangdu"),("sui_luoyang","sui_taiyuan"),("sui_taiyuan","sui_zhuojun"),("sui_daxing","sui_chengdu")],
    "tang": [("tang_changan","tang_luoyang"),("tang_luoyang","tang_yangzhou"),("tang_yangzhou","tang_guangzhou"),("tang_luoyang","tang_youzhou"),("tang_luoyang","tang_taiyuan"),("tang_changan","tang_chengdu")],
    "five_dynasties": [("fd_kaifeng","fd_luoyang"),("fd_kaifeng","fd_jinling"),("fd_kaifeng","fd_taiyuan"),("fd_luoyang","fd_chengdu"),("fd_jinling","fd_hangzhou")],
    "northern_song": [("nsong_kaifeng","nsong_luoyang"),("nsong_kaifeng","nsong_yingtian"),("nsong_kaifeng","nsong_daming"),("nsong_kaifeng","nsong_hangzhou"),("nsong_luoyang","nsong_taiyuan"),("nsong_luoyang","nsong_chengdu")],
    "southern_song": [("ssong_linan","ssong_jiankang"),("ssong_jiankang","ssong_xiangyang"),("ssong_linan","ssong_quanzhou"),("ssong_quanzhou","ssong_guangzhou"),("ssong_xiangyang","ssong_chengdu")],
    "liao_jin_xia": [("ljx_shangjing","ljx_yanjing"),("ljx_yanjing","ljx_datong"),("ljx_yanjing","ljx_kaifeng"),("ljx_datong","ljx_xingqing"),("ljx_yanjing","ljx_huining")],
    "yuan": [("yuan_dadu","yuan_shangdu"),("yuan_dadu","yuan_jinan"),("yuan_jinan","yuan_taiyuan"),("yuan_dadu","yuan_hangzhou"),("yuan_hangzhou","yuan_quanzhou")],
    "ming": [("ming_yingtian","ming_shuntian"),("ming_shuntian","ming_jinan"),("ming_jinan","ming_hangzhou"),("ming_hangzhou","ming_guangzhou"),("ming_shuntian","ming_xian"),("ming_shuntian","ming_chengdu")],
    "qing": [("qing_beijing","qing_shengjing"),("qing_beijing","qing_jiangning"),("qing_jiangning","qing_hangzhou"),("qing_hangzhou","qing_guangzhou"),("qing_beijing","qing_chengdu")],
    "republic": [("roc_beijing","roc_nanjing"),("roc_nanjing","roc_shanghai"),("roc_nanjing","roc_wuhan"),("roc_wuhan","roc_chongqing"),("roc_wuhan","roc_guangzhou"),("roc_shanghai","roc_guangzhou")],
}


def _build() -> Dict[str, Node]:
    by_id: Dict[str, Node] = {}
    module_ranges = {mid: (start, end) for mid, _name, start, end, _stages in MODULES}
    for node in _RAW:
        if node["regionId"] in by_id:
            raise ValueError("duplicate openworld region: " + node["regionId"])
        lo, hi = module_ranges[node["moduleId"]]
        node = dict(node)
        node["startYear"] = lo
        node["endYear"] = hi
        node["neighbors"] = []
        by_id[node["regionId"]] = node
    all_links: Dict[str, List[tuple]] = {m: list(v) for m, v in _LINKS.items()}
    for m, extra in _EXTRA_LINKS.items():
        all_links.setdefault(m, []).extend(extra)
    for module, pairs in all_links.items():
        for a, b in pairs:
            if a not in by_id or b not in by_id:
                raise ValueError("openworld link references missing node: %s/%s" % (a, b))
            by_id[a]["neighbors"].append(b)
            by_id[b]["neighbors"].append(a)
    for node in by_id.values():
        node["neighbors"] = sorted(set(node["neighbors"]))
    return by_id


REGIONS: Dict[str, Node] = _build()
BY_MODULE: Dict[str, List[Node]] = {}
for _node in REGIONS.values():
    BY_MODULE.setdefault(_node["moduleId"], []).append(_node)
for _rows in BY_MODULE.values():
    _rows.sort(key=lambda r: (r["x"], r["y"], r["regionId"]))


def has_region(region_id: str) -> bool:
    return str(region_id or "") in REGIONS


def get_region(region_id: str) -> Optional[Node]:
    return REGIONS.get(str(region_id or ""))


def module_regions(module_id: str) -> List[Node]:
    return list(BY_MODULE.get(str(module_id or ""), []))


def region_for_year(year: int) -> List[Node]:
    return module_regions(module_for(int(year))["moduleId"])


def fallback_region(year: int) -> Optional[Node]:
    rows = region_for_year(year)
    return rows[0] if rows else None


def module_has_all_nodes(module_id: str) -> bool:
    return len(BY_MODULE.get(module_id, [])) >= 4


def validate() -> List[str]:
    errors: List[str] = []
    ranges = {mid: (start, end) for mid, _n, start, end, _s in MODULES}
    for mid in ranges:
        if len(BY_MODULE.get(mid, [])) < 4:
            errors.append("module {} has fewer than 4 regions".format(mid))
    for rid, node in REGIONS.items():
        mid = node["moduleId"]
        if mid not in ranges:
            errors.append("{} unknown module {}".format(rid, mid))
            continue
        lo, hi = ranges[mid]
        if not (lo <= int(node["startYear"]) <= hi and lo <= int(node["endYear"]) <= hi):
            errors.append("{} years outside module".format(rid))
        for nid in node["neighbors"]:
            other = REGIONS.get(nid)
            if other is None:
                errors.append("{} missing neighbor {}".format(rid, nid))
            elif rid not in other["neighbors"]:
                errors.append("{} -> {} not symmetric".format(rid, nid))
            elif other["moduleId"] != mid:
                errors.append("{} crosses module to {}".format(rid, nid))
    return errors


# 地方风土：地形 + 时代制度 + 本地特例。
TERRAIN_LABELS = {
    "capital": ("都邑", "capital"),
    "city": ("城郭", "walled city"),
    "village": ("乡里", "village"),
    "water": ("水乡", "water town"),
    "coast": ("海港", "coastal port"),
    "mountain": ("山城", "mountain town"),
    "plain": ("平畴", "plains"),
    "desert": ("沙碛", "desert road"),
    "steppe": ("草原", "steppe"),
}

TERRAIN_BY_KIND = {
    "capital": "capital", "port": "coast", "commandery": "plain",
    "county": "village", "city": "city", "hamlet": "village", "kingdom": "city", "pass": "mountain",
}

TERRAIN_BY_REGION: Dict[str, str] = {
    "li_feng": "village", "hao_jing": "capital", "luo_yi": "capital", "qi_yingqiu": "plain",
    "lu_qufu": "plain", "jin_tang": "mountain", "wei_chaoge": "plain", "song_shangqiu": "plain",
    "sa_linzi": "plain", "sa_jiang": "mountain", "sa_ying": "water", "sa_yong": "plain",
    "sa_gusu": "water", "ws_xianyang": "plain", "ws_linzi": "plain", "ws_ying": "water",
    "ws_handan": "plain", "ws_xinzheng": "plain", "qin_xianyang": "plain", "qin_luoyang": "plain",
    "qin_handan": "plain", "qin_linzi": "plain", "qin_kuaiji": "water", "qin_chengdu": "water",
    "wh_changan": "capital", "wh_luoyang": "plain", "wh_dunhuang": "desert", "wh_chengdu": "water",
    "eh_dunhuang": "desert", "eh_xiangyang": "mountain", "tk_chengdu": "water", "tk_jianye": "water",
    "tk_xuchang": "plain", "tk_ye": "plain", "wj_luoyang": "capital", "wj_guzang": "desert",
    "ej_jiankang": "water", "ej_wu": "water", "ej_luoyang": "plain", "ns_jiankang": "water",
    "ns_pingcheng": "steppe", "ns_luoyang": "plain", "ns_changan": "plain", "sui_daxing": "capital",
    "sui_hangzhou": "water", "sui_jiangdu": "water", "tang_changan": "capital", "tang_luoyang": "plain",
    "tang_chengdu": "water", "tang_yangzhou": "water", "tang_mingzhou": "coast", "tang_guangzhou": "coast",
    "tang_youzhou": "mountain", "fd_kaifeng": "capital", "fd_jinling": "water", "fd_changsha": "water",
    "nsong_kaifeng": "capital", "nsong_hangzhou": "water", "nsong_quanzhou": "coast",
    "ssong_linan": "water", "ssong_quanzhou": "coast", "ssong_ezhou": "water", "ssong_jiankang": "water",
    "ljx_shangjing": "steppe", "ljx_yanjing": "capital", "ljx_huining": "steppe", "ljx_zhongjing": "steppe",
    "yuan_dadu": "capital", "yuan_shangdu": "steppe", "yuan_hangzhou": "water", "yuan_quanzhou": "coast",
    "yuan_guangzhou": "coast", "ming_yingtian": "water", "ming_shuntian": "capital",
    "ming_hangzhou": "water", "ming_ningbo": "coast", "ming_guangzhou": "coast", "ming_chengdu": "water",
    "qing_beijing": "capital", "qing_shengjing": "city", "qing_jiangning": "water",
    "qing_hangzhou": "water", "qing_shanghai": "coast", "qing_guangzhou": "coast",
    "roc_beijing": "capital", "roc_nanjing": "water", "roc_shanghai": "coast", "roc_wuhan": "water",
    "roc_shenyang": "city",
}

CUSTOMS_BY_MODULE: Dict[str, List[str]] = {
    "western_zhou": ["籍田", "社祭", "乡饮酒", "宗法"],
    "spring_autumn": ["盟誓", "乡校", "社祭", "赋役"],
    "warring_states": ["变法", "军功", "市井", "水利"],
    "qin": ["军功爵", "驰道", "郡县", "仓律"],
    "western_han": ["更卒", "常平", "经学", "边塞"],
    "eastern_han": ["太学", "乡里", "义仓", "察举"],
    "three_kingdoms": ["屯田", "军府", "门第", "江防"],
    "western_jin": ["课田", "门阀", "清谈", "州郡"],
    "eastern_jin": ["侨置", "士族", "佛寺", "江南"],
    "northern_southern": ["均田", "寺院", "侨旧", "南北"],
    "sui": ["大运河", "义仓", "府兵", "科举"],
    "tang": ["坊市", "科举", "驿传", "胡商"],
    "five_dynasties": ["军镇", "牙兵", "茶马", "割据"],
    "northern_song": ["瓦子", "交子", "保甲", "书院"],
    "southern_song": ["市舶", "行在", "乡约", "海防"],
    "liao_jin_xia": ["捺钵", "部族", "驿路", "边市"],
    "yuan": ["村社", "站赤", "河工", "色目"],
    "ming": ["里甲", "卫所", "市舶", "书院"],
    "qing": ["保甲", "旗地", "漕运", "海关"],
    "republic": ["保甲", "商会", "邮路", "新学"],
}

CUSTOMS_BY_REGION: Dict[str, List[str]] = {
    "tang_chengdu": ["蜀锦", "茶肆", "水碓", "蚕市"],
    "tang_yangzhou": ["运河", "盐商", "铜镜", "夜市"],
    "tang_mingzhou": ["海舶", "鱼盐", "港口", "市舶"],
    "tang_guangzhou": ["香药", "蕃坊", "海舶", "市舶"],
    "wh_dunhuang": ["丝路", "烽燧", "商队", "佛窟"],
    "eh_dunhuang": ["丝路", "烽燧", "佛窟", "商队"],
    "ssong_quanzhou": ["市舶", "蕃商", "海舶", "瓷器"],
    "yuan_quanzhou": ["刺桐", "海舶", "蕃商", "瓷器"],
    "nsong_hangzhou": ["运河", "瓦子", "丝帛", "茶肆"],
    "ssong_linan": ["行在", "瓦子", "西湖", "丝帛"],
    "ming_hangzhou": ["运河", "丝帛", "书院", "茶肆"],
    "ming_ningbo": ["市舶", "海舶", "鱼盐", "港口"],
    "qing_shengjing": ["旗地", "人参", "边市", "骑射"],
    "qing_shanghai": ["海关", "洋行", "码头", "租界"],
    "roc_shanghai": ["洋行", "码头", "报纸", "电车"],
    "roc_wuhan": ["江汉", "码头", "商会", "新军"],
    "ljx_shangjing": ["捺钵", "部族", "驿路", "边市"],
    "ljx_yanjing": ["宫城", "市井", "驿路", "边市"],
}


def region_profile(node: Node) -> Dict[str, Any]:
    rid = str(node.get("regionId") or "")
    kind = str(node.get("kind") or "village")
    terrain = TERRAIN_BY_REGION.get(rid) or TERRAIN_BY_KIND.get(kind, "village")
    module = str(node.get("moduleId") or "")
    customs = list(CUSTOMS_BY_REGION.get(rid) or CUSTOMS_BY_MODULE.get(module) or ["乡里", "市集"])
    if kind == "port" and "海舶" not in customs:
        customs.append("海舶")
    if kind == "capital" and "都邑" not in customs:
        customs.append("都邑")
    # 去重并限制 4 条
    seen = []
    for x in customs:
        if x not in seen:
            seen.append(x)
    return {
        "terrain": terrain,
        "terrainZh": TERRAIN_LABELS.get(terrain, ("乡里", "village"))[0],
        "terrainEn": TERRAIN_LABELS.get(terrain, ("乡里", "village"))[1],
        "customs": seen[:4],
    }


# 史源复核：每个朝代模块必须出现的关键都邑/都城（只列可考的核心节点）。
EXPECTED_KEY_REGIONS: Dict[str, List[str]] = {
    "western_zhou": ["hao_jing", "luo_yi", "qi_yingqiu", "lu_qufu"],
    "spring_autumn": ["sa_luoyi", "sa_linzi", "sa_jiang", "sa_ying", "sa_yong"],
    "warring_states": ["ws_xianyang", "ws_linzi", "ws_ying", "ws_handan", "ws_daliang", "ws_ji"],
    "qin": ["qin_xianyang", "qin_luoyang"],
    "western_han": ["wh_changan", "wh_luoyang"],
    "eastern_han": ["eh_luoyang", "eh_changan"],
    "three_kingdoms": ["tk_luoyang", "tk_chengdu", "tk_jianye"],
    "western_jin": ["wj_luoyang", "wj_changan"],
    "eastern_jin": ["ej_jiankang"],
    "northern_southern": ["ns_jiankang", "ns_luoyang", "ns_pingcheng"],
    "sui": ["sui_daxing", "sui_luoyang"],
    "tang": ["tang_changan", "tang_luoyang"],
    "five_dynasties": ["fd_kaifeng", "fd_luoyang", "fd_jinling"],
    "northern_song": ["nsong_kaifeng", "nsong_luoyang", "nsong_yingtian", "nsong_daming"],
    "southern_song": ["ssong_linan", "ssong_jiankang"],
    "liao_jin_xia": ["ljx_shangjing", "ljx_yanjing", "ljx_xingqing", "ljx_huining"],
    "yuan": ["yuan_dadu", "yuan_shangdu"],
    "ming": ["ming_yingtian", "ming_shuntian"],
    "qing": ["qing_beijing", "qing_shengjing"],
    "republic": ["roc_beijing", "roc_nanjing"],
}


# 逐条史学复核状态（2026-11-13，TASK-B 内容组）。
# - 151 个节点均已逐条对照 sourceNote/noteZh 复核；
# - 有争议的条目不再写死，统一记入 CAVEATS，正文采用“有异说/不写死”的谨慎表述。
REVIEW_AT = "2026-11-13"
REVIEW_STATUS = "terminal"
REVIEW_CAVEATS: Dict[str, str] = {
    "qin_luoyang": "三川郡治所在史料有异说，正文不写死为洛阳。",
    "qin_ji": "早期燕都具体所在有考古讨论；正文只写蓟为燕旧都、秦灭燕后入秦。",
    "wz_ji": "早期燕都具体所在有考古讨论；正文已注明。",
    "ssong_ezhou": "荆湖北路治所不写死；正文只写鄂州为要地。",
    "tk_xuchang": "许昌为汉魏旧都/曹魏五都之一，非曹魏正式国都；正文已注明。",
    "sa_jiang": "晋都绛的起讫与晋献公/文公关系按《左传》系年作概述，不写具体迁都年份。",
}


def review_ledger() -> List[Dict[str, Any]]:
    """供外部史学编辑逐条审校的完整台账；只读、可导出 CSV。"""
    from . import sublocations as _subloc

    rows: List[Dict[str, Any]] = []
    for node in sorted(REGIONS.values(), key=lambda n: (n["moduleId"], n["regionId"])):
        rows.append({
            "moduleId": node["moduleId"],
            "regionId": node["regionId"],
            "nameZh": node["nameZh"],
            "nameEn": node["nameEn"],
            "kind": node["kind"],
            "startYear": int(node["startYear"]),
            "endYear": int(node["endYear"]),
            "sourceNote": node["sourceNote"],
            "noteZh": node["noteZh"],
            "noteEn": node["noteEn"],
            "reviewStatus": "caveat" if node["regionId"] in REVIEW_CAVEATS else "reviewed",
            "reviewedAt": REVIEW_AT,
            "caveat": REVIEW_CAVEATS.get(node["regionId"], ""),
            "districtCount": len(_subloc.for_region(node)),
            "districtCaveat": "区划为概括性通名，不是具体遗址复原。",
        })
    return rows


def review_audit() -> Dict[str, Any]:
    """逐条复核台账：覆盖全部节点，并把有争议条目显式列出。"""
    caveats = [rid for rid in REVIEW_CAVEATS if rid in REGIONS]
    missing = [rid for rid in REVIEW_CAVEATS if rid not in REGIONS]
    total = len(REGIONS)
    clean = total - len(caveats)
    return {
        "status": REVIEW_STATUS,
        "reviewedAt": REVIEW_AT,
        "reviewedRegions": clean,
        "caveatedRegions": len(caveats),
        "totalRegions": total,
        "caveats": len(caveats),
        "caveatIds": caveats,
        "caveatDetail": {rid: REVIEW_CAVEATS[rid] for rid in caveats},
        "missingCaveatRefs": missing,
    }


def audit() -> Dict[str, Any]:
    """史源/结构审计；不是史学终审，只阻止明显缺都邑/越年/孤点。"""
    errors: List[str] = list(validate())
    warnings: List[str] = []
    for module_id, expected in EXPECTED_KEY_REGIONS.items():
        actual = {n["regionId"] for n in BY_MODULE.get(module_id, [])}
        missing = [r for r in expected if r not in actual]
        if missing:
            errors.append("module {} missing key regions: {}".format(module_id, ", ".join(missing)))
    for rid, node in REGIONS.items():
        note = str(node.get("sourceNote") or "").strip()
        if len(note) < 4:
            warnings.append("{} sourceNote too short".format(rid))
        if str(node.get("kind")) == "capital" and "都" not in str(node.get("noteZh") or "") and "京" not in str(node.get("noteZh") or ""):
            warnings.append("{} marked capital but note lacks 都/京".format(rid))
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "modules": len(BY_MODULE),
        "regions": len(REGIONS),
        "keyRegions": sum(len(v) for v in EXPECTED_KEY_REGIONS.values()),
        "sourceNoteCoverage": round(
            sum(1 for n in REGIONS.values() if str(n.get("sourceNote") or "").strip()) / max(1, len(REGIONS)), 3
        ),
        "review": review_audit(),
    }
