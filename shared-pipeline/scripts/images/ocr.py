"""OCR an image into text lines with pixel boxes (horizontal + vertical).
usage: ocr.py in.png out.json"""
import sys, json, subprocess, csv, io
from PIL import Image

def run(img, rot):
    im = img.rotate(rot, expand=True) if rot else img
    # upscale small text
    scale = 2 if im.width < 1500 else 1
    im2 = im.resize((im.width * scale, im.height * scale), Image.LANCZOS) if scale > 1 else im
    import tempfile, os as _os
    tf = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
    tf.close()
    im2.save(tf.name)
    out = subprocess.run(['tesseract', tf.name, '-', '--psm', '11', 'tsv'], capture_output=True, text=True).stdout
    _os.unlink(tf.name)
    rows = list(csv.DictReader(io.StringIO(out), delimiter='\t', quoting=csv.QUOTE_NONE))
    words = []
    for r in rows:
        t = (r.get('text') or '').strip()
        if not t or float(r['conf']) < 30:
            continue
        x, y, w, h = (int(r[k]) // scale for k in ('left', 'top', 'width', 'height'))
        words.append(dict(t=t, x0=x, y0=y, x1=x + w, y1=y + h, conf=float(r['conf'])))
    return words, im.size

def group(words):
    rows = []
    for w in sorted(words, key=lambda w: (w['y0'] + w['y1']) / 2):
        cy = (w['y0'] + w['y1']) / 2
        hh = w['y1'] - w['y0']
        for R in rows:
            if abs(cy - R['cy']) < 0.35 * max(hh, R['h']):
                R['ws'].append(w); break
        else:
            rows.append(dict(cy=cy, h=hh, ws=[w]))
    lines = []
    for R in rows:
        ws = sorted(R['ws'], key=lambda w: w['x0'])
        hs = sorted(w['y1'] - w['y0'] for w in ws)
        mh = hs[len(hs) // 2]
        cur = None
        for w in ws:
            if cur and w['x0'] - cur['x1'] < 1.0 * mh:
                cur['t'] += ' ' + w['t']; cur['x1'] = w['x1']
                cur['y0'] = min(cur['y0'], w['y0']); cur['y1'] = max(cur['y1'], w['y1'])
                cur['conf'] = min(cur['conf'], w['conf'])
            else:
                cur = dict(w); lines.append(cur)
    return lines

img = Image.open(sys.argv[1]).convert('RGB')
W, H = img.size
res = []
w0, _ = run(img, 0)
for L in group(w0):
    res.append(dict(rot=0, **L))
# vertical text (rotated 90 ccw in image => rotate image -90 to read)
w1, (rw, rh) = run(img, -90)
for L in group(w1):
    if len(L['t']) < 4:
        continue
    # map back: image rotated -90 (clockwise) => point (x', y') in rotated maps to (x = y', y = H - x')... compute
    x0, y0, x1, y1 = L['x0'], L['y0'], L['x1'], L['y1']
    # rotate(-90, expand) = clockwise 90: new(x', y') = (H-1-y, x)  => y = H-1-x', x = y'
    bx0, bx1 = y0, y1
    by0, by1 = H - 1 - x1, H - 1 - x0
    res.append(dict(rot=90, t=L['t'], x0=bx0, y0=by0, x1=bx1, y1=by1, conf=L['conf']))
for i, r in enumerate(res):
    r['id'] = i
json.dump(dict(w=W, h=H, lines=res), open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
print(len(res))
for r in res: print(r['id'], r['rot'], r['t'], [r['x0'], r['y0'], r['x1'], r['y1']], int(r['conf']))
