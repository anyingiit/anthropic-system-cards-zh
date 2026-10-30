"""Paint Chinese translations over English text in a chart image.

usage: paint.py orig.png ocr.json spec.json out.png
spec.json: {"items":[{"ids":[0,1], "zh":"...", "align":"center|left|right", "bold":true,
                      "bbox":[x0,y0,x1,y1] (optional, overrides ids), "rot":0|90,
                      "size":px (optional), "color":"#rrggbb" (optional), "pad":3 (optional),
                      "maxw":px (optional width budget)}]}
"""
import sys, json
from collections import Counter
from PIL import Image, ImageDraw, ImageFont

FONTS = {
    False: '/home/user/work/fonts_full/NotoSansCJKSC.otf',
    True: '/home/user/work/fonts_full/NotoSansCJKSCMedium.otf',
}

src, ocrp, specp, outp = sys.argv[1:5]
img = Image.open(src)
has_alpha = img.mode in ('RGBA', 'LA')
img = img.convert('RGBA' if has_alpha else 'RGB')
ocr = json.load(open(ocrp)) if ocrp != '-' else {'lines': []}
spec = json.load(open(specp))
lines = {l['id']: l for l in ocr['lines']}
W, H = img.size
px = img.load()


def bg_color(box):
    x0, y0, x1, y1 = box
    c = Counter()
    for x in range(max(0, x0 - 4), min(W, x1 + 4)):
        for y in (max(0, y0 - 4), min(H - 1, y1 + 3)):
            c[px[x, y]] += 1
    for y in range(max(0, y0 - 4), min(H, y1 + 4)):
        for x in (max(0, x0 - 4), min(W - 1, x1 + 3)):
            c[px[x, y]] += 1
    return c.most_common(1)[0][0]


def fg_color(box, bg):
    x0, y0, x1, y1 = box
    best, bd = None, -1
    c = Counter()
    for x in range(max(0, x0), min(W, x1)):
        for y in range(max(0, y0), min(H, y1)):
            p = px[x, y]
            d = sum(abs(a - b) for a, b in zip(p[:3], bg[:3]))
            if d > 200:
                c[tuple(v // 8 * 8 for v in p[:3])] += 1
    if not c:
        return (40, 40, 40)
    return c.most_common(1)[0][0]


def font(size, bold):
    return ImageFont.truetype(FONTS[bool(bold)], size)


draw = ImageDraw.Draw(img)
for it in spec['items']:
    if it.get('bbox'):
        box = [int(v) for v in it['bbox']]
        rot = it.get('rot', 0)
    else:
        ls = [lines[i] for i in it['ids']]
        box = [min(l['x0'] for l in ls), min(l['y0'] for l in ls), max(l['x1'] for l in ls), max(l['y1'] for l in ls)]
        rot = it.get('rot', ls[0]['rot'])
    pad = it.get('pad', 3)
    bg = bg_color(box)
    fg = tuple(int(it['color'][i:i + 2], 16) for i in (1, 3, 5)) if it.get('color') else fg_color(box, bg)
    # erase
    draw.rectangle([box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad], fill=bg)
    zh = it['zh']
    if not zh:
        continue
    bw, bh = box[2] - box[0], box[3] - box[1]
    if rot in (90, 270):
        bw, bh = bh, bw
    size = it.get('size') or max(8, int(bh * 1.0))
    maxw = it.get('maxw') or max(bw * 1.15, bw + 2 * bh)
    while size > 8:
        f = font(size, it.get('bold'))
        l, t, r, b = draw.multiline_textbbox((0, 0), zh, font=f, align='center')
        if r - l <= maxw:
            break
        size -= 1
    f = font(size, it.get('bold'))
    l, t, r, b = draw.multiline_textbbox((0, 0), zh, font=f, align='center')
    tw, th = int(round(r - l)), int(round(b - t))
    # render text to a tile then paste (supports rotation)
    tile = Image.new('RGBA', (tw + 8, th + 8), (0, 0, 0, 0))
    ImageDraw.Draw(tile).multiline_text((4 - l, 4 - t), zh, font=f, fill=tuple(fg[:3]) + (255,), align='center')
    if rot in (90, 270):  # 90: reads bottom-to-top, 270: reads top-to-bottom
        tile = tile.rotate(90 if rot == 90 else -90, expand=True)
    align = it.get('align', 'center')
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    if rot in (90, 270):
        x = int(cx - tile.width / 2)
        if align == 'center':
            y = int(cy - tile.height / 2)
        elif align == 'left':  # reads bottom-to-top: "left" = bottom
            y = int(box[3] - tile.height + 4)
        else:
            y = int(box[1] - 4)
    else:
        y = int(cy - tile.height / 2)
        if align == 'center':
            x = int(cx - tile.width / 2)
        elif align == 'right':
            x = int(box[2] - tile.width + 4)
        else:
            x = int(box[0] - 4)
    if has_alpha:
        img.alpha_composite(tile, (x, y))
    else:
        img.paste(tile, (x, y), tile)
img.save(outp)
print('ok', outp)
