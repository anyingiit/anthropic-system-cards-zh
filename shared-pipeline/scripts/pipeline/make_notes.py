"""Translator notes (notes.json) for the untranslated 2.2 body and the blocked passages, placed in the top margin above
the first unit of each untranslated run. usage: make_notes.py <key>"""
import json, sys, pymupdf
K = sys.argv[1]
W = f'/mnt/project-files/{K}-zh/work'
U = json.load(open(f'{W}/units.json')); pos = {u['id']: i for i, u in enumerate(U)}
ex = json.load(open(f'{W}/excluded.json'))
user22 = __import__('os').path.exists(f'{W}/ret22/zh_2_2.json')
doc = pymupdf.open(f'/mnt/project-files/{K}-zh/src/original.pdf')
STYLE = 'font-family:ZSans;font-size:8pt;color:#8a6d3b'
N22 = ('【译注】本节（2.2 节）译文由项目发起人另行翻译提供，经脚本格式检查后排入，未经 Claude 审校。' if user22 else
       '【译注】本节涉及化学与生物风险，会触发 Claude 的安全机制，无法翻译，保留英文原文。')
NB = ('【译注】本页部分段落涉及化学与生物风险，Claude 无法翻译，译文由项目发起人另行翻译提供，未经 Claude 审校。' if user22 else
      '【译注】本页部分段落涉及化学与生物风险，同样会触发 Claude 的安全机制，故保留英文原文。')
runs = []
if ex['excluded_2_2']:
    runs.append((min(ex['excluded_2_2'], key=pos.get), N22))
bl = sorted(ex.get('blocked', []), key=pos.get)
pages22 = {U[pos[i]]['page'] for i in ex['excluded_2_2']}
seen = set()
byid = {u['id']: u for u in U}
chain = []
for i in bl:
    chain.append(i); v = byid[i]
    while v.get('cont_to'):
        v = byid[v['cont_to']]; chain.append(v['id'])
for i in sorted(set(chain), key=pos.get):
    p = U[pos[i]]['page']
    if p in pages22 or p in seen:
        continue
    seen.add(p); runs.append((i, NB))
out = []
def occupied(page):
    rs = [pymupdf.Rect(b[:4]) for b in page.get_text('blocks')]
    rs += [pymupdf.Rect(i['bbox']) for i in page.get_image_info()]
    rs += [d['rect'] for d in page.get_drawings() if d['rect'].width < page.rect.width * 0.95]
    return [r for r in rs if r.height > 0.5]
def free_band(page, y_hi, h=15):
    """lowest free horizontal band of height h (x 72..W-72) ending at or above y_hi"""
    occ = occupied(page); W_ = page.rect.width
    y = y_hi
    while y - h >= 18:
        band = pymupdf.Rect(72, y - h, W_ - 72, y)
        hit = [r for r in occ if r.intersects(band)]
        if not hit:
            return band
        y = min(r.y0 for r in hit) - 0.5
    return None
import html as _h, re as _re
for uid, text in runs:
    u = U[pos[uid]]; p = u['page']
    page = doc[p - 1]
    band = None
    if text is N22:
        # put the note on the 2.2 heading's own line, to the right of the (short) heading text
        hs = [h for h in U[:pos[uid] + 1] if h['kind'] in ('h1', 'h2', 'h3') and _re.match(r'^2\.2\s', _h.unescape(_re.sub(r'<[^>]+>', '', h['text'])))]
        if hs:
            h = hs[-1]; hp = doc[h['page'] - 1]
            x0 = (h['lines'][0][2] if h.get('lines') else h['bbox'][2]) + 20
            if hp.rect.width - 72 - x0 > 275:
                p, page = h['page'], hp
                y1 = h['bbox'][3] - 2
                band = pymupdf.Rect(x0, y1 - 12, hp.rect.width - 72, y1)
    if band is None:
        band = free_band(page, u['bbox'][1] - 0.5)
    if band is None:  # nothing free above the unit: use the bottom margin
        band = pymupdf.Rect(72, page.rect.height - 40, page.rect.width - 72, page.rect.height - 26)
    sty = STYLE.replace('8pt', '7pt;text-align:right') if band.height < 12.5 else STYLE
    out.append(dict(page=p, rect=[round(v, 1) for v in band], html=f'<p style="{sty}">{text}</p>'))
import os
if os.path.exists(f'{W}/notes_extra.json'):  # hand-placed fragments (e.g. a page number lost in extraction)
    out += json.load(open(f'{W}/notes_extra.json'))
json.dump(out, open(f'{W}/notes.json', 'w'), ensure_ascii=False, indent=1)
print(K, [(n['page'], [round(x) for x in n['rect']]) for n in out])
