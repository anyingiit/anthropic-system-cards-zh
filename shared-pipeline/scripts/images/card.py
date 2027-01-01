"""统一的“对话记录/长文”图排版脚本：擦掉英文，按中文习惯重排文字（高亮底色、角标、粗体、等宽随文字走）。
用法: card.py 原图.png spec.json 输出.png [--info]

spec:
{
 "styles": {名字: {"bg","r","pad","ml","mr","up","down","color","weight","scale","font","nb","ul","clone","img"}},   # 覆盖/增加 STYLES
 "groups": {"body": {"min":36,"max":41}},     # 同组文字块用同一字号：取都放得下的最大字号
 "erase":  [[x0,y0,x1,y1,"#底色"], ...],       # 含右下边界
 "paste":  [{"from":[x0,y0,x1,y1],"to":[x,y]}],  # 从原图搬一块
 "blocks": [{                 # 样式 img 的文字写 "x0,y0,x1,y1,原基线"，把原图那一块嵌进行内；clone = 底色换行后每行都是完整圆角
    "x":左, "x1":右,
    "y": 首行基线 或 [首行基线, 末行基线],     # 给区间时：行数少了就放宽行距（最多 stretch 倍）再整体下移居中
    "lh": 行高, "size": 字号 或 "group": 组名,
    "text": "普通文字⟦hl:高亮⟧⟦sup:1⟧\n换行",  # 也可用 "runs":[["文字","样式"],...]
    "weight":"regular|medium|bold", "color":"#..", "ell":"#..",   # ell = […] 的颜色
    "align":"left|center|right", "font":"sans|mono", "justify":true,
    "head": {"text","y","size","weight","color"}   # 角色标签，随正文一起下移
 }]
}
断行：行首不放，。；：、）”》！？……——，行尾不放（“《；英文词、标识符不断开；避免末行只剩一两个字。
标点挤压：相邻全角标点、行首开引号、高亮块首尾的标点收半个字。中英文之间自动留 0.2 字空隙。
"""
import sys, json, re, math
from PIL import Image, ImageDraw, ImageFont

D = '/home/user/work/fonts_full/'
FILES = {('sans', 'regular'): 'NotoSansCJKSC.otf', ('sans', 'medium'): 'NotoSansCJKSCMedium.otf',
         ('sans', 'bold'): 'NotoSansCJKSCBold.otf', ('serif', 'regular'): 'NotoSerifCJKSC.otf',
         ('serif', 'bold'): 'NotoSerifCJKSCBold.otf'}
STYLES = {
    '': {},
    'b': {'weight': 'bold'},
    'hl': {'bg': '#f9c868', 'r': 5, 'pad': 8, 'ml': 3, 'mr': 3, 'up': 38, 'down': 12},
    'chip': {'bg': '#f9c868', 'r': 6, 'pad': 16, 'ml': 8, 'mr': 4, 'up': 39, 'down': 15, 'nb': True},
    'sh': {'bg': '#e4e4e4', 'r': 4, 'pad': 3, 'ml': 2, 'mr': 2, 'up': 38, 'down': 12, 'nb': True},
    'sup': {'sup': True, 'scale': .5, 'color': '#c2410c', 'weight': 'bold'},
    'dim': {'color': '#8a8880'},
}
CLOSE = '，。、；：”’）】》」'
OPEN = '“‘（【《「'
NO_START = CLOSE + '！？·%…'
CJK = re.compile(r'[⺀-鿿豈-﫿＀-￯　-〿“”‘’…—·→×]')
TOK = re.compile(r'\n|\[…\]|——|……|[ ]+|[⺀-鿿豈-﫿＀-￯　-〿“”‘’…—·→×]|[^\s⺀-鿿豈-﫿＀-￯　-〿“”‘’…—·→×]+')
_f = {}


def font(size, weight='regular', fam='sans'):
    k = (round(size * 4) / 4, weight, fam)
    if k not in _f:
        fn = 'NotoSansMonoCJKSC.otf' if fam == 'mono' else FILES[(fam, weight)]
        _f[k] = ImageFont.truetype(D + fn, k[0])
    return _f[k]


