# -*- coding: utf-8 -*-
"""
S7 面相手相引擎
面相：三停四渎五官五岳十二宫气色 + 面相格局
手相：三大主线 + 十四辅助线 + 九大丘 + 指纹手型 + 特殊纹

输入：面相特征字典 / 手相特征字典（手动选特征）
输出：
  · 面相：三停评分/五官评分/十二宫逐宫/气色/五岳/面相格局/综合评分
  · 手相：三大主线/辅助线/九大丘/特殊纹/手型指纹/综合评分
  · 三端分析 + 权限分层 sections
"""

from typing import List as _List, Dict as _Dict, Tuple as _Tuple, Optional as _Optional

from zhouyi.engines.base import (
    Analysis, DivinationEngine, EngineInput, EngineResult, Report,
)


# ============================================================
# 一、面相常量
# ============================================================

# 三停：上停(额)主早年(15-30)、中停(鼻)主中年(31-50)、下停(颌)主晚年(51+)
SANTING_INFO = {
    "上停": {
        "age_range": "15-30岁",
        "aspect": "早年运（父母、智慧、学业）",
        "good": "额头宽阔饱满，丰隆明润，主早年得志，聪明智慧，父母荫庇",
        "bad": "额头窄小凹陷，有疤痕纹痣，主早年辛苦，学业受阻，父母缘薄",
    },
    "中停": {
        "age_range": "31-50岁",
        "aspect": "中年运（事业、婚姻、财运）",
        "good": "鼻梁挺直丰隆，颧骨平满有肉，主中年事业有成，财运亨通",
        "bad": "鼻梁歪斜凹陷，颧骨尖耸无肉，主中年事业波折，破财损妻",
    },
    "下停": {
        "age_range": "51岁后",
        "aspect": "晚年运（子女、福禄、寿元）",
        "good": "下巴圆润饱满，双腮有肉，主晚年安乐，子女孝顺，福寿绵长",
        "bad": "下巴尖削无肉，腮骨外翻，主晚年孤独，子女缘薄，操劳不息",
    },
}

# 五官
WUGUAN_INFO = {
    "眉": {
        "aspect": "保寿官（兄弟、朋友、人际）",
        "good": "眉清目秀，眉长过目，毛顺色润，主人际佳，兄弟和睦，长寿",
        "bad": "眉散乱逆，短不及目，黄薄稀疏，主人际差，兄弟不和，性急",
        "types": {
            "剑眉": ("吉", "眉如剑形，尾端上翘，主英武果断，事业有成"),
            "柳叶眉": ("吉", "眉如柳叶，弯曲秀长，主温柔聪慧，人缘好"),
            "一字眉": ("半吉", "眉如一字，平直刚毅，主刚强果断但固执"),
            "八字眉": ("半吉", "眉尾下垂如八字，主性格随和但缺乏斗志"),
            "散眉": ("凶", "眉毛散乱无序，主性格不稳，人际多波"),
            "短眉": ("凶", "眉短不及目，主性急短虑，兄弟缘薄"),
        },
    },
    "眼": {
        "aspect": "监察官（心性、智慧、感情）",
        "good": "眼大有神，黑白分明，眼神温和坚定，主心正聪明，感情专一",
        "bad": "眼小无神，白多黑少，眼神闪烁不定，主心术不正，感情多波",
        "types": {
            "龙眼": ("吉", "眼大而有神，黑白分明，主大贵，位极人臣"),
            "凤眼": ("吉", "眼长而秀，波纹如凤，主聪慧贵气，才华出众"),
            "桃花眼": ("半吉", "眼似桃花，水汪汪，主异性缘佳但感情多波"),
            "三角眼": ("凶", "眼呈三角，主阴险狡诈，心机深沉"),
            "三白眼": ("凶", "眼白过多，主克亲害己，性格偏激"),
            "死鱼眼": ("凶", "眼无神采，主精气不足，运势低迷"),
        },
    },
    "鼻": {
        "aspect": "审辨官（财运、健康、配偶）",
        "good": "鼻梁挺直丰隆，鼻头有肉，鼻翼饱满，主财运佳，配偶美，身体好",
        "bad": "鼻梁歪斜凹陷，鼻头尖削无肉，鼻翼薄露孔，主破财，婚姻不顺",
        "types": {
            "悬胆鼻": ("吉", "鼻如悬胆，鼻头圆厚有肉，主大富大贵"),
            "伏犀鼻": ("吉", "鼻梁高挺直通印堂，主大贵，位高权重"),
            "蒜头鼻": ("半吉", "鼻头大如蒜，主厚道但缺乏气质，财运尚可"),
            "鹰钩鼻": ("凶", "鼻如鹰钩，尖曲无肉，主精明刻薄，算计他人"),
            "塌鼻": ("凶", "鼻梁低陷，主缺乏自信，财运不济，中年辛苦"),
            "露孔鼻": ("凶", "鼻孔外露，主破财漏财，难以积蓄"),
        },
    },
    "口": {
        "aspect": "出纳官（言语、食禄、欲望）",
        "good": "口大唇红，唇厚均匀，嘴角上扬，主言语有信，食禄丰厚，福气好",
        "bad": "口小唇薄，嘴角下垂，唇色暗淡，主言语失信，食禄不佳",
        "types": {
            "四字口": ("吉", "口形方正如四字，主言语有信，事业有成"),
            "仰月口": ("吉", "嘴角上扬如仰月，主乐观开朗，晚年享福"),
            "樱桃口": ("吉", "口小唇红如樱桃，主秀气聪慧，女性尤佳"),
            "覆船口": ("凶", "嘴角下垂如覆船，主悲观消极，晚年孤独"),
            "吹火口": ("凶", "口如吹火，唇尖外翻，主口舌是非，破财"),
            "歪斜口": ("凶", "口角歪斜，主言语不实，心术不正"),
        },
    },
    "耳": {
        "aspect": "采听官（智慧、福寿、幼年）",
        "good": "耳大厚实，耳垂有肉，轮廓分明，色白过面，主智慧高，有福寿",
        "bad": "耳小薄削，无耳垂，轮廓不清，色暗于面，主智慧低，福薄",
        "types": {
            "大耳": ("吉", "耳大厚实有垂，主福寿双全，心地善良"),
            "贴脑耳": ("吉", "耳紧贴脑侧，正面不见，主有谋略，富贵双全"),
            "招风耳": ("半吉", "耳外翻招风，主性好动，离乡发展较佳"),
            "小耳": ("凶", "耳小薄削，主胆小怕事，福薄寿短"),
            "无垂耳": ("凶", "耳垂缺失，主自私冷酷，晚福不佳"),
            "轮飞廓反": ("凶", "耳轮外翻耳廓凸出，主叛逆固执，幼年辛苦"),
        },
    },
}

