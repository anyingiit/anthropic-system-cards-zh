"""Render translated PDF by replacing text units in-place on the original pages.

usage: render_pdf.py units.json translations.json out.pdf [pages]
translations.json: {unit_id: html_text}; missing ids keep the original text.
"""
import json, os, re, sys, html as H
import pymupdf
from fontTools.ttLib import TTFont

SRC = '/mnt/project-files/opus55-zh/src/original.pdf'
FONTDIR = '/home/user/work/fonts'
units = json.load(open(sys.argv[1]))
trans = json.load(open(sys.argv[2])) if sys.argv[2] != '-' else {}
OUT = sys.argv[3]
PAGES = None
if len(sys.argv) > 4 and sys.argv[4]:
    PAGES = set()
    for part in sys.argv[4].split(','):
        a, _, b = part.partition('-')
        PAGES |= set(range(int(a), int(b or a) + 1))
IMGMAP = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else []
ZHDIR = sys.argv[6] if len(sys.argv) > 6 else '/mnt/project-files/opus55-zh/work/v2/images/zh'

# extra areas to clear per page (e.g. stale highlight fills): {page: [rects]}
_xr = '/mnt/project-files/opus55-zh/work/v2/redact.json'
import os as _os
EXTRA_REDACT = json.load(open(_xr)) if _os.path.exists(_xr) else {}

LATIN = {}
for name in ['Lora-Regular', 'Poppins-Medium', 'RobotoMono-Regular']:
    LATIN[name] = set(TTFont(f'{FONTDIR}/{name}.ttf').getBestCmap().keys())
LORA = LATIN['Lora-Regular']

CSS = '''
@font-face{font-family:Lora;src:url(Lora-Regular.ttf)}
@font-face{font-family:Lora;src:url(Lora-Bold.ttf);font-weight:bold}
@font-face{font-family:Lora;src:url(Lora-Italic.ttf);font-style:italic}
@font-face{font-family:Lora;src:url(Lora-BoldItalic.ttf);font-weight:bold;font-style:italic}
@font-face{font-family:Poppins;src:url(Poppins-Medium.ttf)}
@font-face{font-family:Poppins;src:url(Poppins-SemiBold.ttf);font-weight:bold}
@font-face{font-family:RMono;src:url(RobotoMono-Regular.ttf)}
@font-face{font-family:ZSerif;src:url(NotoSerifCJKSC.otf)}
@font-face{font-family:ZSerif;src:url(NotoSerifCJKSCBold.otf);font-weight:bold}
@font-face{font-family:ZSans;src:url(NotoSansCJKSC.otf)}
@font-face{font-family:ZSans;src:url(NotoSansCJKSCMedium.otf);font-weight:500}
@font-face{font-family:ZSans;src:url(NotoSansCJKSCBold.otf);font-weight:bold}
@font-face{font-family:ZMono;src:url(NotoSansMonoCJKSC.otf)}
body{margin:0;padding:0}
p{margin:0;padding:0}
a{text-decoration:underline}
.zs{font-family:ZSerif}
.zh{font-family:ZSans}
.zm{font-family:ZMono}
sup{font-size:60%;vertical-align:super}
'''
ARCH = pymupdf.Archive(FONTDIR)


def wrap_cjk(s, latin_set, cls):
    """Wrap runs of characters missing from the Latin font in a CJK-font span."""
    out = []
    i = 0
    global HAS_CJK
    HAS_CJK = bool(re.search(r"[\u4e00-\u9fff]", s))
    parts = re.split(r'(<[^>]+>|&[a-z#0-9]+;)', s)
    for part in parts:
        if not part:
            continue
        if part.startswith('<') or (part.startswith('&') and part.endswith(';')):
            out.append(part)
            continue
        buf, mode = '', None
        for ch in part:
            m = (ord(ch) not in latin_set and ch not in ' \n') or (ch in '—…' and HAS_CJK)
            if mode is None:
                mode = m
            if m != mode:
                out.append(f'<span class="{cls}">{buf}</span>' if mode else buf)
                buf, mode = '', m
            buf += ch
        if buf:
            out.append(f'<span class="{cls}">{buf}</span>' if mode else buf)
    return ''.join(out)


def hexcol(c):
    return f'#{c:06x}'


def kind_is_cell(u):
    return u['kind'] == 'cell'


def unit_html(u, text):
    font = u.get('font') or ''
    size = u.get('size') or 11
    if kind_is_cell(u) and size < 9 and re.search(r'[\u4e00-\u9fff]', text):
        size = 11  # header was shrunk to fit long English
    color = hexcol(u.get('color') or 0)
    kind = u['kind']
    lh = 1.42
    if kind.startswith('h') and kind != 'h4' or 'Poppins' in font:
        fam, cls, lat = 'Poppins', 'zh', LATIN['Poppins-Medium']
        weight = 'bold' if 'SemiBold' in font else '500'
        lh = 1.3
    elif kind == 'code' or 'Mono' in font:
        fam, cls, lat = 'RMono', 'zm', LATIN['RobotoMono-Regular']
        weight = 'normal'
    else:
        fam, cls, lat = 'Lora', 'zs', LORA
        weight = 'bold' if 'Bold' in font and kind not in ('p', 'li', 'caption', 'footnote') else 'normal'
    if size <= 9.5:
        lh = 1.3
    body = wrap_cjk(text, lat, cls)
    body = body.replace('<code>', '<code style="font-family:RMono">')
    body = re.sub(r'<code style="font-family:RMono">(.*?)</code>', lambda m: '<span style="font-family:RMono;color:#188038">' + m.group(1).replace('class="zs"', 'class="zm"') + '</span>', body)
    align = u.get('align', 'left')
    sty = f'font-family:{fam};font-size:{size}pt;line-height:{lh};color:{color};font-weight:{weight};text-align:{align}'
    paras = body.split('<br>')
    return ''.join(f'<p style="{sty}">{p}</p>' for p in paras)