def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def parse(b):
    if 'runs' in b:
        return [(r[0], r[1] if len(r) > 1 else '') for r in b['runs']]
    out, pos, t = [], 0, b['text']
    for m in re.finditer(r'⟦([^:⟧]*):([^⟧]*)⟧', t):
        if m.start() > pos: out.append((t[pos:m.start()], ''))
        out.append((m[2], m[1])); pos = m.end()
    if pos < len(t): out.append((t[pos:], ''))
    return out


def tokens(b, size, ST):
    """→ [段落][token]；token: t,w(占宽),f,col,st,run,pre(前距),post(后距),off(左侧收掉的量),brk(其前可断)"""
    paras, cur = [], []
    for ri, (text, sn) in enumerate(parse(b)):
        st = ST[sn]
        s = size * st.get('scale', 1)
        fam = st.get('font', b.get('font', 'sans'))
        f = font(s, st.get('weight', b.get('weight', 'regular')), fam)
        toks = []
        if st.get('img'):                               # 原图里的一块：x0,y0,x1,y1,该块原基线
            v = [int(q) for q in text.split(',')]
            toks.append(dict(t='img', k='img', box=v, w=v[2] - v[0] + st.get('mr', 0), f=f, s=s, st=st, run=ri, pre=st.get('ml', 0), post=0, off=0, gap=0, col='#000000'))
            text = ''
        for m in TOK.finditer(text):
            t = m[0]
            if t == '\n':
                if toks: cur += toks; toks = []
                paras.append(cur); cur = []
                continue
            k = 'sp' if t[0] == ' ' else 'dash' if t == '——' else 'cjk' if CJK.match(t) else 'lat'
            if st.get('sup'): k = 'sup'
            d = t
            if t == '[…]': d, k = '[...]', 'lat'
            w = 2 * s if k == 'dash' else f.getlength(d)
            toks.append(dict(t=d, k=k, w=w, f=f, s=s, st=st, run=ri, pre=0, post=0, off=0, gap=0, last=False,
                             col=b['ell'] if t == '[…]' and 'ell' in b else st.get('color', b.get('color', '#141413'))))
        if toks and st.get('bg'):
            toks[0]['pre'] = st.get('ml', 0) + st.get('pad', 0)
            toks[-1]['post'] = st.get('mr', 0) + st.get('pad', 0)
        cur += toks
    paras.append(cur)
    for p in paras:
        for i, a in enumerate(p):                       # 标点挤压
            n = p[i + 1] if i + 1 < len(p) else None
            e = a['s'] * .5
            if a['t'] in ('‘', '’') and a['k'] == 'cjk':    # 单引号字面留白太大，先收一截
                a['w'], a['off'], e = a['s'] * .6, a['s'] * .4 * (a['t'] == '‘'), a['s'] * .25
            if a['t'] in tuple(CLOSE) and (a['post'] > a['st'].get('mr', 0) or (n and n['t'] in tuple(CLOSE + OPEN) and not n['pre'])):
                a['w'] -= e
            if a['t'] == '·': a['w'], a['off'] = e, e / 2
            if a['t'] == '！' and a['post']: a['w'] -= e * .7
            if a['t'] in tuple('”’）') and n and n['k'] == 'dash': a['w'] -= e * .8
            if a['t'] in tuple(OPEN) and (a['pre'] > a['st'].get('ml', 0) or (i and (p[i - 1]['t'] in tuple(OPEN) or p[i - 1]['k'] == 'sp'))):
                a['w'] -= e; a['off'] += e
        q = []
        for i, a in enumerate(p):                       # 空格与中英间距
            pv = p[i - 1] if i else None
            nx = p[i + 1] if i + 1 < len(p) else None
            if a['k'] == 'sp':
                if pv and nx and pv['k'] in ('lat', 'sup') and nx['k'] == 'lat' or len(a['t']) > 1: pass
                elif pv and nx and pv['k'] == 'lat' and nx['t'] in tuple(OPEN): a['w'] = a['s'] * .25
                elif pv and nx and (pv['t'] in tuple(CLOSE) or nx['t'] in tuple(OPEN)): a['w'] = a['s'] * .05
                else: a['w'] = a['s'] * .22
            elif pv and {pv['k'], a['k']} == {'cjk', 'lat'} and not pv['post'] and not a['pre']:
                c, l = (pv, a) if pv['k'] == 'cjk' else (a, pv)
                edge = l['t'][0] if l is a else l['t'][-1]
                if c['t'] not in tuple(CLOSE + OPEN + '…·！？') and c['t'] != '……' and edge not in '/*-' and edge != ('[' if l is pv else ']'):
                    a['gap'] = a['s'] * .2
            q.append(a)
        for i, a in enumerate(q):                       # 可否在 a 前断行
            pv = q[i - 1] if i else None
            ok = bool(pv) and a['k'] != 'sup' and not (a['t'][0] in NO_START and a['k'] != 'lat') and a['k'] != 'dash'
            if pv and a['t'] == '……' and pv['t'] in tuple('。！？”'): ok = True   # 句末之后的省略号表示节略，可另起一行
            if ok and (pv['t'] in tuple(OPEN)): ok = False
            if ok and a['k'] == 'sp': ok = False
            if ok and a['k'] == 'lat' and re.match(r'^[,.;:)\]%!?]+$', a['t']) and pv['k'] != 'sp': ok = False
            if ok and a['k'] == 'lat' and pv['k'] == 'lat': ok = False
            if ok and a['run'] == pv['run'] and a['st'].get('nb'): ok = False
            a['brk'] = ok
    return paras


