"""Extract translation units from the original PDF.

Output: units.json  — list of units with page, kind, bbox, line rects, style, and
inline-tagged source text (<b>, <i>, <a href>, <code>, <sup>).
"""
import json, re, sys, html
import pymupdf

SRC = sys.argv[2]
OUT = sys.argv[1] if len(sys.argv) > 1 else 'units.json'

doc = pymupdf.open(SRC)

MARKERS = {'●', '○', '■', '◦', '▪', '•', '-', '–'}
NUM_MARK = re.compile(r'^(\(?\d{1,2}[.)]|\(?[a-z][.)]|\(?[ivx]{1,4}[.)])$')
SEC_RE = re.compile(r'^(\d+(?:\.\d+)*)\s+\S')
CAP_RE = re.compile(r'^\[(Figure|Table)\s')


def is_ws(t):
    return t.replace('​', '').strip() == ''


def span_kind(s):
    f = s['font']
    return {
        'bold': 'Bold' in f or (s['flags'] & 16 and 'Poppins' not in f),
        'italic': 'Italic' in f or bool(s['flags'] & 2),
        'mono': 'Mono' in f,
    }


def inside(r, box, tol=2):
    cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    return box[0] - tol <= cx <= box[2] + tol and box[1] - tol <= cy <= box[3] + tol


def spans_to_tagged(spans, links, body_size):
    """Convert spans to inline-tagged text."""
    out = []
    for s in spans:
        t = s['text'].replace('​', '')
        if not t:
            continue
        k = span_kind(s)
        uri = None
        for L in links:
            if inside(s['bbox'], L['from'], 1):
                uri = L.get('uri') or (f"#page-{L['page'] + 1}" if L.get('page') is not None and L['kind'] == pymupdf.LINK_GOTO else None)
                break
        sup = s['size'] < body_size * 0.75 and t.strip() != '' and s['size'] < 8
        out.append(dict(t=t, b=k['bold'], i=k['italic'], m=k['mono'], a=uri, sup=sup,
                        color=s['color']))
    # merge adjacent with same attributes
    merged = []
    for o in out:
        if merged and all(merged[-1][x] == o[x] for x in ('b', 'i', 'm', 'a', 'sup')) and (not o['m'] or merged[-1]['color'] == o['color']):
            merged[-1]['t'] += o['t']
        else:
            merged.append(dict(o))
    res = []
    for o in merged:
        t = html.escape(o['t'], quote=False)
        if is_ws(o['t']):
            res.append(t)
            continue
        # keep surrounding whitespace outside tags
        lead = t[:len(t) - len(t.lstrip())]
        trail = t[len(t.rstrip()):]
        core = t.strip()
        if o['sup']:
            core = f'<sup>{core}</sup>'
        if o['m']:
            core = f'<code>{core}</code>'
        if o['i']:
            core = f'<i>{core}</i>'
        if o['b']:
            core = f'<b>{core}</b>'
        if o['a']:
            core = f'<a href="{html.escape(o["a"])}">{core}</a>'
        res.append(lead + core + trail)
    s = ''.join(res)
    s = re.sub(r'</b>(\s*)<b>', r'\1', s)
    s = re.sub(r'</i>(\s*)<i>', r'\1', s)
    return s


def cell_align(lines, c):
    if not lines:
        return 'left'
    l = max(lines, key=lambda l: l['bbox'][2] - l['bbox'][0])['bbox']
    lg, rg = l[0] - c[0], c[2] - l[2]
    if abs(lg - rg) < 5 and lg > 8:
        return 'center'
    if rg + 4 < lg and lg > 12:
        return 'right'
    return 'left'


def dominant(spans, key):
    c = {}
    for s in spans:
        if is_ws(s['text']):
            continue
        c[s[key]] = c.get(s[key], 0) + len(s['text'])
    return max(c, key=c.get) if c else None


def join_lines(lines):
    """Join line texts (already tagged) into one paragraph string."""
    out = ''
    for t in lines:
        t = t.rstrip()
        if not out:
            out = t
        elif out.endswith('-') and not out.endswith(' -') and re.search(r'[A-Za-z]-$', out) and t[:1].islower():
            # keep hyphen (compound words are common: e.g. "human-" / "run"), Google Docs doesn't hyphenate
            out = out + t
        else:
            out = out + ' ' + t.lstrip()
    out = re.sub(r'</b> <b>', ' ', out)
    out = re.sub(r'</i> <i>', ' ', out)
    return out.strip()


import os
TOC_PAGES = set(json.loads(os.environ["TOC_PAGES"])) if os.environ.get("TOC_PAGES") else set(range(5, 11))
units = []
uid = 0


