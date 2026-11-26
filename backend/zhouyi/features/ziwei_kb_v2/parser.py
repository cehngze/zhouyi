"""Lossless block slices, with an explicit bridge to all existing line IDs."""
import hashlib
import re

from .. import ziwei_knowledge as legacy
from .sources import EDITION, PARSER


def digest(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()


def passage_id(edition,revision,start,text):
    return f'qs-v2-{digest(edition)[:8]}-{revision}-{start}-{digest(text)[:12]}'


def display(text):
    return text.replace('{{YL|嘉靖庚戌}}', '嘉靖庚戌')


def parse(raw, volume, revision):
    start = raw.index('<onlyinclude>') + len('<onlyinclude>')
    stop = raw.index('</onlyinclude>', start)
    matches = list(re.finditer(r'.*(?:\n|$)', raw[start:stop]))
    chapters, passages, stack = [], [], []
    chapter_no, current, pending, block_order = 0, None, None, 0

    def emit(a, b, kind):
        nonlocal block_order
        if a is None or not raw[a:b].strip() or current is None:
            return
        block_order += 1
        text = raw[a:b]
        passages.append(dict(passage_id=passage_id(EDITION,revision,a,text), chapter_id=current,
            edition_id=EDITION, volume_id=f'qs-vol{volume}', paragraph_order=block_order,
            original_text=text, display_text=display(text), normalized_text=legacy.normalize(display(text)),
            block_type=kind, original_sha256=digest(text), parser_version=PARSER,
            source_locator=dict(url=f'https://zh.wikisource.org/w/index.php?oldid={revision}', revision_id=revision,
                                char_start=a, char_end=b, line_start=raw.count('\n', 0, a)+1,
                                line_end=raw.count('\n', 0, b)+1),
            verification_status='source_slice_verified', legacy_paragraph_ids=[], legacy_locators=[]))

    i = 0
    while i < len(matches):
        match = matches[i]
        a, b = start + match.start(), start + match.end()
        text = raw[a:b].strip()
        heading = re.fullmatch(r'(={2,4})(.*?)\1', text)
        if heading:
            if pending is not None: emit(pending, a, 'prose'); pending = None
            chapter_no += 1
            depth = len(heading[1])
            while stack and stack[-1][0] >= depth: stack.pop()
            current = f'qs{volume}-{chapter_no}'
            chapters.append(dict(chapter_id=current, volume_id=f'qs-vol{volume}', chapter_title=heading[2].strip(),
                                 chapter_order=chapter_no, depth=depth, parent_chapter_id=stack[-1][1] if stack else None,
                                 source_locator=dict(url=f'https://zh.wikisource.org/w/index.php?oldid={revision}', char_start=a, char_end=b)))
            stack.append((depth, current)); block_order = 0; i += 1; continue
        tagged = re.match(r'<(poem|nowiki)\b[^>]*>', text, re.I)
        table = text.startswith('{|')
        annotation = bool(re.search(r'<!--|<ref\b|\{\{(?:注|note)',text,re.I))
        image = bool(re.search(r'\[\[(?:File|Image|文件|檔案):', text, re.I))
        if tagged or table or annotation or image:
            if pending is not None: emit(pending, a, 'prose'); pending = None
            kind = ('poem' if tagged[1].lower() == 'poem' else 'diagram_or_preformatted') if tagged else (
                'table' if table else ('annotation' if annotation else 'image_reference'))
            closing = '</'+tagged[1]+'>' if tagged else ('|}' if table else ('-->' if text.startswith('<!--') else '</ref>'))
            if annotation and not (tagged or table):
                if '<!--' in text:closing='-->'
                elif re.search(r'\{\{(?:注|note)',text,re.I):closing='}}'
                elif '/>' in text:closing='/>'
            if image: closing = ']]'
            j = i
            while closing not in raw[start+matches[j].start():start+matches[j].end()]:
                j += 1
                if j == len(matches):
                    raise ValueError('Unclosed structural Wikitext block')
            finish = start + matches[j].end()
            # Preserve the tags in raw text; presentation is a separate field.
            emit(a, finish, kind)
            if tagged:
                item = passages[-1]
                opening = re.match(r'\s*<[^>]+>', item['original_text'])
                inner = item['original_text'][opening.end():].rsplit(closing, 1)[0]
                item['display_text'] = display(inner)
                item['normalized_text'] = legacy.normalize(item['display_text'])
                if re.search(r'<!--|<ref\b|\{\{(?:注|note)',inner,re.I):item['block_type']='annotated_poem_or_preformatted'
            i = j+1; continue
        if not text:
            if pending is not None: emit(pending, a, 'prose'); pending = None
        elif pending is None:
            pending = a
        i += 1
    if pending is not None: emit(pending, stop, 'prose')
    for index,p in enumerate(passages):
        if p['block_type']!='prose':continue
        text=p['display_text'].strip()
        follows_structural=index+1<len(passages) and passages[index+1]['chapter_id']==p['chapter_id'] and passages[index+1]['block_type'] in ('poem','diagram_or_preformatted')
        if ('\n' not in text and len(text)<=16 and re.search(r'(?:曰|云|訣：|诀：)$',text)) or (
                follows_structural and '\n' not in text and len(text)<=12 and not re.search('[。！？；，]',text)):
            p['block_type']='lead_in'
    old = list(legacy.parse_volume(raw, volume, revision))
    unmatched = []
    cursor = {}
    for item in old:
        last_order,last_end=cursor.get(item['chapter_id'],(0,0))
        needle=item['original_text']
        chosen=None
        for p in passages:
            if p['chapter_id']!=item['chapter_id'] or p['paragraph_order']<last_order:continue
            pattern=re.compile(r'(?m)^[^\S\n]*'+re.escape(needle)+r'[^\S\n]*$')
            match=pattern.search(p['display_text'],last_end if p['paragraph_order']==last_order else 0)
            if match:
                chosen=p
                chosen['legacy_paragraph_ids'].append(item['paragraph_id'])
                chosen['legacy_locators'].append(dict(paragraph_id=item['paragraph_id'],display_char_start=match.start(),
                    display_char_end=match.end(),original_line_sha256=digest(needle),mapping_method='sequential_whole_line_in_fixed_chapter'))
                cursor[item['chapter_id']]=(p['paragraph_order'],match.end())
                break
        if chosen is None:unmatched.append(item['paragraph_id'])
    return chapters, passages, old, unmatched