def clone(a, side):
    return a['st'].get('pad', 0) if a['st'].get('clone') and not a[side] else 0


def width(ln, trim=True):
    w = clone(ln[0], 'pre') + clone(ln[-1], 'post') if ln else 0
    for i, a in enumerate(ln):
        w += a['pre'] + a['post'] + a['w'] + (a['gap'] if i else 0)
    if trim and ln:
        a = ln[-1]
        if a['t'] in tuple(CLOSE) and a['w'] > a['s'] * .6: w -= a['s'] * .5
        if ln[0]['t'] in tuple(OPEN) and not ln[0]['off']: w -= ln[0]['s'] * .5
    return w


def wrap(p, W):
    lines, cur, i = [], [], 0
    while i < len(p):
        j = i + 1
        while j < len(p) and not p[j]['brk']: j += 1
        g = p[i:j]
        if cur and width(cur + [x for x in g if True][:len(g) - (1 if g[-1]['k'] == 'sp' else 0)]) > W:
            while cur and cur[-1]['k'] == 'sp': cur.pop()
            lines.append(cur); cur = []
            while g and g[0]['k'] == 'sp': g = g[1:]
        cur = cur + g; i = j
    while cur and cur[-1]['k'] == 'sp' and len(cur) > 1: cur.pop()
    lines.append(cur)
    return lines


def layout(b, size, ST):
    W = b['x1'] - b['x']
    out = []
    for p in tokens(b, size, ST):
        L = wrap(p, W); w = W
        if len(L) > 1 and not b.get('loose'):           # 末行太短：整体略收窄，使末行至少四字
            for k in range(1, 9):
                if width(L[-1]) >= size * 4: break
                L2 = wrap(p, W - size * .5 * k)
                if len(L2) > len(L): break
                L, w = L2, W - size * .5 * k
        for i, l in enumerate(L): out.append((l, w, i == len(L) - 1))
    return out


def nmax(b):
    y = b['y']
    return round((y[1] - y[0]) / b['lh']) + 1 if isinstance(y, list) else b.get('max_lines', 99)


def rrect(img, box, r, fill, corners):
    x0, y0, x1, y1 = box
    X0, Y0, X1, Y1 = math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1)
    S = 4
    m = Image.new('L', ((X1 - X0) * S, (Y1 - Y0) * S))
    ImageDraw.Draw(m).rounded_rectangle([(x0 - X0) * S, (y0 - Y0) * S, (x1 - X0) * S - 1, (y1 - Y0) * S - 1], r * S, 255, corners=corners)
    img.paste(hexc(fill), (X0, Y0), m.resize((X1 - X0, Y1 - Y0), Image.LANCZOS))


