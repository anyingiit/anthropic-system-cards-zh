"""Merge a returned 2.2 self-translate pack mechanically. No model reads the text.
usage: merge22.py <key> RETURNED_PACK_DIR
Writes work/ret22/zh_2_2.json (text) and work/images/zh/<fig>.png (figures, from *.labels.tsv + 补充标签.tsv);
keeps a copy of the returned translation files in work/ret22/pack/."""
import csv, json, math, os, re, shutil, statistics, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
from collections import Counter

K, R = sys.argv[1], sys.argv[2]
W = f'/mnt/project-files/{K}-zh/work'
I = f'/home/user/cards/{K}/images'
PAINT = '/home/user/tools/paint.py'
FONT = '/home/user/work/fonts_full/NotoSansCJKSC.otf'
os.makedirs(f'{W}/ret22/spec', exist_ok=True)
shutil.rmtree(f'{W}/ret22/pack', ignore_errors=True)
shutil.copytree(f'{R}/translate', f'{W}/ret22/pack/translate')
shutil.copytree(f'{R}/figures', f'{W}/ret22/pack/figures', ignore=shutil.ignore_patterns('*.png'))
if os.path.isdir(f'{R}/reference'):
    shutil.copytree(f'{R}/reference', f'{W}/ret22/pack/reference')

# --- text
HEAD = re.compile(r'^@@ (u\d{5}) \| (\w+) \| p(\d+)$')
src = {r['id']: r['text'] for r in csv.DictReader(open(f'{R}/source/2_2_units.tsv', encoding='utf-8'), delimiter='\t')}
zh, cur = {}, None
for line in open(f'{R}/translate/2_2_zh.txt', encoding='utf-8').read().split('\n'):
    m = HEAD.match(line)
    if m:
        cur = m.group(1); zh[cur] = []; continue
    if cur and line.strip() and not line.startswith('#EN:'):
        zh[cur].append(line.strip())
out = {}
for i, ls in zh.items():
    t = ' '.join(ls)
    if t:
        out[i] = src[i] if t == '=' else t
json.dump(out, open(f'{W}/ret22/zh_2_2.json', 'w'), ensure_ascii=False)
print('text units', len(out), 'of', len(zh))

# --- figures
supp = {}
sp = f'{R}/figures/补充标签.tsv'
if os.path.exists(sp):
    for r in csv.DictReader(open(sp, encoding='utf-8'), delimiter='\t'):
        n = re.sub(r'(\.orig)?\.png$', '', r['image'])
        if r['zh'].strip():
            supp.setdefault(n, []).append(r)
names = sorted({f[:-len('.labels.tsv')] for f in os.listdir(f'{R}/figures') if f.endswith('.labels.tsv')} | set(supp))


