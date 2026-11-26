"""Names and search aliases, without generated authoritative definitions."""
import ctypes
import hashlib
import os
from pathlib import Path
import re
import unicodedata

from .. import ziwei_knowledge as legacy

PATTERN_FILE = Path(__file__).resolve().parents[4] / 'services/ziwei/lib/ziwei/patterns.ts'
PALACES = '命宫 兄弟宫 夫妻宫 子女宫 财帛宫 疾厄宫 迁移宫 交友宫 官禄宫 田宅宫 福德宫 父母宫'.split()
GROUPS = {'六吉星': ['左辅','右弼','文昌','文曲','天魁','天钺'],
          '六煞星': ['擎羊','陀罗','火星','铃星','地空','地劫']}
EXTRA = {'夫妻宫':['妻宫','妻妾','妻妾宫'], '交友宫':['奴仆宫','奴仆','仆役宫'],
         '官禄宫':['事业宫'], '财帛宫':['财宫'], '子女宫':['子息','子息宫']}


def convert(text, flags):
    if os.name != 'nt':
        return legacy.normalize(text)
    fn = ctypes.windll.kernel32.LCMapStringEx
    n = fn('zh-CN', flags, text, -1, None, 0, None, None, 0)
    if not n: raise ValueError('Chinese normalization unavailable')
    result = ctypes.create_unicode_buffer(n)
    if not fn('zh-CN', flags, text, -1, result, n, None, None, 0):
        raise ValueError('Chinese normalization failed')
    return result.value


def normalize(text):
    return convert(unicodedata.normalize('NFKC', text), 0x02000000).casefold()


def entity_id(kind, name):
    return 'zwk-' + hashlib.sha256((kind+':'+name).encode()).hexdigest()[:18]


def patterns():
    names = []
    for line in PATTERN_FILE.read_text(encoding='utf8').splitlines():
        if not re.match(r'\s*name:', line) or '`' in line: continue
        for name in re.findall(r"'([^']+)'", line):
            if name not in legacy.STARS and name not in names: names.append(name)
    return names


def entities():
    kinds = [('star', legacy.STARS), ('palace', PALACES), ('chart_position', ['身宫']),
             ('sihua', ['化禄','化权','化科','化忌']), ('pattern', patterns()),
             ('brightness', ['庙','旺','得','利','平','陷','闲']), ('geometry', ['本宫','对宫','三合宫'])]
    result = []
    for kind, names in kinds:
        for name in names:
            aliases = [name, convert(name, 0x04000000), *EXTRA.get(name, [])]
            if kind == 'star': aliases += [name+'星', convert(name+'星', 0x04000000)]
            result.append(dict(entity_id=entity_id(kind,name), entity_type=kind, canonical_name=name,
                aliases=list(dict.fromkeys(aliases)), description=None,
                source_status='native_identifier_or_search_alias', verification_status='name_verified_definition_unreviewed',
                source='services/ziwei/lib/ziwei/patterns.ts' if kind == 'pattern' else 'existing_STARS_and_palace_dictionary',
                description_status='no_authoritative_definition_added',
                group_labels=(['十四主星'] if kind=='star' and name in legacy.STARS[:14] else [])+
                             [group for group,members in GROUPS.items() if kind=='star' and name in members]))
    return result


def matches(text, terms):
    normalized = normalize(text)
    return [e for e in terms if e['entity_type'] != 'brightness' and any(normalize(a) in normalized for a in e['aliases'])]