def draw_line(img, ln, x, base, W, last, b, orig=None):
    d = ImageDraw.Draw(img)
    just = 0
    x += clone(ln[0], 'pre')
    slots = set()
    if b.get('justify', True) and not last and b.get('align', 'left') == 'left':
        slack = W - width(ln)
        for i in range(1, len(ln)):
            a, pv = ln[i], ln[i - 1]
            if a['brk'] or (a['k'] == 'cjk' and pv['k'] == 'cjk') or a['k'] == 'sp': slots.add(i)
        if slots and 0 < slack <= len(slots) * .05 * ln[0]['s']: just = slack / len(slots)
    pos = []
    for i, a in enumerate(ln):
        if i: x += a['gap'] + (just if i in slots else 0)
        if not i and a['t'] in tuple(OPEN) and not a['off']: x -= a['s'] * .5
        x += a['pre'] if i else a['pre'] and max(a['pre'] - a['st'].get('ml', 0), 0) * (a['st'].get('pad', 0) > 4)
        pos.append(x)
        x += a['w'] + a['post']
    i = 0
    while i < len(ln):                                  # 底色
        j = i
        while j + 1 < len(ln) and ln[j + 1]['run'] == ln[i]['run']: j += 1
        st = ln[i]['st']
        if st.get('bg'):
            a, z = ln[i], ln[j]
            first, end = a['pre'] > 0 or st.get('pad', 0) == 0 or st.get('clone', False), z['post'] > 0 or st.get('pad', 0) == 0 or st.get('clone', False)
            p = st.get('pad', 0)
            zw = z['w'] - (z['s'] * .5 if z['t'] in tuple(CLOSE) and z['w'] > z['s'] * .6 and (not end or not p and j == len(ln) - 1) else 0)
            box = [pos[i] - (p if first else min(p, 4)), base - st['up'], pos[j] + zw + (p if end else min(p, 4)), base + st['down']]
            if not i and a['t'] in tuple(OPEN) and not first: box[0] += a['s'] * .5 - a['off']
            if not p and j + 1 < len(ln) and ln[j + 1]['st'].get('bg') and not ln[j + 1]['st'].get('pad', 0): box[2] = pos[j + 1]
            rrect(img, box, st.get('r', 0), st['bg'], (first, end, end, first))
            if st.get('ul'): d.rectangle([box[0], box[3] - 3, box[2], box[3]], fill=hexc(st['ul']))
        i = j + 1
    for a, px in zip(ln, pos):
        if a['k'] == 'sp': continue
        if a['k'] == 'img':
            v = a['box']; img.paste(orig.crop(v[:4]), (round(px), round(base) - (v[4] - v[1]))); continue
        c = hexc(a['col'])
        if a['k'] == 'dash':
            s = a['s']; th = s * {'bold': .1, 'medium': .075}.get(a['st'].get('weight', b.get('weight', 'regular')), .06)
            rrect(img, [px + s * .1, base - s * .36 - th / 2, px + s * 1.9, base - s * .36 + th / 2], 0, a['col'], None)
        elif a['k'] == 'sup':
            up = a['st'].get('up', STYLES['hl']['up'] - 3)
            d.text((px, base - up + a['s'] * .74), a['t'], font=a['f'], fill=c, anchor='ls')
        else:
            d.text((px - a['off'], base), a['t'], font=a['f'], fill=c, anchor='ls')
    return x


def erase_grid(img, orig, r):
    """r=[x0,y0,x1,y1]（不含 x1,y1）。白底抹字，同时把横贯整块的网格线/坐标轴补回来"""
    x0, y0, x1, y1 = r
    img.paste((255, 255, 255), (x0, y0, x1, y1))
    for dirn in 'hv':
        for i in range(*((y0, y1) if dirn == 'h' else (x0, x1))):
            a, z = ((x0 - 1, i), (x1, i)) if dirn == 'h' else ((i, y0 - 1), (i, y1))
            a = orig.getpixel(a); z = orig.getpixel(z)
            if a == z != (255, 255, 255) and max(a) - min(a) < 12:
                img.paste(a, (x0, i, x1, i + 1) if dirn == 'h' else (i, y0, i + 1, y1))


def redraw_line(img, l):
    """l={p:[x0,y0,x1,y1],w,color,clip:[矩形…]}：被抹掉的折线只在 clip 内重画"""
    S = 8
    for c in l['clip']:
        x0, y0, x1, y1 = c
        m = Image.new('L', ((x1 - x0) * S, (y1 - y0) * S))
        ax, ay, bx, by = l['p']
        n = math.hypot(bx - ax, by - ay); ux, uy = (by - ay) / n * l['w'] / 2, (ax - bx) / n * l['w'] / 2
        q = [(ax + ux, ay + uy), (bx + ux, by + uy), (bx - ux, by - uy), (ax - ux, ay - uy)]
        ImageDraw.Draw(m).polygon([((x + .5 - x0) * S, (y + .5 - y0) * S) for x, y in q], 255)
        img.paste(hexc(l['color']), (x0, y0), m.resize((x1 - x0, y1 - y0), Image.BOX))