def bg_of(px, W_, H_, pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0, x1, y1 = int(min(xs)) - 3, int(min(ys)) - 3, int(max(xs)) + 3, int(max(ys)) + 3
    c = Counter()
    for x in range(max(0, x0), min(W_, x1 + 1)):
        for y in (max(0, y0), min(H_ - 1, y1)):
            c[px[x, y][:3]] += 1
    for y in range(max(0, y0), min(H_, y1 + 1)):
        for x in (max(0, x0), min(W_ - 1, x1)):
            c[px[x, y][:3]] += 1
    return c.most_common(1)[0][0]


def fg_of(px, box, bg):
    c = Counter()
    for x in range(box[0], box[2]):
        for y in range(box[1], box[3]):
            p = px[x, y][:3]
            if sum(abs(a - b) for a, b in zip(p, bg)) > 200:
                c[tuple(v // 8 * 8 for v in p)] += 1
    return c.most_common(1)[0][0] if c else (20, 20, 19)


def paint_angled(path, rows):
    """Supplement rows at arbitrary angles: erase the exact polygon, paste rotated text at its centre."""
    img = Image.open(path); alpha = img.mode in ('RGBA', 'LA'); img = img.convert('RGBA' if alpha else 'RGB')
    W_, H_ = img.size; px = img.load(); d = ImageDraw.Draw(img)
    for r in rows:
        pts = [tuple(p) for p in json.loads(r['polygon_px'])]
        cw = float(r['rotation_clockwise'])
        edges = [math.dist(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
        thick, length = min(edges), max(edges)
        bg = bg_of(px, W_, H_, pts)
        box = [max(0, int(min(p[0] for p in pts))), max(0, int(min(p[1] for p in pts))),
               min(W_, int(max(p[0] for p in pts))), min(H_, int(max(p[1] for p in pts)))]
        fg = fg_of(px, box, bg)
        d.polygon(pts, fill=bg + ((255,) if alpha else ()))
        size = max(8, int(thick * 0.85))
        while size > 8:
            f = ImageFont.truetype(FONT, size)
            l, t, rr, b = d.textbbox((0, 0), r['zh'].strip(), font=f)
            if rr - l <= length * 1.1:
                break
            size -= 1
        f = ImageFont.truetype(FONT, size)
        l, t, rr, b = d.textbbox((0, 0), r['zh'].strip(), font=f)
        tile = Image.new('RGBA', (int(rr - l) + 8, int(b - t) + 8), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((4 - l, 4 - t), r['zh'].strip(), font=f, fill=fg + (255,))
        tile = tile.rotate(-cw, expand=True, resample=Image.BICUBIC)
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        pos = (int(cx - tile.width / 2), int(cy - tile.height / 2))
        if alpha:
            img.alpha_composite(tile, pos)
        else:
            img.paste(tile, pos, tile)
    img.save(path)


for n in names:
    ocr = json.load(open(f'{I}/ocr/{n}.json'))['lines']
    L = {l['id']: l for l in ocr}
    hs = [l['y1'] - l['y0'] for l in ocr if not l['rot']]
    vs = [l['x1'] - l['x0'] for l in ocr if l['rot']]
    med = {0: statistics.median(hs) if hs else 20, 90: statistics.median(vs) if vs else 20}
    items = []
    lp = f'{R}/figures/{n}.labels.tsv'
    if os.path.exists(lp):
        for r in csv.DictReader(open(lp, encoding='utf-8'), delimiter='\t'):
            z = r['zh'].strip()
            if not z:
                continue
            ids = [int(x) for x in r['ids'].split(',') if x.strip()]
            it = {'ids': ids, 'zh': z.replace('\\n', '\n')}
            if '\n' in it['zh']:
                it['size'] = int(med[90 if L[ids[0]]['rot'] else 0])
            items.append(it)
    angled = []
    for r in supp.get(n, []):
        cw = int(float(r['rotation_clockwise'])) % 360
        if cw in (0, 90, 270):
            x, y, w, h = (float(r[q]) for q in ('x_px', 'y_px', 'width_px', 'height_px'))
            # paint.py rot: 90 reads bottom-to-top (= 270 clockwise), 270 reads top-to-bottom (= 90 clockwise)
            items.append({'bbox': [int(x), int(y), int(math.ceil(x + w)), int(math.ceil(y + h))],
                          'rot': {0: 0, 90: 270, 270: 90}[cw], 'zh': r['zh'].strip(), 'pad': 2})
        else:
            angled.append(r)
    json.dump({'items': items}, open(f'{W}/ret22/spec/{n}.json', 'w'), ensure_ascii=False, indent=1)
    dst = f'{W}/images/zh/{n}.png'
    res = subprocess.run(['python3', PAINT, f'{I}/orig/{n}.png', f'{I}/ocr/{n}.json', f'{W}/ret22/spec/{n}.json', dst],
                         capture_output=True, text=True)
    if res.returncode:
        print(n, 'PAINT FAILED', res.stderr.strip()[-300:]); continue
    if angled:
        paint_angled(dst, angled)
    print(n, len(items), 'items', len(angled), 'angled')