def split_cont(text):
    if '⟦P⟧' in text:
        a, b = text.split('⟦P⟧', 1)
        return a.strip(), b.strip()
    return None


# resolve text for each unit (handles cross-page split)
final = {}
_ind = {}
for u in units:
    if u['kind'] == 'li' and u.get('indent'):
        _ind.setdefault(round(u['bbox'][0]), u['indent'])
for u in units:
    if u['kind'] == 'li' and not u.get('indent') and u.get('marker'):
        u['indent'] = _ind.get(round(u['bbox'][0]), u['bbox'][0] + 18)
for u in units:
    if u['kind'] == 'image':
        continue
    t = trans.get(u['id'])
    if t is None:
        final[u['id']] = None
        continue
    final[u['id']] = t
for u in units:
    if u.get('cont_to') and final.get(u['id']) and '⟦P⟧' in final[u['id']]:
        a, b = split_cont(final[u['id']])
        final[u['id']] = a
        final[u['cont_to']] = b
    elif u.get('cont_to') and final.get(u['id']) is None:
        pass

doc = pymupdf.open(SRC)
by_page = {}
for u in units:
    by_page.setdefault(u['page'], []).append(u)

log = []
for P, us in sorted(by_page.items()):
    if PAGES and P not in PAGES:
        continue
    page = doc[P - 1]
    todo = [u for u in us if u['kind'] != 'image' and final.get(u['id']) is not None and final[u['id']] != u['text']]
    # redact
    for u in todo:
        for i, lr in enumerate(u['lines']):
            r = pymupdf.Rect(lr)
            if u['kind'] == 'li' and i == 0 and u.get('indent'):
                r.x0 = u['indent'] - 1
            r.y0 += 1.5
            r.y1 += 0.5 if u['kind'] == 'cell' else 2.5
            if u['kind'] != 'cell':
                r.x0 -= 1.5; r.x1 += 1.5
            page.add_redact_annot(r)
    # paint stale fills over with the colour of the box underneath them
    for xr in EXTRA_REDACT.get(str(P), []):
        xr = pymupdf.Rect(xr)
        under = [dr for dr in page.get_drawings() if dr.get('fill') and dr['rect'].contains(xr) and dr['rect'].height > xr.height * 3]
        bg = min(under, key=lambda dr: dr['rect'].get_area())['fill'] if under else (1, 1, 1)
        page.draw_rect(xr, color=None, fill=bg, overlay=True)
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED,
                          text=pymupdf.PDF_REDACT_TEXT_REMOVE)
    # drop external links whose rects belonged to redacted text; Story recreates them
    for L in page.get_links():
        if any(pymupdf.Rect(L['from']).intersects(pymupdf.Rect(u['bbox'])) for u in todo):
            page.delete_link(L)
    others = [u for u in us]
    for u in todo:
        bb = pymupdf.Rect(u['bbox'])
        text = final[u['id']]
        if u['kind'] == 'cell':
            r = pymupdf.Rect(u['bbox'])
            if u['lines']:
                r.x0 = min(l[0] for l in u['lines']) - 0.5
                r.y0 = min(l[1] for l in u['lines']) - 0.5
            r.x1 = u['bbox'][2] - 4
            if u.get('align') == 'center':
                r.x0 = u['bbox'][0] + 4
            r.y1 = u['bbox'][3] - 1
        else:
            r = pymupdf.Rect(bb)
            if u['kind'] == 'li' and u.get('indent'):
                r.x0 = u['indent']
            if u.get('align') == 'center':
                pass
            elif u['kind'] == 'toc':
                r.x1 = max(r.x1, 520)
            else:
                r.x1 = max(r.x1, 541)
            r.y0 -= 2.5 if u['kind'] in ('h1', 'h2', 'h3') else 0.5
            # extend downward to the next element below that overlaps horizontally
            below = [o['bbox'][1] for o in others if o is not u and o['bbox'][1] >= bb.y1 - 2
                     and o['bbox'][0] < r.x1 and o['bbox'][2] > r.x0]
            lim = min(below + [742])
            r.y1 = max(bb.y1 + 1, lim - 1)
        htmltext = unit_html(u, text)
        try:
            spare, scale = page.insert_htmlbox(r, htmltext, css=CSS, archive=ARCH, scale_low=0)
        except Exception as e:
            log.append((P, u['id'], 'ERR', str(e)))
            continue
        if scale < 0.92 or spare < 0:
            log.append((P, u['id'], u['kind'], round(scale, 2)))

# swap in localized images (IMGMAP: path to images/meta.json, zh dir taken from ZHDIR)
if IMGMAP:
    import os
    done = set()
    for m in IMGMAP:
        zp = os.path.join(ZHDIR, m['name'])
        if not os.path.exists(zp) or m['xref'] in done or (PAGES and m['page'] not in PAGES):
            continue
        doc[m['page'] - 1].replace_image(m['xref'], filename=zp)
        done.add(m['xref'])
    print('images replaced', len(done))

# translator notes: list of {page, rect, html}
NOTES = json.load(open(sys.argv[7])) if len(sys.argv) > 7 else []
for n in NOTES:
    if PAGES and n['page'] not in PAGES:
        continue
    doc[n['page'] - 1].insert_htmlbox(pymupdf.Rect(n['rect']), n['html'], css=CSS, archive=ARCH, scale_low=0)

if os.environ.get("SUBSET"): doc.subset_fonts()
doc.ez_save(OUT, garbage=4)
print('done', OUT)
for l in log:
    print('FIT', *l)