# 十二宫
SHIER_GONG_INFO = {
    "命宫": {
        "location": "双眉之间（印堂）",
        "aspect": "整体运势、性格、愿望",
        "good": "印堂宽阔饱满，光明如镜，主心胸开阔，运势亨通，愿望易成",
        "bad": "印堂窄小凹陷，有纹痣痕，主心胸狭隘，运势受阻，多愁多虑",
    },
    "财帛宫": {
        "location": "鼻子",
        "aspect": "财运、理财能力",
        "good": "鼻梁丰隆，鼻头圆厚，鼻翼饱满，主财源广进，善于理财",
        "bad": "鼻梁歪斜，鼻尖无肉，鼻翼薄露，主破财漏财，理财无方",
    },
    "兄弟宫": {
        "location": "眉毛",
        "aspect": "兄弟朋友、人际关系",
        "good": "眉长过目，清秀顺滑，主兄弟和睦，朋友互助",
        "bad": "眉散逆短，主兄弟不和，朋友背信",
    },
    "夫妻宫": {
        "location": "眼尾（鱼尾）至太阳穴",
        "aspect": "婚姻感情、配偶状况",
        "good": "鱼尾丰满明润，无纹痣疤，主婚姻美满，配偶贤惠",
        "bad": "鱼尾凹陷有纹痣，主婚姻不顺，配偶体弱或克配",
    },
    "子女宫": {
        "location": "下眼睑（泪堂）",
        "aspect": "子女运、生育",
        "good": "泪堂平满明润，主子女孝顺，生育顺利",
        "bad": "泪堂凹陷有纹痣，主子女不孝，生育困难",
    },
    "疾厄宫": {
        "location": "山根（鼻梁上方）至年上",
        "aspect": "健康、灾厄",
        "good": "山根高隆丰润，主身体康健，少病少灾",
        "bad": "山根低陷有纹痣，主体弱多病，易有灾厄",
    },
    "迁移宫": {
        "location": "额角（天仓）至眉尾上方",
        "aspect": "出行、迁徙、在外运势",
        "good": "天仓饱满丰隆，主出行顺利，在外得贵",
        "bad": "天仓凹陷有疤，主出行不利，在外多波",
    },
    "奴仆宫": {
        "location": "下巴两侧（地阁）",
        "aspect": "下属、晚辈、领导力",
        "good": "地阁方圆饱满，主得力下属，晚辈尊敬",
        "bad": "地阁尖削无肉，主下属不服，晚辈不敬",
    },
    "官禄宫": {
        "location": "额头正中（中正）至发际",
        "aspect": "事业、地位、官运",
        "good": "中正丰隆高广，主事业顺遂，地位显赫",
        "bad": "中正凹陷有纹痣，主事业受阻，地位不显",
    },
    "田宅宫": {
        "location": "眉眼之间（上眼睑）",
        "aspect": "不动产、家业、家族",
        "good": "上眼睑饱满丰润，主田宅丰盛，家业兴旺",
        "bad": "上眼睑凹陷狭窄，主田宅稀少，家业不兴",
    },
    "福德宫": {
        "location": "眉尾上方（天仓）至下巴两侧",
        "aspect": "福气、德行、精神享受",
        "good": "天仓地阁俱丰，主福报深厚，德行高尚",
        "bad": "天仓地阁俱陷，主福薄德浅，精神空虚",
    },
    "父母宫": {
        "location": "额日月角（眉头上方）",
        "aspect": "父母缘、长辈运",
        "good": "日月角丰满明润，主父母健在，长辈提携",
        "bad": "日月角凹陷有纹，主父母缘薄，长辈不助",
    },
}

# 五岳
WUYUE_INFO = {
    "南岳": {"location": "额头（衡山）", "aspect": "额主智慧、早年", "good": "高耸丰隆", "bad": "低陷狭窄"},
    "北岳": {"location": "下巴（恒山）", "aspect": "颌主晚年、福禄", "good": "方圆饱满", "bad": "尖削无肉"},
    "中岳": {"location": "鼻子（嵩山）", "aspect": "鼻主中年、财运", "good": "高隆挺直", "bad": "歪斜低陷"},
    "东岳": {"location": "左颧（泰山）", "aspect": "左颧主权力", "good": "平满有肉", "bad": "尖耸无肉"},
    "西岳": {"location": "右颧（华山）", "aspect": "右颧主权力", "good": "平满有肉", "bad": "尖耸无肉"},
}

# 四渎
SIDU_INFO = {
    "耳为江": {"aspect": "耳主智慧", "good": "耳大厚白", "bad": "耳小薄暗"},
    "目为河": {"aspect": "眼主心性", "good": "眼大有神", "bad": "眼小无神"},
    "口为淮": {"aspect": "口主食禄", "good": "口大唇红", "bad": "口小唇薄"},
    "鼻为济": {"aspect": "鼻主财运", "good": "鼻丰隆直", "bad": "鼻歪陷尖"},
}

# 气色
QISE_INFO = {
    "青色": ("半吉", "主惊恐忧愁，春季见之尚可，他季主病灾"),
    "赤色": ("凶", "主血光官非，夏季见之尚可，他季主灾祸"),
    "黄色": ("吉", "主喜庆进财，四季皆吉，黄润明亮最佳"),
    "白色": ("半吉", "主丧服忧愁，秋季见之尚可，他季主丧"),
    "黑色": ("凶", "主灾病破败，冬季见之尚可，他季主大凶"),
    "紫色": ("吉", "主大贵超升，四季皆吉，紫气东来"),
    "润明": ("吉", "气色明润如玉，主运势亨通，万事顺遂"),
    "暗滞": ("凶", "气色暗淡无光，主运势低迷，诸事不顺"),
}

# 面相格局
FACE_GEJU_INFO = {
    "圆字面": ("半吉", "面圆如月，主性格温和，人缘好，但易肥胖懒散"),
    "方字面": ("吉", "面方如田，主性格坚毅，做事果断，有领导力"),
    "长字面": ("半吉", "面长如马，主聪明多谋，但性格多疑，感情波折"),
    "甲字面": ("吉", "上宽下尖如甲，主智慧超群，艺术天分高，但意志薄弱"),
    "由字面": ("半吉", "上尖下宽如由，主物质欲望强，晚运较好"),
    "申字面": ("半吉", "上下尖中间宽如申，主性格多变，中年起运"),
    "王字面": ("吉", "面如王字，骨多肉少，主贵气十足，但晚年孤"),
    "风字面": ("半吉", "面如风字，腮骨外翻，主固执叛逆，离乡发展佳"),
    "同字面": ("吉", "面如同字，方圆端正，主稳重踏实，一生安稳"),
    "目字面": ("半吉", "面长而窄如目，主思虑多，心眼小，但细心"),
}


# ============================================================
# 二、手相常量
# ============================================================

# 三大主线
MAIN_LINES_INFO = {
    "生命线": {
        "aspect": "生命力、健康、寿命",
        "location": "起于虎口弧形绕大鱼际",
        "good": "深长清晰，弧度大包围广阔，主精力充沛，健康长寿",
        "bad": "短浅断裂，弧度小，主体弱多病，精力不足",
        "break_meaning": "生命线断裂主重大疾病或生命危险，需结合流年断时",
    },
    "智慧线": {
        "aspect": "智慧、思维、才能",
        "location": "起于虎口斜向掌心",
        "good": "深长清晰，平直有力，主聪明果断，思维敏捷",
        "bad": "短浅弯垂，断裂分叉，主优柔寡断，思维混乱",
        "break_meaning": "智慧线断裂主头部受伤或精神打击",
    },
    "感情线": {
        "aspect": "感情、婚姻、人际关系",
        "location": "起于小指下方横伸",
        "good": "深长清晰，末端上翘，主感情专一，婚姻美满",
        "bad": "短浅断裂，末端下垂，主感情多波，婚姻不顺",
        "break_meaning": "感情线断裂主感情重大挫折或婚变",
    },
}

# 命运线（事业线）——第四主线
FATE_LINE_INFO = {
    "aspect": "事业、命运、人生走向",
    "location": "手腕上方直伸中指",
    "good": "深长清晰直抵中指根，主事业顺遂，命运亨通",
    "bad": "短浅断裂弯折，主事业多波，命运起伏",
}