def new_unit(**kw):
    global uid
    uid += 1
    kw['id'] = f'u{uid:05d}'
    units.append(kw)
    return kw


for pno, page in enumerate(doc):
    P = pno + 1
    links = page.get_links()
    d = page.get_text('dict')
    imgs = [b['bbox'] for b in d['blocks'] if b['type'] == 1]
    tabs = [] if P in TOC_PAGES else page.find_tables().tables
    tab_boxes = [t.bbox for t in tabs]

    # ---- tables
    for ti, t in enumerate(tabs):
        cells = [c for c in t.cells if c]
        xs = sorted({round(c[0]) for c in cells} | {round(c[2]) for c in cells})
        ys = sorted({round(c[1]) for c in cells} | {round(c[3]) for c in cells})
        tid = f'p{P}t{ti}'
        for c in cells:
            lines, wsl = [], []
            for b in d['blocks']:
                if b['type'] != 0:
                    continue
                for l in b['lines']:
                    if inside(l['bbox'], c, 0.5):
                        if all(is_ws(s['text']) for s in l['spans']):
                            wsl.append(l)
                        else:
                            lines.append(l)
            r0, r1 = ys.index(round(c[1])), ys.index(round(c[3]))
            c0, c1 = xs.index(round(c[0])), xs.index(round(c[2]))
            allsp = [s for l in lines for s in l['spans']]
            # group lines into paragraphs within cell by vertical gaps
            paras, cur, prev = [], [], None
            for l in lines:
                if prev is not None and (l['bbox'][1] - prev['bbox'][3] > 6 or any(prev['bbox'][3] - 1 <= w['bbox'][1] and w['bbox'][3] <= l['bbox'][1] + 1 for w in wsl)):
                    paras.append(cur); cur = []
                cur.append(l); prev = l
            if cur:
                paras.append(cur)
            size = dominant(allsp, 'size') or 11
            text = '<br>'.join(join_lines([spans_to_tagged(l['spans'], links, size) for l in pl]) for pl in paras)
            new_unit(page=P, kind='cell', table=tid, row=r0, col=c0, rowspan=r1 - r0, colspan=c1 - c0,
                     bbox=list(c), lines=[list(l['bbox']) for l in lines], text=text,
                     size=size, font=dominant(allsp, 'font') or 'Lora-Regular', color=dominant(allsp, 'color') or 0,
                     align=cell_align(lines, c))

    # ---- flow lines
    flow = []
    for b in d['blocks']:
        if b['type'] != 0:
            continue
        for l in b['lines']:
            bb = l['bbox']
            if any(inside(bb, tb, 0.5) for tb in tab_boxes):
                continue
            if any(inside(bb, ib, 0) for ib in imgs):
                continue
            ws = all(is_ws(s['text']) for s in l['spans'])
            flow.append(dict(l=l, ws=ws))

    paras = []
    cur = None
    prev = None
    for f in flow:
        l = f['l']
        bb = l['bbox']
        if f['ws']:
            if cur:
                paras.append(cur); cur = None
            prev = None
            continue
        spans = [s for s in l['spans'] if not is_ws(s['text'])]
        first = spans[0]
        txt = ''.join(s['text'] for s in l['spans']).replace('​', '').strip()
        # page number
        if bb[1] > 735 and first['size'] <= 9.5 and re.fullmatch(r'\d+', txt):
            continue
        if P in TOC_PAGES and bb[0] > 500 and re.fullmatch(r'\d+', txt):
            continue
        if P in TOC_PAGES:
            if cur and cur.get('toc') and not SEC_RE.match(txt) and txt not in ('Executive Summary',) and abs(bb[1] - prev[3]) < 4:
                cur['lines'].append(l); prev = bb; continue
            if cur:
                paras.append(cur)
            cur = dict(lines=[l], heading=False, size=11, x0=bb[0], marker=None, toc=True)
            prev = bb
            continue
        is_marker = first['text'].replace('​', '').strip() in MARKERS or bool(NUM_MARK.match(first['text'].replace('​', '').strip()))
        font = first['font']
        heading = 'Poppins' in font or (('Bold' in font) and SEC_RE.match(txt) and first['size'] >= 10.5 and len(spans) <= 2)
        szc = {}
        for s_ in spans:
            if s_['size'] >= 8:
                szc[round(s_['size'])] = szc.get(round(s_['size']), 0) + len(s_['text'])
        size = max(szc, key=szc.get) if szc else first['size']
        start_new = (
            cur is None or heading or cur['heading'] or is_marker
            or (prev is not None and bb[1] - prev[3] > 4)
            or abs(size - cur['size']) > 1.1
            or CAP_RE.match(txt)
        )
        if not start_new and cur['marker'] is None and bb[0] - cur['x0'] > 10 and cur['size'] == size:
            start_new = True  # indentation change
        if start_new:
            if cur:
                paras.append(cur)
            cur = dict(lines=[l], heading=heading, size=size, x0=bb[0], marker=None)
            if is_marker:
                cur['marker'] = first['text'].replace('​', '').strip()
        else:
            cur['lines'].append(l)
        prev = bb
    if cur:
        paras.append(cur)

    for pp in paras:
        lines = pp['lines']
        allsp = [s for l in lines for s in l['spans']]
        tag_lines = []
        for li, l in enumerate(lines):
            sp = l['spans']
            if li == 0 and pp['marker'] is not None:
                # drop marker span
                k = 0
                while k < len(sp) and (is_ws(sp[k]['text']) or sp[k]['text'].replace('​', '').strip() == pp['marker']):
                    if sp[k]['text'].replace('​', '').strip() == pp['marker']:
                        k += 1
                        break
                    k += 1
                sp = sp[k:]
            tag_lines.append(spans_to_tagged(sp, links, pp['size']))
        text = join_lines(tag_lines)
        plain = re.sub(r'<[^>]+>', '', text)
        bbox = [min(l['bbox'][0] for l in lines), min(l['bbox'][1] for l in lines),
                max(l['bbox'][2] for l in lines), max(l['bbox'][3] for l in lines)]
        font = dominant(allsp, 'font') or ''
        if pp.get('toc'):
            kind = 'toc'
        elif pp['heading']:
            m = SEC_RE.match(plain)
            fsz = lines[0]['spans'][0]['size']
            if 'Poppins' in font and fsz >= 15.5:
                lvl = 1
            elif m:
                lvl = min(m.group(1).count('.') + 1, 4)
            else:
                lvl = 2 if fsz >= 13.5 else 3
            kind = f'h{lvl}'
        elif CAP_RE.match(plain):
            kind = 'caption'
        elif pp['marker'] is not None:
            kind = 'li'
        elif lines[0]['spans'] and lines[0]['spans'][0]['size'] < 8 and bbox[1] > 450 and re.match(r'^\s*<sup>\d+</sup>', text):
            kind = 'footnote'
        elif 'Mono' in font:
            kind = 'code'
        else:
            kind = 'p'
        if kind == 'footnote':
            text = re.sub(r'^\s*<sup>(\d+)</sup>\s*', r'<sup>\1</sup> ', text)
        u = new_unit(page=P, kind=kind, bbox=bbox, lines=[list(l['bbox']) for l in lines], text=text,
                     size=pp['size'], font=font, color=dominant(allsp, 'color') or 0,
                     marker=pp['marker'], indent=(lines[1]['bbox'][0] if len(lines) > 1 else None))
        # alignment: centered if left & right margins similar and narrower than column
        if len(lines) == 1 and abs(bbox[0] - (612 - bbox[2])) < 6 and bbox[0] > 100:
            u['align'] = 'center'

    # images
    for ii, ib in enumerate(imgs):
        new_unit(page=P, kind='image', bbox=list(ib), text='', idx=ii)

