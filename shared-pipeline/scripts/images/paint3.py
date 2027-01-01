"""Paint Chinese text over the English text of a chart image (version 3).

usage: paint3.py orig.png ocr.json|- spec.json out.png
spec.json: {"items":[{"ids":[0,1] | "bbox":[x0,y0,x1,y1], "zh":"...", "align":"center|left|right",
                      "rot":0|90|270, "size":px, "maxw":px, "color":"#rrggbb", "pad":3,
                      "weight":"regular|medium|bold", "bold":true, "fixed":true, "keep":[[x0,y0,x1,y1],…]}]}
What it does by itself, so a spec can stay short:
- erases every item first, then draws, so a later item never wipes an earlier one;
- font weight: measured from the stroke width of the English text ("weight" overrides it; "bold" = at least medium);
- size: starts from the English text height (or "size"), grows toward the height of the English letters only while the
  text stays on empty background, shrinks until it fits, and gives items of the same role the same size
  ("fixed":true = use exactly "size");
- labels on one row share a baseline; left-aligned labels in one column share the left edge.
- "keep": boxes inside the erased area that must survive (legend marks, bars).
"""
import sys, json, math
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
import numpy as np

D = '/home/user/work/fonts_full/NotoSansCJKSC'
FONTS = {'regular': D + '.otf', 'medium': D + 'Medium.otf', 'bold': D + 'Bold.otf'}
ORDER = ['regular', 'medium', 'bold']
_f = {}


def font(size, w):
    return _f.setdefault((size, w), ImageFont.truetype(FONTS[w], size))


src, ocrp, specp, outp = sys.argv[1:5]
img = Image.open(src)
alpha = img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info)
img = img.convert('RGBA' if alpha else 'RGB')
lines = {l['id']: l for l in json.load(open(ocrp))['lines']} if ocrp != '-' else {}
spec = json.load(open(specp))
if not isinstance(spec.get('items'), list) or any('zh' not in i or not ('ids' in i or i.get('bbox')) for i in spec['items']) or 'redraw' in spec:
    print('OTHER', specp); sys.exit(0)
W, H = img.size
orig = np.asarray(img).astype(int)
px = img.load()


def bg_color(b):
    c = Counter()
    x0, y0, x1, y1 = b
    for x in range(max(0, x0 - 4), min(W, x1 + 4)):
        for y in (max(0, y0 - 4), min(H - 1, y1 + 3)):
            c[px[x, y]] += 1
    for y in range(max(0, y0 - 4), min(H, y1 + 4)):
        for x in (max(0, x0 - 4), min(W - 1, x1 + 3)):
            c[px[x, y]] += 1
    return c.most_common(1)[0][0]


def ink(b, bg, rot):
    """coverage map (0..1) of the English text, text color"""
    x0, y0, x1, y1 = max(0, b[0]), max(0, b[1]), min(W, b[2] + 1), min(H, b[3] + 1)
    a = orig[y0:y1, x0:x1, :3]
    d = np.abs(a - np.array(bg[:3])).sum(2)
    if d.size == 0 or d.max() < 60:
        return None, (40, 40, 40)
    far = a[d > d.max() * .8] if (d > d.max() * .8).sum() > 8 else a[d > 200] if (d > 200).any() else a[d > 60]
    fg = tuple(int(v) for v in np.median(far, axis=0))
    cov = np.clip(d / max(1, np.abs(np.array(fg) - np.array(bg[:3])).sum()), 0, 1)
    return (np.rot90(cov, -1) if rot == 90 else np.rot90(cov) if rot == 270 else cov), fg


def stroke(cov):
    """mean stroke width in px: 2*area/perimeter"""
    gx = np.abs(np.diff(np.pad(cov, 1), axis=1))[1:]
    gy = np.abs(np.diff(np.pad(cov, 1), axis=0))[:, 1:]
    g = np.sqrt(gx ** 2 + gy ** 2).sum()
    return 2 * cov.sum() / g if g else 0


def rows_height(cov):
    """(text height in px, number of lines) from the horizontal projection"""
    r = (cov > .4).sum(1) > 0
    n, s, hs = 0, None, []
    for i, v in enumerate(list(r) + [False]):
        if v and s is None: s = i
        if not v and s is not None: hs.append(i - s); s = None
    hs = [h for h in hs if h >= 6]
    return hs


def render(zh, size, w):
    f = font(size, w)
    d = ImageDraw.Draw(Image.new('L', (4, 4)))
    l, t, r, b = d.multiline_textbbox((0, 0), zh, font=f, align='center', spacing=max(2, size * .18))
    return f, l, t, r, b