# 十四辅助线
AUX_LINES_INFO = {
    "婚姻线": {"aspect": "婚姻、感情", "location": "小指下方掌边", "good": "清晰深长1-2条，主婚姻美满", "bad": "多条杂乱，主感情混乱"},
    "太阳线": {"aspect": "名气、成功、财运", "location": "无名指下方直伸", "good": "深长清晰，主名利双收", "bad": "短浅断裂，主难成大器"},
    "财运线": {"aspect": "财运、理财", "location": "小指下方竖线", "good": "清晰深长，主财运亨通", "bad": "杂乱断裂，主破财漏财"},
    "健康线": {"aspect": "健康状况", "location": "手腕斜伸小指", "good": "细浅无断裂，主体健", "bad": "深粗断裂，主健康不佳"},
    "金星带": {"aspect": "感情、欲望、艺术", "location": "食指中指间弧线", "good": "清晰完整，主感情丰富，艺术天分", "bad": "断裂杂乱，主感情多波"},
    "火星线": {"aspect": "勇气、行动力", "location": "生命线内侧平行线", "good": "清晰深长，主精力旺盛，行动力强", "bad": "短浅断裂，主缺乏勇气"},
    "直觉线": {"aspect": "直觉、第六感", "location": "月丘弧形线", "good": "清晰深长，主直觉敏锐，灵感强", "bad": "短浅模糊，主缺乏直觉"},
    "旅游线": {"aspect": "出行、迁徙", "location": "生命线外侧横线", "good": "清晰，主出行有利", "bad": "杂乱断裂，主出行不利"},
    "影响线": {"aspect": "他人影响", "location": "生命线内侧", "good": "清晰，主得贵人助", "bad": "杂乱，主受他人累"},
    "阻力线": {"aspect": "障碍、困难", "location": "各处横切线", "good": "少而浅，主顺利", "bad": "多而深，主阻碍多"},
    "手腕线": {"aspect": "健康、福寿", "location": "手腕横纹", "good": "清晰3条完整，主福寿双全", "bad": "断裂杂乱，主体弱"},
    "金星丘横纹": {"aspect": "精力、体力", "location": "金星丘横线", "good": "少而浅，主精力充沛", "bad": "多而深，主精力耗损"},
    "指节纹": {"aspect": "智慧、才能", "location": "手指关节横纹", "good": "清晰完整，主智慧过人", "bad": "断裂模糊，主才能平庸"},
    "指节竖纹": {"aspect": "专业、专注", "location": "手指背面竖纹", "good": "清晰，主专业精通", "bad": "模糊，主缺乏专注"},
}

# 九大丘
JIU_QIU_INFO = {
    "金星丘": {
        "location": "大拇指根部隆起",
        "aspect": "爱情、生命力、基础运势",
        "good": "丰隆饱满，主爱情丰富，精力旺盛，基础稳固",
        "bad": "平坦低陷，主感情冷淡，精力不足",
    },
    "木星丘": {
        "location": "食指根部隆起",
        "aspect": "野心、领导力、宗教信仰",
        "good": "丰隆饱满，主有抱负，领导力强，宗教缘深",
        "bad": "平坦低陷，主缺乏雄心，随波逐流",
    },
    "土星丘": {
        "location": "中指根部隆起",
        "aspect": "智慧、谨慎、责任感",
        "good": "适度丰隆，主智慧深沉，行事谨慎，有责任感",
        "bad": "过度丰隆，主阴沉孤僻；低陷，主轻浮不稳重",
    },
    "太阳丘": {
        "location": "无名指根部隆起",
        "aspect": "名誉、财富、艺术",
        "good": "丰隆饱满，主名声远播，财富丰厚，艺术天分",
        "bad": "平坦低陷，主默默无闻，财富平庸",
    },
    "水星丘": {
        "location": "小指根部隆起",
        "aspect": "口才、商业、科学",
        "good": "丰隆饱满，主口才出众，商业头脑，科学天分",
        "bad": "平坦低陷，主口拙木讷，不善经营",
    },
    "月丘": {
        "location": "手掌外侧（小指下方）",
        "aspect": "想象、直觉、变动",
        "good": "适度丰隆，主想象力丰富，直觉敏锐，适应力强",
        "bad": "过度丰隆，主幻想多实干少；低陷，主缺乏想象力",
    },
    "火星平原": {
        "location": "手掌中央",
        "aspect": "意志、平衡、勇气",
        "good": "适度凹陷，主意志坚定，内心平衡",
        "bad": "过度凸起，主好勇斗狠；过度凹陷，主意志薄弱",
    },
    "第一火星丘": {
        "location": "金星丘上方（虎口下方）",
        "aspect": "勇气、行动、进取",
        "good": "丰隆饱满，主勇敢进取，行动力强",
        "bad": "平坦低陷，主畏缩不前，缺乏勇气",
    },
    "第二火星丘": {
        "location": "月丘上方（小指根部外侧）",
        "aspect": "忍耐、自卫、冷静",
        "good": "丰隆饱满，主忍耐力强，处变不惊",
        "bad": "平坦低陷，主缺乏耐心，容易冲动",
    },
}

# 手型
HAND_TYPE_INFO = {
    "方形手": ("半吉", "掌方指方，主务实踏实，勤劳可靠，但缺乏变通"),
    "篦形手": ("半吉", "掌方指尖如篦，主精力充沛，实用主义，善于动手"),
    "圆锥手": ("吉", "指如圆锥，主感性温柔，艺术天分，但易情绪化"),
    "哲学手": ("吉", "指节分明，主善于思考，哲学思辨，但行动力弱"),
    "精神手": ("半吉", "手指细长，主精神追求，灵性高，但脱离现实"),
    "原始手": ("凶", "掌厚指短粗，主性格粗犷，智力平庸，冲动易怒"),
}

# 指纹
FINGERPRINT_INFO = {
    "斗纹（涡纹）": ("吉", "纹路呈圆圈螺旋，主自信独立，有领导力，财运佳"),
    "箕纹": ("半吉", "纹路呈U形开口，主随和善交际，但缺乏主见"),
    "弧纹": ("半吉", "纹路呈平行弧线，主踏实勤恳，但缺乏变通"),
    "双斗纹": ("吉", "两个斗纹嵌套，主双重性格，才华出众，多才多艺"),
}

# 手相特殊纹
SPECIAL_PATTERNS_INFO = {
    "M字纹": ("吉", "智慧线与命运线交叉成M形，主大富大贵，事业有成"),
    "王字纹": ("吉", "掌中出现王字形纹路，主大贵，位高权重"),
    "十字纹": ("半吉", "掌中有十字纹，主有第六感，但易有灾"),
    "星纹": ("吉", "掌中有星形纹路，主大吉，意外之财或贵人"),
    "岛纹": ("凶", "线上出现岛形纹，主该线所主之事有重大波折"),
    "链纹": ("凶", "线上出现链锁纹，主该线所主之事多波折反复"),
    "三角纹": ("吉", "掌中有三角形纹路，主智慧超群，事业有成"),
    "方格纹": ("半吉", "线上出现方格纹，主该线所主之事受保护，但也主束缚"),
    "网格纹": ("凶", "掌中出现网格纹，主破财招灾，运势低迷"),
    "金花纹": ("吉", "掌中出现金花形纹路，主大富大贵，财源广进"),
}


# ============================================================
# 三、面相手相主引擎
# ============================================================