def rotated(img, b, ST):
    """单行旋转文字。rot={deg,right,top} 墨迹右上角对齐，或 {deg,cx,cy} 墨迹居中"""
    S, r = 4, b['rot']
    bb = {**b, 'x': 0, 'x1': 99999, 'color': '#000000'}
    l, w, _ = layout(bb, b['size'] * S, ST)[0]
    p = b['size'] * S
    t = Image.new('RGB', (round(width(l) + 2 * p), round(3 * p)), (255, 255, 255))
    draw_line(t, l, p, 2 * p, w, True, bb)
    m = t.convert('L').point(lambda v: 255 - v).rotate(r['deg'], Image.BICUBIC, expand=True)
    x0, y0, x1, y1 = m.getbbox(); m = m.crop((x0, y0, x1, y1))
    fw, fh = m.width / S, m.height / S
    X, Y = (r['right'] - fw, r['top']) if 'right' in r else (r['cx'] - fw / 2, r['cy'] - fh / 2)
    ox, oy = round((X - math.floor(X)) * S), round((Y - math.floor(Y)) * S)
    c = Image.new('L', ((m.width + ox + S - 1) // S * S, (m.height + oy + S - 1) // S * S)); c.paste(m, (ox, oy))
    img.paste(hexc(b.get('color', '#141413')), (math.floor(X), math.floor(Y)), c.resize((c.width // S, c.height // S), Image.BOX))


def main():
    src, sp, out = sys.argv[1:4]
    info = '--info' in sys.argv
    spec = json.load(open(sp))
    ST = {k: dict(v) for k, v in STYLES.items()}
    for k, v in spec.get('styles', {}).items(): ST[k] = {**ST.get(k, {}), **v}
    orig = Image.open(src).convert('RGB'); img = orig.copy(); d = ImageDraw.Draw(img)
    for e in spec.get('erase', []): d.rectangle(e[:4], fill=hexc(e[4]))
    for r in spec.get('erase_grid', []): erase_grid(img, orig, r)
    for l in spec.get('lines', []): redraw_line(img, l)
    for p in spec.get('paste', []): img.paste(orig.crop(p['from']), tuple(p['to']))
    gs = {}
    for g, r in spec.get('groups', {}).items():
        bl = [b for b in spec['blocks'] if b.get('group') == g]
        s = r['max']
        while s > r['min'] and any(len(layout(b, s, ST)) > nmax(b) for b in bl): s -= .5
        gs[g] = s
    if info: print(gs)
    for b in spec['blocks']:
        if 'rot' in b: rotated(img, b, ST); continue
        size = b.get('size') or gs[b['group']]
        L = layout(b, size, ST); m = len(L); n = nmax(b)
        if m > n: print('行数超出', m, '>', n, parse(b)[0][0][:20])
        y, lh, hs = b['y'], b.get('lh', 0), 0
        if isinstance(y, list):
            span = y[1] - y[0]
            if m > 1 and m != n: lh = min(lh * b.get('stretch', 1.16), span / (m - 1)) if m < n else span / (m - 1)
            elif m == n and m > 1: lh = span / (m - 1)
            rest = span - (m - 1) * lh
            hs = rest * .4 if 'head' in b else 0
            y = y[0] + rest * (.5 if 'head' in b or b.get('mid', True) else 0)
        if 'head' in b:
            h = {**{k: b[k] for k in ('x', 'x1')}, 'size': size, 'color': '#3d3d3a', **b['head']}
            for l, w, la in layout(h, h['size'], ST): draw_line(img, l, h['x'], h['y'] + hs, w, True, h)
        for i, (l, w, la) in enumerate(L):
            if not l: continue
            x, wd = b['x'], width(l)
            if b.get('align') == 'center': x = (b['x'] + b['x1'] - wd) / 2
            elif b.get('align') == 'right': x = b['x1'] - wd
            if wd > b['x1'] - b['x'] + 1: print('超宽', round(wd), l[0]['t'], l[-1]['t'])
            draw_line(img, l, x, y + i * lh, w, la, b, orig)
        if info: print(f'{m}/{n}行 size {size} lh {lh:.1f}', (parse(b)[0][0] or '')[:16])
    img.save(out)


if __name__ == '__main__':
    main()