items = []
for it in spec['items']:
    if it.get('bbox'):
        box = [int(round(v)) for v in it['bbox']]; rot = it.get('rot', 0); en = ''
    else:
        ls = [lines[i] for i in it['ids']]
        box = [min(l['x0'] for l in ls), min(l['y0'] for l in ls), max(l['x1'] for l in ls), max(l['y1'] for l in ls)]
        rot = it.get('rot', ls[0]['rot']); en = ' '.join(l['t'] for l in ls)
    bg = bg_color(box); cov, fg = ink(box, bg, rot)
    if it.get('color'): fg = tuple(int(it['color'][i:i + 2], 16) for i in (1, 3, 5))
    bw, bh = box[2] - box[0], box[3] - box[1]
    if rot in (90, 270): bw, bh = bh, bw
    zh = it['zh']; nl = zh.count('\n') + 1
    req = it.get('size') or max(8, int(bh / (1.25 * nl - .25) if nl > 1 else bh))
    # English em height estimated from the ink rows
    em = None
    if cov is not None:
        hs = rows_height(cov)
        if hs:
            h = max(hs) if len(hs) < 3 else sorted(hs)[len(hs) // 2]
            em = h / (.93 if any(c in en for c in 'gjpqy(),') or not en else .72)
    items.append(dict(it=it, box=box, rot=rot, bg=bg, fg=fg, zh=zh, req=req, em=em, bw=bw, bh=bh,
                      sw=stroke(cov) if cov is not None else 0, pad=it.get('pad', 3), align=it.get('align', 'center')))

# 1. erase
draw = ImageDraw.Draw(img)
for o in items:
    b, p = o['box'], o['pad']
    keep = [(tuple(k), img.crop(tuple(k))) for k in o['it'].get('keep', [])]
    draw.rectangle([b[0] - p, b[1] - p, b[2] + p, b[3] + p], fill=o['bg'])
    for k, im in keep: img.paste(im, k[:2])
clean = np.asarray(img).astype(int)
items = [o for o in items if o['zh']]


def place(o, size, w):
    f, l, t, b = _place(o, size, w)
    dx = max(0, 1 - b[0]) or min(0, W - 1 - b[2]); dy = max(0, 1 - b[1]) or min(0, H - 1 - b[3])  # keep inside the image
    return f, l, t, (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)


def _place(o, size, w):
    f, l, t, r, b = render(o['zh'], size, w)
    tw, th = int(math.ceil(r - l)), int(math.ceil(b - t))
    # vertical position by em box, not by glyph box, so rows line up
    n = o['zh'].count('\n') + 1
    emh = size * .88 + (b - t if n > 1 else 0) - (size * .88 if n > 1 else 0)
    bx = o['box']
    if o['rot'] in (90, 270):
        cx = (bx[0] + bx[2]) / 2
        x0 = cx - th / 2
        cy = (bx[1] + bx[3]) / 2
        y0 = cy - tw / 2 if o['align'] == 'center' else (bx[3] - tw if (o['align'] == 'left') == (o['rot'] == 90) else bx[1])
        return f, l, t, (int(round(x0)), int(round(y0)), int(round(x0)) + th, int(round(y0)) + tw)
    cy = o.get('cy', (bx[1] + bx[3]) / 2)
    if n == 1:
        base = cy + .36 * size  # middle of a Chinese glyph sits .36em above the baseline
        asc = f.getmetrics()[0]
        y0 = base - asc + t
    else:
        y0 = cy - th / 2
    x0 = bx[0] if o['align'] == 'left' else bx[2] - tw if o['align'] == 'right' else (bx[0] + bx[2]) / 2 - tw / 2
    x0 = o.get('x', x0) if o['align'] == 'left' else x0
    x0, y0 = int(round(x0)), int(round(y0))
    return f, l, t, (x0, y0, x0 + tw, y0 + th)


def free(o, b, slack=3):
    """True if box b lies inside the image on empty background and off the other labels"""
    if b[0] < 0 or b[1] < 0 or b[2] > W or b[3] > H: return False
    reg = clean[max(0, b[1] - slack):b[3] + slack, max(0, b[0] - slack):b[2] + slack, :3]
    if (np.abs(reg - np.array(o['bg'][:3])).sum(2) > 40).sum() > 0: return False
    for q in items:
        if q is o or 'b' not in q: continue
        c = q['b']
        if b[0] < c[2] + 4 and c[0] < b[2] + 4 and b[1] < c[3] + 1 and c[1] < b[3] + 1: return False
    return True


# 2. weight
for o in items:
    it = o['it']
    w = it.get('weight')
    if not w:
        if not o['sw']: w = 'medium' if it.get('bold') else 'regular'
        else:
            r = o['sw'] / (o['em'] or o['req'])  # stroke width per em of the English letters
            if it.get('bold'): w = 'bold' if r >= .085 else 'medium'
            else: w = 'regular' if r < .092 else 'medium' if r < .115 else 'bold'
            if w == 'bold' and o['req'] < 18: w = 'medium'
    o['w'] = w
# same size & same color labels share one weight (majority)
for o in items:
    if o['it'].get('weight'): continue
    g = [q['w'] for q in items if q['rot'] == o['rot'] and abs(q['req'] - o['req']) <= .08 * o['req'] and sum(abs(a - b) for a, b in zip(q['fg'], o['fg'])) < 60
         and bool(q['it'].get('bold')) == bool(o['it'].get('bold'))]
    o['w2'] = Counter(g).most_common(1)[0][0]
for o in items: o['w'] = o.pop('w2', o['w'])

# 3. rows and columns
flat = [o for o in items if o['rot'] == 0]
for o in flat:
    c = (o['box'][1] + o['box'][3]) / 2
    row = [(q['box'][1] + q['box'][3]) / 2 for q in flat if abs((q['box'][1] + q['box'][3]) / 2 - c) < .3 * o['req'] and abs(q['req'] - o['req']) <= .1 * o['req'] and q['zh'].count('\n') == o['zh'].count('\n')]
    o['cy'] = float(np.median(row))
    if o['align'] == 'left':
        col = [q['box'][0] for q in flat if q['align'] == 'left' and abs(q['box'][0] - o['box'][0]) <= max(4, .25 * o['req'])]
        if len(col) > 2: o['x'] = float(np.median(col))

# 4. size: fit, then harmonise, then grow
for o in items:
    it = o['it']; s = o['req']
    mw = it.get('maxw') or max(o['bw'] * 1.15, o['bw'] + 2 * o['bh'])
    if not it.get('fixed'):
        while s > 8:
            f, l, t, r, b = render(o['zh'], s, o['w'])
            if r - l <= mw: break
            s -= 1
    o['s'] = s; o['mw'] = mw
def group(o): return [q for q in items if q['rot'] == o['rot'] and abs(q['req'] - o['req']) <= .06 * o['req'] and q['w'] == o['w'] and not q['it'].get('fixed')]
for o in items:
    if o['it'].get('fixed'): o['s2'] = o['s']; continue
    m = min(q['s'] for q in group(o)); o['s2'] = m if m >= .82 * o['req'] else o['s']
for o in items: o['s'] = o.pop('s2'); o['b'] = place(o, o['s'], o['w'])[3]
done = set()
for o in items:
    if id(o) in done or o['it'].get('fixed'): continue
    g = [q for q in group(o) if q['s'] == o['s']]; done |= {id(q) for q in g}
    ems = [q['em'] for q in g if q['em']]
    if not ems: continue
    goal = int(round(.9 * float(np.median(ems)))); goal = min(goal, int(1.35 * o['s']))
    while g[0]['s'] < goal:
        n = g[0]['s'] + 1; nb = [place(q, n, q['w'])[3] for q in g]; old = [q['b'] for q in g]
        for q, b in zip(g, nb): q['b'] = b
        if not all(free(q, b) for q, b in zip(g, nb)):
            for q, b in zip(g, old): q['b'] = b
            break
        for q in g: q['s'] = n

# 5. draw
for o in items:
    f, l, t, b = place(o, o['s'], o['w'])
    tw, th = (b[3] - b[1], b[2] - b[0]) if o['rot'] in (90, 270) else (b[2] - b[0], b[3] - b[1])
    T = Image.new('RGBA', (tw + 4, th + 4), tuple(o['fg'][:3]) + (0,))
    ImageDraw.Draw(T).multiline_text((2 - l, 2 - t), o['zh'], font=f, fill=tuple(o['fg'][:3]) + (255,), align='center', spacing=max(2, o['s'] * .18))
    if o['rot']: T = T.rotate(90 if o['rot'] == 90 else -90, expand=True)
    x, y = b[0] - 2, b[1] - 2
    if alpha:
        L = Image.new('RGBA', img.size, (0, 0, 0, 0)); L.paste(T, (x, y)); img.alpha_composite(L)
    else: img.paste(T, (x, y), T)
img.save(outp)
warn = [o['zh'] for o in items if not free(o, o['b'], 0)]
print('ok', outp, 'overlap/edge:', warn if warn else 'none')
if '--sw' in sys.argv:
    for o in items: print('SW', bool(o['it'].get('bold')), round(o['sw'] / (o['em'] or o['req']), 4), round(o['em'] or 0), o['w'], o['zh'][:14].replace('\n', '|'), sep='\t')
if '-v' in sys.argv:
    for o in items: print(repr(o['zh']), o['w'], 'req', o['req'], 'size', o['s'], 'em', o['em'] and round(o['em']), 'box', o['box'], 'drawn', o['b'])