class FacePalmEngine(DivinationEngine):

    @property
    def id(self) -> str:
        return "face_palm"

    @property
    def name(self) -> str:
        return "面相手相"

    @property
    def priority(self) -> str:
        return "P2"

    def get_input_schema(self) -> dict:
        return {
            "fields": [
                {"name": "type", "type": "enum", "required": True,
                 "options": ["face", "palm", "both"], "label": "分析类型",
                 "options_labels": {"face": "面相", "palm": "手相", "both": "面相+手相"},
                 "description": "面相/手相/综合"},
                {"name": "image", "type": "image", "required": False,
                 "label": "上传图片",
                 "description": "上传面相或手相照片，用于查看记录"},
            ]
        }

    # ============================================================
    # cast() 排盘
    # ============================================================

    def cast(self, input_data: EngineInput) -> EngineResult:
        data = input_data.data
        analysis_type = data.get("type", "face")
        gender = data.get("gender", "")
        age = data.get("age", 0)
        qt = (data.get("question_type") or input_data.question_type or "").strip()

        raw: _Dict = {
            "type": analysis_type,
            "gender": gender,
            "age": age,
            "question_type": qt,
        }

        face_result = None
        palm_result = None

        if analysis_type in ("face", "both"):
            face_result = self._analyze_face(data)
            raw["face"] = face_result

        if analysis_type in ("palm", "both"):
            palm_result = self._analyze_palm(data)
            raw["palm"] = palm_result

        # 综合评分
        if analysis_type == "both" and face_result and palm_result:
            raw["composite"] = self._composite_score(face_result, palm_result)
        elif face_result:
            raw["composite"] = face_result.get("score", {})
        elif palm_result:
            raw["composite"] = palm_result.get("score", {})

        return EngineResult(
            engine_id=self.id,
            raw_data=raw,
            chart_data={
                "type": "face_palm_chart",
                "analysis_type": analysis_type,
                "face": face_result,
                "palm": palm_result,
            },
        )

    # ============================================================
    # 面相分析
    # ============================================================

    def _analyze_face(self, data: dict) -> dict:
        """面相分析：三停/五官/十二宫/气色/五岳/面相格局"""
        santing_in = data.get("santing", {})
        wuguan_in = data.get("wuguan", {})
        gong_in = data.get("shier_gong", {})
        qise_in = data.get("qise", "")
        geju_in = data.get("face_geju", "")

        # 三停分析
        santing_result = self._analyze_santing(santing_in)

        # 五官分析
        wuguan_result = self._analyze_wuguan(wuguan_in)

        # 十二宫分析
        gong_result = self._analyze_gong(gong_in)

        # 气色
        qise_result = self._analyze_qise(qise_in)

        # 面型格局
        geju_result = self._analyze_face_geju(geju_in)

        # 五岳四渎
        wuyue_in = data.get("wuyue", {})
        sidu_in = data.get("sidu", {})
        wuyue_result = self._analyze_wuyue(wuyue_in)
        sidu_result = self._analyze_sidu(sidu_in)

        # 面相评分
        score = self._face_score(santing_result, wuguan_result, gong_result,
                                  qise_result, geju_result)

        return {
            "santing": santing_result,
            "wuguan": wuguan_result,
            "shier_gong": gong_result,
            "qise": qise_result,
            "geju": geju_result,
            "wuyue": wuyue_result,
            "sidu": sidu_result,
            "score": score,
        }

    def _analyze_santing(self, santing_in: dict) -> _List[dict]:
        """三停分析"""
        results = []
        for name in ["上停", "中停", "下停"]:
            info = SANTING_INFO[name]
            status = santing_in.get(name, "balanced")
            if status == "good":
                jx = "吉"
                desc = info["good"]
                pts = 10
            elif status == "bad":
                jx = "凶"
                desc = info["bad"]
                pts = 3
            else:
                jx = "中"
                desc = f"{name}比例匀称，{info['aspect']}平稳"
                pts = 7
            results.append({
                "name": name,
                "age_range": info["age_range"],
                "aspect": info["aspect"],
                "status": status,
                "jixiong": jx,
                "desc": desc,
                "score": pts,
            })
        return results

    def _analyze_wuguan(self, wuguan_in: dict) -> _Dict[str, dict]:
        """五官分析"""
        results = {}
        for organ in ["眉", "眼", "鼻", "口", "耳"]:
            info = WUGUAN_INFO[organ]
            type_name = wuguan_in.get(organ, "")
            if type_name and type_name in info["types"]:
                jx, desc = info["types"][type_name]
                pts = {"吉": 10, "半吉": 6, "凶": 3}.get(jx, 5)
            elif type_name == "good":
                jx = "吉"
                desc = info["good"]
                pts = 10
            elif type_name == "bad":
                jx = "凶"
                desc = info["bad"]
                pts = 3
            else:
                jx = "中"
                desc = f"{organ}形端正，{info['aspect']}平稳"
                pts = 6
            results[organ] = {
                "aspect": info["aspect"],
                "type": type_name if type_name else "未指定",
                "jixiong": jx,
                "desc": desc,
                "score": pts,
            }
        return results

    def _analyze_gong(self, gong_in: dict) -> _Dict[str, dict]:
        """十二宫分析"""
        results = {}
        for gong_name, info in SHIER_GONG_INFO.items():
            status = gong_in.get(gong_name, "")
            if status == "good":
                jx = "吉"
                desc = info["good"]
                pts = 8
            elif status == "bad":
                jx = "凶"
                desc = info["bad"]
                pts = 2
            else:
                jx = "中"
                desc = f"{gong_name}位置正常，{info['aspect']}平稳"
                pts = 5
            results[gong_name] = {
                "location": info["location"],
                "aspect": info["aspect"],
                "status": status if status else "未指定",
                "jixiong": jx,
                "desc": desc,
                "score": pts,
            }
        return results

    def _analyze_qise(self, qise_in: str) -> dict:
        """气色分析"""
        if not qise_in or qise_in not in QISE_INFO:
            return {
                "color": qise_in or "未指定",
                "jixiong": "中",
                "desc": "气色未指定，无法判断",
                "score": 5,
            }
        jx, desc = QISE_INFO[qise_in]
        pts = {"吉": 8, "半吉": 5, "凶": 2}.get(jx, 5)
        return {
            "color": qise_in,
            "jixiong": jx,
            "desc": desc,
            "score": pts,
        }

    def _analyze_face_geju(self, geju_in: str) -> dict:
        """面型格局"""
        if not geju_in or geju_in not in FACE_GEJU_INFO:
            return {
                "name": geju_in or "未指定",
                "jixiong": "中",
                "desc": "面型未指定，无法判断",
                "score": 5,
            }
        jx, desc = FACE_GEJU_INFO[geju_in]
        pts = {"吉": 8, "半吉": 5, "凶": 2}.get(jx, 5)
        return {
            "name": geju_in,
            "jixiong": jx,
            "desc": desc,
            "score": pts,
        }

    def _analyze_wuyue(self, wuyue_in: dict) -> dict:
        """五岳分析"""
        results = {}
        for name, info in WUYUE_INFO.items():
            status = wuyue_in.get(name, "")
            if status == "good":
                desc = f"{info['location']}：{info['good']}，{info['aspect']}佳"
                pts = 5
            elif status == "bad":
                desc = f"{info['location']}：{info['bad']}，{info['aspect']}差"
                pts = 2
            else:
                desc = f"{info['location']}：{info['aspect']}平稳"
                pts = 3
            results[name] = {"location": info["location"], "aspect": info["aspect"],
                             "desc": desc, "score": pts}
        return results

    def _analyze_sidu(self, sidu_in: dict) -> dict:
        """四渎分析"""
        results = {}
        for name, info in SIDU_INFO.items():
            status = sidu_in.get(name, "")
            if status == "good":
                desc = f"{info['good']}，{info['aspect']}佳"
                pts = 5
            elif status == "bad":
                desc = f"{info['bad']}，{info['aspect']}差"
                pts = 2
            else:
                desc = f"{info['aspect']}平稳"
                pts = 3
            results[name] = {"aspect": info["aspect"], "desc": desc, "score": pts}
        return results

    def _face_score(self, santing, wuguan, gong, qise, geju) -> dict:
        """面相综合评分：三停20 + 五官30 + 十二宫25 + 气色15 + 格局10 = 100"""
        santing_score = sum(s["score"] for s in santing)  # 0-30
        santing_score = int(santing_score / 30 * 20)

        wuguan_score = sum(w["score"] for w in wuguan.values())  # 0-50
        wuguan_score = int(wuguan_score / 50 * 30)

        gong_score = sum(g["score"] for g in gong.values())  # 0-96
        gong_score = int(gong_score / 96 * 25)

        qise_score = qise.get("score", 5)
        qise_score = int(qise_score / 8 * 15)

        geju_score = geju.get("score", 5)
        geju_score = int(geju_score / 8 * 10)

        total = santing_score + wuguan_score + gong_score + qise_score + geju_score
        total = min(100, total)

        level, comment = self._score_to_level(total, "面相")

        return {
            "score": total,
            "level": level,
            "comment": comment,
            "breakdown": {
                "三停": santing_score,
                "五官": wuguan_score,
                "十二宫": gong_score,
                "气色": qise_score,
                "格局": geju_score,
            },
        }

    # ============================================================
    # 手相分析
    # ============================================================

    def _analyze_palm(self, data: dict) -> dict:
        """手相分析"""
        main_in = data.get("main_lines", {})
        fate_in = data.get("fate_line", "")
        aux_in = data.get("aux_lines", {})
        qiu_in = data.get("jiu_qiu", {})
        hand_type_in = data.get("hand_type", "")
        fp_in = data.get("fingerprint", "")
        patterns_in = data.get("special_patterns", [])

        main_result = self._analyze_main_lines(main_in)
        fate_result = self._analyze_fate_line(fate_in)
        aux_result = self._analyze_aux_lines(aux_in)
        qiu_result = self._analyze_qiu(qiu_in)
        hand_result = self._analyze_hand_type(hand_type_in)
        fp_result = self._analyze_fingerprint(fp_in)
        patterns_result = self._analyze_patterns(patterns_in)

        score = self._palm_score(main_result, fate_result, aux_result,
                                  qiu_result, hand_result, patterns_result)

        return {
            "main_lines": main_result,
            "fate_line": fate_result,
            "aux_lines": aux_result,
            "jiu_qiu": qiu_result,
            "hand_type": hand_result,
            "fingerprint": fp_result,
            "special_patterns": patterns_result,
            "score": score,
        }

    def _analyze_main_lines(self, main_in: dict) -> _Dict[str, dict]:
        """三大主线分析"""
        results = {}
        for line_name in ["生命线", "智慧线", "感情线"]:
            info = MAIN_LINES_INFO[line_name]
            status = main_in.get(line_name, "")
            has_break = main_in.get(f"{line_name}_break", False)

            if status == "good":
                jx = "吉"
                desc = info["good"]
                pts = 12
            elif status == "bad":
                jx = "凶"
                desc = info["bad"]
                pts = 3
            else:
                jx = "中"
                desc = f"{line_name}清晰度一般，{info['aspect']}平稳"
                pts = 8

            if has_break:
                desc += f"。注意：{info['break_meaning']}"
                pts = max(1, pts - 5)
                if jx == "吉":
                    jx = "半吉"

            results[line_name] = {
                "aspect": info["aspect"],
                "location": info["location"],
                "status": status if status else "未指定",
                "jixiong": jx,
                "desc": desc,
                "has_break": has_break,
                "score": pts,
            }
        return results

    def _analyze_fate_line(self, fate_in: str) -> dict:
        """命运线分析"""
        info = FATE_LINE_INFO
        if fate_in == "good":
            jx = "吉"
            desc = info["good"]
            pts = 8
        elif fate_in == "bad":
            jx = "凶"
            desc = info["bad"]
            pts = 2
        elif fate_in == "none":
            jx = "中"
            desc = "命运线不明显，主人生靠自己奋斗，不受命运束缚"
            pts = 5
        else:
            jx = "中"
            desc = "命运线未指定"
            pts = 5
        return {
            "aspect": info["aspect"],
            "location": info["location"],
            "status": fate_in or "未指定",
            "jixiong": jx,
            "desc": desc,
            "score": pts,
        }

    def _analyze_aux_lines(self, aux_in: dict) -> _Dict[str, dict]:
        """辅助线分析"""
        results = {}
        for line_name, info in AUX_LINES_INFO.items():
            status = aux_in.get(line_name, "")
            if status == "good":
                jx = "吉"
                desc = info["good"]
                pts = 4
            elif status == "bad":
                jx = "凶"
                desc = info["bad"]
                pts = 1
            else:
                continue  # 只输出指定了的辅助线
            results[line_name] = {
                "aspect": info["aspect"],
                "location": info["location"],
                "status": status,
                "jixiong": jx,
                "desc": desc,
                "score": pts,
            }
        return results

    def _analyze_qiu(self, qiu_in: dict) -> _Dict[str, dict]:
        """九大丘分析"""
        results = {}
        for name, info in JIU_QIU_INFO.items():
            status = qiu_in.get(name, "")
            if status == "good":
                jx = "吉"
                desc = info["good"]
                pts = 5
            elif status == "bad":
                jx = "凶"
                desc = info["bad"]
                pts = 2
            elif status == "flat":
                jx = "中"
                desc = info["bad"].replace("平坦低陷", "平坦")
                pts = 3
            else:
                continue
            results[name] = {
                "location": info["location"],
                "aspect": info["aspect"],
                "status": status,
                "jixiong": jx,
                "desc": desc,
                "score": pts,
            }
        return results

    def _analyze_hand_type(self, hand_type_in: str) -> dict:
        """手型分析"""
        if not hand_type_in or hand_type_in not in HAND_TYPE_INFO:
            return {"name": hand_type_in or "未指定", "jixiong": "中",
                    "desc": "手型未指定", "score": 5}
        jx, desc = HAND_TYPE_INFO[hand_type_in]
        pts = {"吉": 8, "半吉": 5, "凶": 2}.get(jx, 5)
        return {"name": hand_type_in, "jixiong": jx, "desc": desc, "score": pts}

    def _analyze_fingerprint(self, fp_in: str) -> dict:
        """指纹分析"""
        if not fp_in or fp_in not in FINGERPRINT_INFO:
            return {"name": fp_in or "未指定", "jixiong": "中",
                    "desc": "指纹未指定", "score": 5}
        jx, desc = FINGERPRINT_INFO[fp_in]
        pts = {"吉": 7, "半吉": 5, "凶": 3}.get(jx, 5)
        return {"name": fp_in, "jixiong": jx, "desc": desc, "score": pts}

    def _analyze_patterns(self, patterns_in: list) -> _List[dict]:
        """特殊纹分析"""
        results = []
        for p in patterns_in:
            if p in SPECIAL_PATTERNS_INFO:
                jx, desc = SPECIAL_PATTERNS_INFO[p]
                pts = {"吉": 6, "半吉": 4, "凶": 1}.get(jx, 3)
                results.append({
                    "name": p,
                    "jixiong": jx,
                    "desc": desc,
                    "score": pts,
                })
        return results

    def _palm_score(self, main, fate, aux, qiu, hand, patterns) -> dict:
        """手相综合评分：三大主线35 + 命运线10 + 辅助线15 + 九大丘20 + 手型10 + 特殊纹10 = 100"""
        main_score = sum(m["score"] for m in main.values())  # 0-36
        main_score = int(main_score / 36 * 35)

        fate_score = fate.get("score", 5)
        fate_score = int(fate_score / 8 * 10)

        if aux:
            aux_score = sum(a["score"] for a in aux.values())
            max_aux = len(aux) * 4
            aux_score = int(aux_score / max(max_aux, 1) * 15) if max_aux > 0 else 8
        else:
            aux_score = 8

        if qiu:
            qiu_score = sum(q["score"] for q in qiu.values())
            max_qiu = len(qiu) * 5
            qiu_score = int(qiu_score / max(max_qiu, 1) * 20) if max_qiu > 0 else 10
        else:
            qiu_score = 10

        hand_score = hand.get("score", 5)
        hand_score = int(hand_score / 8 * 10)

        if patterns:
            pat_score = sum(p["score"] for p in patterns)
            max_pat = len(patterns) * 6
            pat_score = int(pat_score / max(max_pat, 1) * 10) if max_pat > 0 else 5
        else:
            pat_score = 5

        total = main_score + fate_score + aux_score + qiu_score + hand_score + pat_score
        total = min(100, total)

        level, comment = self._score_to_level(total, "手相")

        return {
            "score": total,
            "level": level,
            "comment": comment,
            "breakdown": {
                "三大主线": main_score,
                "命运线": fate_score,
                "辅助线": aux_score,
                "九大丘": qiu_score,
                "手型": hand_score,
                "特殊纹": pat_score,
            },
        }

    # ============================================================
    # 综合评分
    # ============================================================

    def _composite_score(self, face: dict, palm: dict) -> dict:
        """面相+手相综合评分 = 面相50% + 手相50%"""
        face_score = face.get("score", {}).get("score", 50)
        palm_score = palm.get("score", {}).get("score", 50)
        total = int(face_score * 0.5 + palm_score * 0.5)

        level, comment = self._score_to_level(total, "面相手相综合")
        return {
            "score": total,
            "level": level,
            "comment": comment,
            "face_score": face_score,
            "palm_score": palm_score,
        }

    def _score_to_level(self, score: int, prefix: str) -> _Tuple[str, str]:
        """评分→等级"""
        if score >= 80:
            return "大吉", f"{prefix}上佳，格局高远，福相天成，宜积极把握机遇。"
        elif score >= 65:
            return "吉", f"{prefix}偏吉，整体优良，虽有微瑕但无碍，顺势而为可成。"
        elif score >= 50:
            return "中吉", f"{prefix}中等，吉凶参半，需扬长避短，后天努力可补先天之不足。"
        elif score >= 35:
            return "中平", f"{prefix}平平，特征一般，宜稳扎稳打，不宜冒进。"
        else:
            return "偏凶", f"{prefix}偏低，特征多有不吉，宜谨慎行事，修身积德以改运。"

    # ============================================================
    # analyze() 三端分析
    # ============================================================

    def analyze(self, result: EngineResult) -> Analysis:
        d = result.raw_data
        atype = d.get("type", "face")
        qt = d.get("question_type", "")

        # --- professional ---
        prof: _List[str] = []
        prof.append(f"【分析类型】{atype}")
        if d.get("gender"):
            prof.append(f"【性别】{d['gender']}")
        if d.get("age"):
            prof.append(f"【年龄】{d['age']}")

        face = d.get("face")
        if face:
            prof.append(self._format_face_prof(face))

        palm = d.get("palm")
        if palm:
            prof.append(self._format_palm_prof(palm))

        comp = d.get("composite", {})
        prof.append(f"\n【综合评分】{comp.get('score', '—')}/100 【{comp.get('level', '')}】")
        prof.append(f"  {comp.get('comment', '')}")

        professional = "\n".join(prof)

        # --- popular ---
        pop: _List[str] = []
        pop.append(f"【总体判断】综合评分：{comp.get('score', '—')}/100 【{comp.get('level', '')}】")
        pop.append(f"  {comp.get('comment', '')}")

        if face:
            pop.append(self._format_face_pop(face, qt))
        if palm:
            pop.append(self._format_palm_pop(palm, qt))

        # 问事方向
        if qt:
            pop.append(self._question_advice(face, palm, qt))

        popular = "\n".join(pop)

        # --- educational ---
        edu: _List[str] = []
        edu.append(
            "【面相基础 · 教学】\n"
            "  面相学以「相由心生」为核心理念，通过观察面部特征推断命运性格。\n"
            "  · 三停：上停(额15-30岁早年运)、中停(鼻31-50岁中年运)、下停(颌51+晚年运)\n"
            "  · 五官：眉为保寿官、眼为监察官、鼻为审辨官、口为出纳官、耳为采听官\n"
            "  · 十二宫：命宫(印堂)、财帛宫(鼻)、夫妻宫(眼尾)、官禄宫(额头)等\n"
            "  · 五岳：南岳(额)、北岳(下巴)、中岳(鼻)、东岳(左颧)、西岳(右颧)\n"
            "  · 气色：黄润主吉、紫主贵、青主忧、赤主灾、白主丧、黑主凶"
        )
        edu.append(
            "【手相基础 · 教学】\n"
            "  手相学通过观察手掌纹路、丘位、手指形状推断命运性格。\n"
            "  · 三大主线：生命线(健康寿命)、智慧线(思维才能)、感情线(感情婚姻)\n"
            "  · 命运线(事业线)：从手腕直伸中指，主事业与人生走向\n"
            "  · 辅助线：婚姻线、太阳线(名气)、财运线、健康线等14条\n"
            "  · 九大丘：金星丘(爱情)、木星丘(野心)、太阳丘(名声)等\n"
            "  · 手型：方形手(务实)、圆锥手(感性)、哲学手(思辨)等\n"
            "  · 特殊纹：M字纹(大富)、星纹(吉)、岛纹(凶)等"
        )
        edu.append(
            "【相理原则 · 教学】\n"
            "  1. 相不独论：不可凭单一特征断吉凶，需综合三停五官十二宫气色\n"
            "  2. 形神兼备：形(骨骼轮廓)为体，神(眼神气色)为用，形好不如神好\n"
            "  3. 内外相应：面相手相互参，面相手相一致者应验度高\n"
            "  4. 后天可改：相由心生，修身行善可改面相，此为相学精髓\n"
            "  5. 流年运气：面部各部位对应不同年龄，逐年推移推断吉凶"
        )
        edu.append(
            "【十二宫详解 · 教学】\n"
            "  命宫(印堂)主整体运势 | 财帛宫(鼻)主财运 | 官禄宫(额头)主事业\n"
            "  夫妻宫(眼尾)主婚姻 | 子女宫(泪堂)主子女 | 疾厄宫(山根)主健康\n"
            "  兄弟宫(眉)主人际 | 父母宫(日月角)主父母 | 田宅宫(上眼睑)主房产\n"
            "  迁移宫(天仓)主出行 | 奴仆宫(地阁)主下属 | 福德宫主福气"
        )
        educational = "\n".join(edu)

        details = dict(d)

        return Analysis(
            engine_id=self.id,
            professional=professional,
            popular=popular,
            educational=educational,
            details=details,
        )

    def _format_face_prof(self, face: dict) -> str:
        """格式化面相专业层"""
        lines = ["\n【面相分析】"]

        # 三停
        lines.append("  ── 三停 ──")
        for s in face.get("santing", []):
            lines.append(f"  {s['name']}({s['age_range']})：{s['jixiong']} — {s['desc']}")

        # 五官
        lines.append("  ── 五官 ──")
        for organ, info in face.get("wuguan", {}).items():
            lines.append(f"  {organ}({info['aspect']})：{info['type']}【{info['jixiong']}】 — {info['desc']}")

        # 十二宫
        lines.append("  ── 十二宫 ──")
        for gong, info in face.get("shier_gong", {}).items():
            lines.append(f"  {gong}({info['location']})：{info['jixiong']} — {info['desc']}")

        # 气色
        qs = face.get("qise", {})
        lines.append(f"  ── 气色 ──\n  {qs.get('color', '')}【{qs.get('jixiong', '')}】 — {qs.get('desc', '')}")

        # 格局
        gj = face.get("geju", {})
        lines.append(f"  ── 面型格局 ──\n  {gj.get('name', '')}【{gj.get('jixiong', '')}】 — {gj.get('desc', '')}")

        # 评分
        sc = face.get("score", {})
        lines.append(f"  ── 面相评分 ──\n  {sc.get('score', '—')}/100 【{sc.get('level', '')}】")
        bd = sc.get("breakdown", {})
        if bd:
            lines.append(f"  明细：三停{bd.get('三停', 0)} + 五官{bd.get('五官', 0)} + "
                         f"十二宫{bd.get('十二宫', 0)} + 气色{bd.get('气色', 0)} + 格局{bd.get('格局', 0)}")

        return "\n".join(lines)

    def _format_palm_prof(self, palm: dict) -> str:
        """格式化手相专业层"""
        lines = ["\n【手相分析】"]

        # 三大主线
        lines.append("  ── 三大主线 ──")
        for name, info in palm.get("main_lines", {}).items():
            brk = " ⚠断裂" if info.get("has_break") else ""
            lines.append(f"  {name}({info['aspect']})：{info['status']}【{info['jixiong']}】{brk} — {info['desc']}")

        # 命运线
        fl = palm.get("fate_line", {})
        lines.append(f"  ── 命运线 ──\n  {fl.get('status', '')}【{fl.get('jixiong', '')}】 — {fl.get('desc', '')}")

        # 辅助线
        aux = palm.get("aux_lines", {})
        if aux:
            lines.append("  ── 辅助线 ──")
            for name, info in aux.items():
                lines.append(f"  {name}({info['aspect']})：{info['jixiong']} — {info['desc']}")

        # 九大丘
        qiu = palm.get("jiu_qiu", {})
        if qiu:
            lines.append("  ── 九大丘 ──")
            for name, info in qiu.items():
                lines.append(f"  {name}({info['aspect']})：{info['jixiong']} — {info['desc']}")

        # 手型
        ht = palm.get("hand_type", {})
        lines.append(f"  ── 手型 ──\n  {ht.get('name', '')}【{ht.get('jixiong', '')}】 — {ht.get('desc', '')}")

        # 指纹
        fp = palm.get("fingerprint", {})
        lines.append(f"  ── 指纹 ──\n  {fp.get('name', '')}【{fp.get('jixiong', '')}】 — {fp.get('desc', '')}")

        # 特殊纹
        patterns = palm.get("special_patterns", [])
        if patterns:
            lines.append("  ── 特殊纹 ──")
            for p in patterns:
                lines.append(f"  {p['name']}【{p['jixiong']}】 — {p['desc']}")

        # 评分
        sc = palm.get("score", {})
        lines.append(f"  ── 手相评分 ──\n  {sc.get('score', '—')}/100 【{sc.get('level', '')}】")
        bd = sc.get("breakdown", {})
        if bd:
            lines.append(f"  明细：主线{bd.get('三大主线', 0)} + 命运线{bd.get('命运线', 0)} + "
                         f"辅助线{bd.get('辅助线', 0)} + 九大丘{bd.get('九大丘', 0)} + "
                         f"手型{bd.get('手型', 0)} + 特殊纹{bd.get('特殊纹', 0)}")

        return "\n".join(lines)

    def _format_face_pop(self, face: dict, qt: str) -> str:
        """格式化面相通俗层"""
        lines = ["\n【面相解读】"]
        sc = face.get("score", {})
        lines.append(f"  面相评分：{sc.get('score', '—')}/100 【{sc.get('level', '')}】")

        # 三停运势
        lines.append("  ── 运势阶段 ──")
        for s in face.get("santing", []):
            phase = {"上停": "早年", "中停": "中年", "下停": "晚年"}.get(s["name"], "")
            emoji_jx = "好" if s["jixiong"] == "吉" else "差" if s["jixiong"] == "凶" else "平"
            lines.append(f"  {phase}({s['age_range']})：{emoji_jx} — {s['desc']}")

        # 重点宫位
        lines.append("  ── 重点宫位 ──")
        gong = face.get("shier_gong", {})
        for key_gong in ["命宫", "财帛宫", "夫妻宫", "官禄宫"]:
            if key_gong in gong:
                g = gong[key_gong]
                lines.append(f"  {key_gong}({g['aspect']})：{g['jixiong']} — {g['desc']}")

        return "\n".join(lines)

    def _format_palm_pop(self, palm: dict, qt: str) -> str:
        """格式化手相通俗层"""
        lines = ["\n【手相解读】"]
        sc = palm.get("score", {})
        lines.append(f"  手相评分：{sc.get('score', '—')}/100 【{sc.get('level', '')}】")

        # 三大主线
        lines.append("  ── 三大主线 ──")
        for name, info in palm.get("main_lines", {}).items():
            jx_text = "吉利" if info["jixiong"] == "吉" else "需注意" if info["jixiong"] == "凶" else "平稳"
            lines.append(f"  {name}({info['aspect']})：{jx_text}")
            lines.append(f"    {info['desc']}")

        # 特殊纹提示
        patterns = palm.get("special_patterns", [])
        if patterns:
            lines.append("  ── 特殊纹 ──")
            for p in patterns:
                lines.append(f"  {p['name']}【{p['jixiong']}】：{p['desc']}")

        return "\n".join(lines)

    def _question_advice(self, face: _Optional[dict], palm: _Optional[dict], qt: str) -> str:
        """问事方向建议"""
        lines = [f"\n【{qt}分析】"]

        if "财" in qt:
            lines.append("  面相看财帛宫(鼻)与天仓(迁移宫)，手相看财运线与太阳丘。")
            if face:
                nose = face.get("wuguan", {}).get("鼻", {})
                lines.append(f"  · 鼻(财帛宫)：{nose.get('jixiong', '')} — {nose.get('desc', '')}")
            if palm:
                aux = palm.get("aux_lines", {})
                if "财运线" in aux:
                    pl = aux["财运线"]
                    lines.append(f"  · 财运线：{pl['jixiong']} — {pl['desc']}")
                if "太阳丘" in palm.get("jiu_qiu", {}):
                    sq = palm["jiu_qiu"]["太阳丘"]
                    lines.append(f"  · 太阳丘：{sq['jixiong']} — {sq['desc']}")
            lines.append("  建议：鼻丰隆+财运线清晰+太阳丘饱满则财源广进，反之需谨慎理财。")

        elif "婚" in qt or "感" in qt:
            lines.append("  面相看夫妻宫(眼尾)与子女宫(泪堂)，手相看感情线与婚姻线。")
            if face:
                gong = face.get("shier_gong", {})
                if "夫妻宫" in gong:
                    lines.append(f"  · 夫妻宫：{gong['夫妻宫']['jixiong']} — {gong['夫妻宫']['desc']}")
            if palm:
                ml = palm.get("main_lines", {}).get("感情线", {})
                lines.append(f"  · 感情线：{ml.get('jixiong', '')} — {ml.get('desc', '')}")
                aux = palm.get("aux_lines", {})
                if "婚姻线" in aux:
                    lines.append(f"  · 婚姻线：{aux['婚姻线']['jixiong']} — {aux['婚姻线']['desc']}")
            lines.append("  建议：夫妻宫丰润+感情线清晰+婚姻线端正则婚姻美满，反之需耐心经营。")

        elif "事" in qt or "业" in qt or "官" in qt:
            lines.append("  面相看官禄宫(额头)与鼻梁，手相看命运线与木星丘。")
            if face:
                gong = face.get("shier_gong", {})
                if "官禄宫" in gong:
                    lines.append(f"  · 官禄宫：{gong['官禄宫']['jixiong']} — {gong['官禄宫']['desc']}")
            if palm:
                fl = palm.get("fate_line", {})
                lines.append(f"  · 命运线：{fl.get('jixiong', '')} — {fl.get('desc', '')}")
            lines.append("  建议：官禄宫高隆+命运线深长则事业有成，反之需脚踏实地积累。")

        elif "健" in qt or "病" in qt:
            lines.append("  面相看疾厄宫(山根)与气色，手相看生命线与健康线。")
            if face:
                gong = face.get("shier_gong", {})
                if "疾厄宫" in gong:
                    lines.append(f"  · 疾厄宫：{gong['疾厄宫']['jixiong']} — {gong['疾厄宫']['desc']}")
                qs = face.get("qise", {})
                lines.append(f"  · 气色：{qs.get('color', '')} — {qs.get('desc', '')}")
            if palm:
                ml = palm.get("main_lines", {}).get("生命线", {})
                lines.append(f"  · 生命线：{ml.get('jixiong', '')} — {ml.get('desc', '')}")
            lines.append("  建议：山根高隆+气色润明+生命线深长则身体健康，反之需注意养生。")

        return "\n".join(lines)

    # ============================================================
    # interpret() 权限分层
    # ============================================================

    def interpret(self, analysis: Analysis,
                  permission_level: str = "free",
                  question_type: str = "") -> Report:
        d = analysis.details or {}
        parts = [analysis.professional or ""]
        if permission_level in ("paid", "master", "admin", "super_admin"):
            if analysis.popular:
                parts.append("\n\n【通俗解读】\n" + analysis.popular)
        if permission_level in ("master", "admin", "super_admin"):
            if analysis.educational:
                parts.append("\n\n【教学解析】\n" + analysis.educational)
        content = "\n".join(parts).strip()

        sections: _List[dict] = []
        atype = d.get("type", "face")
        comp = d.get("composite", {})
        face = d.get("face", {})
        palm = d.get("palm", {})

        # 1. 综合概览 (free)
        overview_lines = [
            f"分析类型：{atype}",
            f"综合评分：{comp.get('score', '—')}/100 【{comp.get('level', '')}】",
            f"  {comp.get('comment', '')}",
        ]
        if d.get("gender"):
            overview_lines.append(f"性别：{d['gender']}")
        if d.get("age"):
            overview_lines.append(f"年龄：{d['age']}")
        sections.append({
            "title": "综合概览",
            "permission_level": "free",
            "content": "\n".join(overview_lines),
        })

        # 2. 面相三停 (free)
        if face:
            st_lines = []
            for s in face.get("santing", []):
                st_lines.append(f"{s['name']}({s['age_range']})：{s['jixiong']} — {s['desc']}")
            sections.append({
                "title": "面相·三停",
                "permission_level": "free",
                "content": "\n".join(st_lines) or "—",
            })

        # 3. 面相五官 (free)
        if face:
            wg_lines = []
            for organ, info in face.get("wuguan", {}).items():
                wg_lines.append(f"{organ}({info['aspect']})：{info['type']}【{info['jixiong']}】 — {info['desc']}")
            sections.append({
                "title": "面相·五官",
                "permission_level": "free",
                "content": "\n".join(wg_lines) or "—",
            })

        # 4. 面相十二宫 (free)
        if face:
            gong_lines = []
            for gong, info in face.get("shier_gong", {}).items():
                gong_lines.append(f"{gong}({info['aspect']})：{info['jixiong']} — {info['desc']}")
            sections.append({
                "title": "面相·十二宫",
                "permission_level": "free",
                "content": "\n".join(gong_lines) or "—",
            })

        # 5. 面相气色格局 (paid)
        if face:
            qs = face.get("qise", {})
            gj = face.get("geju", {})
            sections.append({
                "title": "面相·气色格局",
                "permission_level": "paid",
                "content": (
                    f"气色：{qs.get('color', '')}【{qs.get('jixiong', '')}】 — {qs.get('desc', '')}\n"
                    f"面型：{gj.get('name', '')}【{gj.get('jixiong', '')}】 — {gj.get('desc', '')}"
                ),
            })

        # 6. 手相三大主线 (free)
        if palm:
            ml_lines = []
            for name, info in palm.get("main_lines", {}).items():
                brk = " ⚠断裂" if info.get("has_break") else ""
                ml_lines.append(f"{name}({info['aspect']})：{info['status']}【{info['jixiong']}】{brk}")
                ml_lines.append(f"  {info['desc']}")
            sections.append({
                "title": "手相·三大主线",
                "permission_level": "free",
                "content": "\n".join(ml_lines) or "—",
            })

        # 7. 手相命运线+辅助线 (paid)
        if palm:
            aux_lines_list = []
            fl = palm.get("fate_line", {})
            aux_lines_list.append(f"命运线({fl.get('aspect', '')})：{fl.get('status', '')}【{fl.get('jixiong', '')}】")
            aux_lines_list.append(f"  {fl.get('desc', '')}")
            for name, info in palm.get("aux_lines", {}).items():
                aux_lines_list.append(f"{name}({info['aspect']})：{info['jixiong']} — {info['desc']}")
            sections.append({
                "title": "手相·命运线与辅助线",
                "permission_level": "paid",
                "content": "\n".join(aux_lines_list) or "—",
            })

        # 8. 手相九大丘 (paid)
        if palm:
            qiu_lines = []
            for name, info in palm.get("jiu_qiu", {}).items():
                qiu_lines.append(f"{name}({info['aspect']})：{info['jixiong']} — {info['desc']}")
            sections.append({
                "title": "手相·九大丘",
                "permission_level": "paid",
                "content": "\n".join(qiu_lines) or "—",
            })

        # 9. 手相手型指纹特殊纹 (paid)
        if palm:
            ht = palm.get("hand_type", {})
            fp = palm.get("fingerprint", {})
            sp_lines = [
                f"手型：{ht.get('name', '')}【{ht.get('jixiong', '')}】 — {ht.get('desc', '')}",
                f"指纹：{fp.get('name', '')}【{fp.get('jixiong', '')}】 — {fp.get('desc', '')}",
            ]
            for p in palm.get("special_patterns", []):
                sp_lines.append(f"特殊纹：{p['name']}【{p['jixiong']}】 — {p['desc']}")
            sections.append({
                "title": "手相·手型指纹特殊纹",
                "permission_level": "paid",
                "content": "\n".join(sp_lines) or "—",
            })

        # 10. 问事分析 (paid)
        qt = d.get("question_type", "") or question_type
        if qt:
            advice = self._question_advice(face if face else None, palm if palm else None, qt)
            sections.append({
                "title": f"问事分析 · {qt}",
                "permission_level": "paid",
                "content": advice,
            })

        # 11. 教学解析 (master)
        sections.append({
            "title": "面相手相·教学解析",
            "permission_level": "master",
            "content": analysis.educational or "—",
        })

        title_prefix = {"face": "面相", "palm": "手相", "both": "面相手相综合"}.get(atype, "面相手相")
        return Report(
            engine_id=self.id,
            title=f"{title_prefix}分析 — 评分 {comp.get('score', '—')}/100",
            content=content,
            sections=sections,
            permission_level=permission_level,
        )

    def render_chart(self, result: EngineResult) -> dict:
        d = result.raw_data
        return {
            "type": "face_palm_chart",
            "analysis_type": d.get("type", "face"),
            "face": d.get("face"),
            "palm": d.get("palm"),
            "composite": d.get("composite"),
        }
