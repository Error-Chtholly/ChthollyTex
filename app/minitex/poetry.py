"""A small, offline anthology of sonnet lines shown on the welcome screen.

One quote is selected per application launch and cached in ``pick_quote`` so
re-rendering the UI (theme / language change) does not reshuffle it.  The
quotes are public-domain lines from Shakespeare's Sonnets with concise Chinese
renderings for the bilingual interface.
"""
from __future__ import annotations

import random

SONNET_QUOTES: list[dict[str, str]] = [
    {
        "en": "Shall I compare thee to a summer's day?\nThou art more lovely and more temperate.",
        "zh": "我能否把你比作夏日？\n你比夏日更可爱，也更温婉。",
        "src_en": "Shakespeare, Sonnet 18",
        "src_zh": "莎士比亚《十四行诗》第 18 首",
    },
    {
        "en": "When in disgrace with fortune and men's eyes,\nI all alone beweep my outcast state.",
        "zh": "当我因命运与世人目光而失意，\n独自为被放逐的处境暗自垂泪。",
        "src_en": "Shakespeare, Sonnet 29",
        "src_zh": "莎士比亚《十四行诗》第 29 首",
    },
    {
        "en": "Let me not to the marriage of true minds\nAdmit impediments. Love is not love\nWhich alters when it alteration finds.",
        "zh": "我绝不承认两颗真心的结合\n会有什么阻碍；爱若遇变即变，\n那便不是真爱。",
        "src_en": "Shakespeare, Sonnet 116",
        "src_zh": "莎士比亚《十四行诗》第 116 首",
    },
    {
        "en": "So long as men can breathe or eyes can see,\nSo long lives this, and this gives life to thee.",
        "zh": "只要人还能呼吸，眼还能凝望，\n这诗便长存，并予你以生命。",
        "src_en": "Shakespeare, Sonnet 18",
        "src_zh": "莎士比亚《十四行诗》第 18 首",
    },
    {
        "en": "How like a winter hath my absence been\nFrom thee, the pleasure of the fleeting year!",
        "zh": "离你而去，竟如寒冬般漫长；\n你是我流转岁月里全部的欢愉。",
        "src_en": "Shakespeare, Sonnet 97",
        "src_zh": "莎士比亚《十四行诗》第 97 首",
    },
    {
        "en": "When to the sessions of sweet silent thought\nI summon up remembrance of things past.",
        "zh": "当我在甜蜜而静默的沉思里，\n唤起对往昔种种的回忆。",
        "src_en": "Shakespeare, Sonnet 30",
        "src_zh": "莎士比亚《十四行诗》第 30 首",
    },
    {
        "en": "This thou perceiv'st, which makes thy love more strong:\nTo love that well which thou must leave ere long.",
        "zh": "你既看清此理，爱意便愈发坚定：\n去深爱那不久便要离你而去的一切。",
        "src_en": "Shakespeare, Sonnet 73",
        "src_zh": "莎士比亚《十四行诗》第 73 首",
    },
    {
        "en": "When I do count the clock that tells the time,\nAnd see the brave day sunk in hideous night;",
        "zh": "当我数着报时的钟声，\n看着灿烂白昼沉入可怖的夜色；",
        "src_en": "Shakespeare, Sonnet 12",
        "src_zh": "莎士比亚《十四行诗》第 12 首",
    },
    {
        "en": "When I consider every thing that grows\nHolds in perfection but a little moment,",
        "zh": "当我想到世间一切生长之物，\n都只在片刻之间保有完美，",
        "src_en": "Shakespeare, Sonnet 15",
        "src_zh": "莎士比亚《十四行诗》第 15 首",
    },
    {
        "en": "Who will believe my verse in time to come,\nIf it were filled with your most high deserts?",
        "zh": "后世之人谁会相信我这些诗行，\n若它们写满了你至高无上的美德？",
        "src_en": "Shakespeare, Sonnet 17",
        "src_zh": "莎士比亚《十四行诗》第 17 首",
    },
    {
        "en": "Weary with toil, I haste me to my bed,\nThe dear repose for limbs with travel tired;",
        "zh": "疲惫于劳作，我匆匆奔向床榻，\n让倦于奔波的四肢得到安歇；",
        "src_en": "Shakespeare, Sonnet 27",
        "src_zh": "莎士比亚《十四行诗》第 27 首",
    },
    {
        "en": "Not marble, nor the gilded monuments\nOf princes, shall outlive this powerful rhyme;",
        "zh": "无论大理石，还是王公们镀金的丰碑，\n都无法比这首有力的诗活得更久；",
        "src_en": "Shakespeare, Sonnet 55",
        "src_zh": "莎士比亚《十四行诗》第 55 首",
    },
    {
        "en": "Like as the waves make towards the pebbled shore,\nSo do our minutes hasten to their end;",
        "zh": "正如浪潮奔向铺满卵石的海岸，\n我们的分秒也匆匆奔赴终点；",
        "src_en": "Shakespeare, Sonnet 60",
        "src_zh": "莎士比亚《十四行诗》第 60 首",
    },
    {
        "en": "Since brass, nor stone, nor earth, nor boundless sea,\nBut sad mortality o'ersways their power,",
        "zh": "既然青铜、岩石、大地与无垠沧海，\n都逃不过终将消逝的宿命主宰，",
        "src_en": "Shakespeare, Sonnet 65",
        "src_zh": "莎士比亚《十四行诗》第 65 首",
    },
    {
        "en": "Farewell! thou art too dear for my possessing,\nAnd like enough thou know'st thy estimate:",
        "zh": "再会吧！你太珍贵，我无从拥有，\n而你也大抵明白自己的价值：",
        "src_en": "Shakespeare, Sonnet 87",
        "src_zh": "莎士比亚《十四行诗》第 87 首",
    },
    {
        "en": "To me, fair friend, you never can be old,\nFor as you were when first your eye I eyed,",
        "zh": "挚友，在我眼中你永远不会老去，\n因为我初见你眼波时你便是这般模样，",
        "src_en": "Shakespeare, Sonnet 104",
        "src_zh": "莎士比亚《十四行诗》第 104 首",
    },
    {
        "en": "My mistress' eyes are nothing like the sun;\nCoral is far more red than her lips' red;",
        "zh": "我爱人的眼睛一点也不像太阳；\n珊瑚远比她唇上的红更红；",
        "src_en": "Shakespeare, Sonnet 130",
        "src_zh": "莎士比亚《十四行诗》第 130 首",
    },
    {
        "en": "When my love swears that she is made of truth,\nI do believe her, though I know she lies,",
        "zh": "当爱人发誓说她字字真诚，\n我明知是谎，却仍愿相信，",
        "src_en": "Shakespeare, Sonnet 138",
        "src_zh": "莎士比亚《十四行诗》第 138 首",
    },
    {
        "en": "Poor soul, the centre of my sinful earth,\nThese rebel powers that thee array,",
        "zh": "可怜的灵魂，我罪孽之身的中心，\n被这些叛逆的力量团团围困，",
        "src_en": "Shakespeare, Sonnet 146",
        "src_zh": "莎士比亚《十四行诗》第 146 首",
    },
    {
        "en": "Sin of self-love possesseth all mine eye\nAnd all my soul and all my every part;",
        "zh": "自恋的罪过占满我的双眼，\n占满我的灵魂与身心的每一处；",
        "src_en": "Shakespeare, Sonnet 62",
        "src_zh": "莎士比亚《十四行诗》第 62 首",
    },
    {
        "en": "From fairest creatures we desire increase,\nThat thereby beauty's rose might never die.",
        "zh": "对最美的事物，我们愿其繁衍不息，\n好让美的玫瑰永远不必凋零。",
        "src_en": "Shakespeare, Sonnet 1",
        "src_zh": "莎士比亚《十四行诗》第 1 首",
    },
    {
        "en": "When forty winters shall besiege thy brow,\nAnd dig deep trenches in thy beauty's field,",
        "zh": "当四十个冬天围攻你的额角，\n在你美的原野上掘出深深沟壑，",
        "src_en": "Shakespeare, Sonnet 2",
        "src_zh": "莎士比亚《十四行诗》第 2 首",
    },
    {
        "en": "Those hours, that with gentle work did frame\nThe lovely gaze where every eye doth dwell,",
        "zh": "时光曾以温柔的双手细细雕琢\n那令众人目光流连的可爱容颜，",
        "src_en": "Shakespeare, Sonnet 5",
        "src_zh": "莎士比亚《十四行诗》第 5 首",
    },
    {
        "en": "Music to hear, why hear'st thou music sadly?\nSweets with sweets war not, joy delights in joy.",
        "zh": "既爱听音乐，为何听乐时却黯然神伤？\n甘美不与甘美相争，喜悦亦乐见喜悦。",
        "src_en": "Shakespeare, Sonnet 8",
        "src_zh": "莎士比亚《十四行诗》第 8 首",
    },
    {
        "en": "Devouring Time, blunt thou the lion's paws,\nAnd make the earth devour her own sweet brood;",
        "zh": "吞噬一切的时光，磨钝狮子的利爪，\n让大地吞食她自己的可爱儿孙；",
        "src_en": "Shakespeare, Sonnet 19",
        "src_zh": "莎士比亚《十四行诗》第 19 首",
    },
    {
        "en": "As an unperfect actor on the stage\nWho with his fear is put besides his part,",
        "zh": "像舞台上一位尚不纯熟的演员，\n因怯场而乱了自己的台词，",
        "src_en": "Shakespeare, Sonnet 23",
        "src_zh": "莎士比亚《十四行诗》第 23 首",
    },
    {
        "en": "Full many a glorious morning have I seen\nFlatter the mountain-tops with sovereign eye,",
        "zh": "我见过许多灿烂辉煌的清晨，\n以君临般的目光抚慰群峰，",
        "src_en": "Shakespeare, Sonnet 33",
        "src_zh": "莎士比亚《十四行诗》第 33 首",
    },
    {
        "en": "Mine eye and heart are at a mortal war\nHow to divide the conquest of thy sight;",
        "zh": "我的眼与心正陷入一场死战，\n争着如何瓜分你的身影；",
        "src_en": "Shakespeare, Sonnet 46",
        "src_zh": "莎士比亚《十四行诗》第 46 首",
    },
    {
        "en": "What is your substance, whereof are you made,\nThat millions of strange shadows on you tend?",
        "zh": "你的本质是什么，由何物构成，\n竟有千万个奇异的身影追随你？",
        "src_en": "Shakespeare, Sonnet 53",
        "src_zh": "莎士比亚《十四行诗》第 53 首",
    },
    {
        "en": "When I have seen by Time's fell hand defaced\nThe rich proud cost of outworn buried age;",
        "zh": "当我看见时光的残酷之手\n毁损往昔埋藏的华美遗迹；",
        "src_en": "Shakespeare, Sonnet 64",
        "src_zh": "莎士比亚《十四行诗》第 64 首",
    },
    {
        "en": "No longer mourn for me when I am dead\nThan you shall hear the surly sullen bell",
        "zh": "我死后你不必为我哀悼太久，\n只在听见那沉闷阴郁的钟声时，",
        "src_en": "Shakespeare, Sonnet 71",
        "src_zh": "莎士比亚《十四行诗》第 71 首",
    },
    {
        "en": "Was it the proud full sail of his great verse,\nBound for the prize of all too precious you,",
        "zh": "是他那雄浑诗句的满帆，\n载着雄心驶向你无价的港湾，",
        "src_en": "Shakespeare, Sonnet 86",
        "src_zh": "莎士比亚《十四行诗》第 86 首",
    },
    {
        "en": "Some glory in their birth, some in their skill,\nSome in their wealth, some in their body's force,",
        "zh": "有人以出身自傲，有人以技艺，\n有人以财富，有人以强健的体魄，",
        "src_en": "Shakespeare, Sonnet 91",
        "src_zh": "莎士比亚《十四行诗》第 91 首",
    },
    {
        "en": "They that have power to hurt and will do none,\nThat do not do the thing they most do show,",
        "zh": "那些有力量伤害却不愿伤人的人，\n那些从不轻易显露所具之力的人，",
        "src_en": "Shakespeare, Sonnet 94",
        "src_zh": "莎士比亚《十四行诗》第 94 首",
    },
    {
        "en": "From you have I been absent in the spring,\nWhen proud-pied April, dressed in all his trim,",
        "zh": "我曾离开你，在春天里，\n那时斑斓骄傲的四月正盛装而来，",
        "src_en": "Shakespeare, Sonnet 98",
        "src_zh": "莎士比亚《十四行诗》第 98 首",
    },
    {
        "en": "When in the chronicle of wasted time\nI see descriptions of the fairest wights,",
        "zh": "当我翻阅逝去时光的编年史，\n读到对绝代佳人的描绘，",
        "src_en": "Shakespeare, Sonnet 106",
        "src_zh": "莎士比亚《十四行诗》第 106 首",
    },
    {
        "en": "O, never say that I was false of heart,\nThough absence seem'd my flame to qualify.",
        "zh": "啊，请别说我变了心肠，\n虽然别离似乎让我的热情减温。",
        "src_en": "Shakespeare, Sonnet 109",
        "src_zh": "莎士比亚《十四行诗》第 109 首",
    },
    {
        "en": "How oft, when thou, my music, music play'st,\nUpon that blessed wood whose motion sounds",
        "zh": "多少次，当你——我的音乐——奏响音乐，\n在那受祝福的木键上，指尖起落，",
        "src_en": "Shakespeare, Sonnet 128",
        "src_zh": "莎士比亚《十四行诗》第 128 首",
    },
    {
        "en": "Th' expense of spirit in a waste of shame\nIs lust in action; and till action, lust",
        "zh": "耗尽精神于羞耻的荒原，\n那便是行动中的情欲；而在行动之前，",
        "src_en": "Shakespeare, Sonnet 129",
        "src_zh": "莎士比亚《十四行诗》第 129 首",
    },
    {
        "en": "O me, what eyes hath Love put in my head,\nWhich have no correspondence with true sight!",
        "zh": "唉，爱神在我头脑里安了怎样的眼睛，\n竟与真实的视觉全然不符！",
        "src_en": "Shakespeare, Sonnet 148",
        "src_zh": "莎士比亚《十四行诗》第 148 首",
    },
    {
        "en": "O, from what power hast thou this powerful might\nWith insufficiency my heart to sway?",
        "zh": "啊，你从哪里得来这强大的力量，\n竟能凭自身缺憾左右我的心？",
        "src_en": "Shakespeare, Sonnet 150",
        "src_zh": "莎士比亚《十四行诗》第 150 首",
    },
]

_LAUNCH_QUOTE: dict[str, str] | None = None


def pick_quote() -> dict[str, str]:
    global _LAUNCH_QUOTE
    if _LAUNCH_QUOTE is None:
        _LAUNCH_QUOTE = random.choice(SONNET_QUOTES)
    return _LAUNCH_QUOTE


def reset_launch_quote() -> None:
    """For tests and explicit new-window launches."""
    global _LAUNCH_QUOTE
    _LAUNCH_QUOTE = None