# ---- detect paragraphs continuing across pages
TERM = re.compile(r'[.:?!;)”"\]]\s*(</[a-z]+>)*\s*$')
by_page = {}
for u in units:
    by_page.setdefault(u['page'], []).append(u)
for P in sorted(by_page):
    flow = [u for u in by_page[P] if u['kind'] in ('p', 'li')]
    nxt = [u for u in by_page.get(P + 1, []) if u['kind'] in ('p', 'li', 'footnote', 'caption', 'h1', 'h2', 'h3', 'h4', 'code', 'image', 'cell')]
    if not flow or not nxt:
        continue
    # last body paragraph on page (excluding footnotes) located near the bottom
    last = max(flow, key=lambda u: u['bbox'][3])
    if last['bbox'][3] < 640:
        continue
    plain = re.sub(r'<[^>]+>', '', last['text'])
    first = min(nxt, key=lambda u: u['bbox'][1])
    if first['kind'] in ('p',) and first['bbox'][1] < 110 and not TERM.search(last['text']):
        first['cont_of'] = last['id']
        last['cont_to'] = first['id']
    elif first['kind'] in ('p',) and first['bbox'][1] < 110 and last['kind'] == 'li' and first['bbox'][0] > 100:
        first['cont_of'] = last['id']
        last['cont_to'] = first['id']

json.dump(units, open(OUT, 'w'), ensure_ascii=False, indent=0)
from collections import Counter
print(len(units), Counter(u['kind'] for u in units), sum(1 for u in units if u.get('cont_of')))
