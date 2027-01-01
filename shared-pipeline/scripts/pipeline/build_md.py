"""Build the Chinese Markdown edition from units + translations.

usage: build_md.py out.md [all.zh.json]
"""
import json, shutil, re, os, sys
from collections import defaultdict

K = sys.argv[1]
W = f'/mnt/project-files/{K}-zh/work'
OUT = sys.argv[2]
TR = sys.argv[3] if len(sys.argv) > 3 else f'{W}/trans/render.json'
sys.path.insert(0, '/mnt/project-files/shared-zh/pipeline')
from cardmeta import meta, load_units, fold_added_cells
M = meta(K)

units = load_units(K)
# images were appended after the text of their page; move each before the first unit below it
_imgs = [u for u in units if u['kind'] == 'image']
units = [u for u in units if u['kind'] != 'image']
for im in _imgs:
    pos = next((i for i, u in enumerate(units) if u['page'] == im['page'] and u['bbox'][1] > im['bbox'][1]), None)
    if pos is None:
        pos = max((i + 1 for i, u in enumerate(units) if u['page'] <= im['page']), default=0)
    units.insert(pos, im)

zh = json.load(open(TR)) if os.path.exists(TR) else {}
fold_added_cells(units, zh)
auto = json.load(open(f'{W}/trans/auto.json')) if os.path.exists(f'{W}/trans/auto.json') else {}

for u in units:
    t = zh.get(u['id'])
    if u.get('cont_to') and t and '⟦P⟧' in t:
        a, b = t.split('⟦P⟧', 1)
        zh[u['id']] = a.strip(); zh[u['cont_to']] = b.strip()

imgmeta = json.load(open(f'{W}/images/meta.json'))
img_by_page = defaultdict(list)
for m in imgmeta:
    img_by_page[m['page']].append(m)


def raw(u):
    # an explicit "" in zh (render override) suppresses the unit; only a missing id falls back
    t = zh[u['id']] if u['id'] in zh else (auto.get(u['id']) or u['text'])
    return t.replace('⟦P⟧', '')


def md(s, cell=False):
    """inline HTML -> markdown"""
    s = re.sub(r'<a href="([^"]*)">(.*?)</a>', lambda m: f'[{m.group(2)}]({m.group(1)})', s, flags=re.S)
    s = re.sub(r'<b>(.*?)</b>', lambda m: f'**{m.group(1).strip()}**' if m.group(1).strip() else '', s, flags=re.S)
    s = re.sub(r'<i>(.*?)</i>', lambda m: f'*{m.group(1).strip()}*' if m.group(1).strip() else '', s, flags=re.S)
    s = re.sub(r'<code>(.*?)</code>', lambda m: f'`{m.group(1)}`', s, flags=re.S)
    s = re.sub(r'<sup>(.*?)</sup>', lambda m: f'[^{m.group(1)}]' if m.group(1).strip().isdigit() else f'^{m.group(1)}', s, flags=re.S)
    s = s.replace('<br>', '<br>' if cell else '\n')
    s = re.sub(r'<[^>]+>', '', s)
    s = s.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&#39;', "'").replace('&quot;', '"')
    s = re.sub(r'[ \t]+', ' ', s).strip()
    if cell:
        s = s.replace('|', '\\|').replace('\n', '<br>')
    return s


blocks = []
for u in units:
    if u.get('cont_of'):
        for b in reversed(blocks):
            if b.get('uid') == u['cont_of']:
                b['t'] += raw(u); break
        continue
    t = raw(u)
    if u['kind'] in ('cell', 'image') or t.strip():
        blocks.append(dict(kind=u['kind'], page=u['page'], uid=u['id'], t=t, u=u))

out = []
i = 0
grouped = []
while i < len(blocks):
    b = blocks[i]
    if b['kind'] == 'cell':
        tid = b['u']['table']
        cells = []
        while i < len(blocks) and blocks[i]['kind'] == 'cell' and blocks[i]['u']['table'] == tid:
            cells.append(blocks[i]); i += 1
        grouped.append(dict(kind='table', page=cells[0]['page'], cells=cells))
        continue
    grouped.append(b); i += 1

lines = [f"# {M['title_zh']}", '',
         f"Anthropic · {M['date_zh']} · 简体中文译本", '',
         '> ' + M['about'].replace('<i>', '*').replace('</i>', '*').replace('&amp;', '&') + '`<!-- p.N -->` 注释标记原版页码。', '']
seen = set()
prev_h = None
footnotes = []
for b in grouped:
    p = b['page']
    if p not in seen:
        seen.add(p)
        lines.append(f'<!-- p.{p} -->')
    k = b['kind']
    if k == 'toc':
        continue
    if k == 'table':
        cells = b['cells']
        rows = defaultdict(dict)
        maxcol = 0
        occupied = set()
        for c in sorted(cells, key=lambda c: (c['u']['row'], c['u']['col'])):
            cu = c['u']
            r, col = cu['row'], cu['col']
            rs, cs = max(1, cu['rowspan']), max(1, cu['colspan'])
            while (r, col) in occupied:
                col += 1
            for rr in range(r, r + rs):
                for cc in range(col, col + cs):
                    occupied.add((rr, cc))
            rows[r][col] = md(c['t'], cell=True)
            maxcol = max(maxcol, col + cs)
        ridx = sorted(rows)
        if not ridx:
            continue
        def row_line(r):
            return '| ' + ' | '.join(rows[r].get(c, '') for c in range(maxcol)) + ' |'
        lines.append('')
        lines.append(row_line(ridx[0]))
        lines.append('|' + '---|' * maxcol)
        for r in ridx[1:]:
            lines.append(row_line(r))
        lines.append('')
        continue
    t = md(b['t'])
    if not t and k != 'image':
        continue
    if t.strip('* ') == 'anthropic.com' and k.startswith('h'):
        continue
    # heading split over two lines in the PDF: append the unnumbered second part to the previous heading
    if (k.startswith('h') and k[1:].isdigit() and not re.match(r'^\**\s*\d+(\.\d+)*\s', t)
            and prev_h and prev_h[0] == k and prev_h[1] == b.get('page') and lines and lines[prev_h[2]].startswith('#')):
        nxt = t.strip('*')
        lines[prev_h[2]] += (' ' if lines[prev_h[2]][-1:].isascii() and nxt[:1].isascii() else '') + nxt
        continue
    if k.startswith('h') and k[1:].isdigit():
        prev_h = (k, b.get('page'), len(lines) + 1)
    else:
        prev_h = None
    if k.startswith('h') and k[1:].isdigit():
        lines += ['', '#' * (int(k[1]) + 1) + ' ' + t.strip('*'), '']
        if M['note22'] and re.match(r'^2\.2 ', re.sub(r'<[^>]+>', '', t.strip('*'))):
            lines += ['> **译注：**' + M['note22'], '']
    elif k == 'li':
        mk = b['u'].get('marker') or '●'
        bullet = f'{mk.rstrip(".)")}. ' if re.match(r'^\(?\d', mk) else '  - ' if mk in ('o', '○') else '- '
        lines.append(bullet + t.replace('\n', ' '))
    elif k == 'caption':
        lines += ['', f'*{t}*', '']
    elif k == 'footnote':
        for t1 in re.split(r'\n(?=\[\^\d+\])', t):
            m = re.match(r'^\[\^(\d+)\]\s*(.*)$', t1, re.S)
            if m:
                footnotes.append(f'[^{m.group(1)}]: {m.group(2).strip()}')
            else:
                lines += ['', f'> {t1}', '']
    elif k == 'code':
        lines += ['', t, '']
    elif k == 'image':
        cands = img_by_page.get(p, [])
        idx = b['u'].get('idx', 0)
        if idx < len(cands):
            n = cands[idx]['name']
            src = f'{W}/images/zh/{n}' if os.path.exists(f'{W}/images/zh/{n}') else f'{W}/images/orig/{n}'
            os.makedirs(os.path.join(os.path.dirname(OUT), 'images'), exist_ok=True)
            shutil.copyfile(src, os.path.join(os.path.dirname(OUT), 'images', n))
            lines += ['', f'![](images/{n})', '']
    else:
        lines += ['', t, '']

if footnotes:
    lines += ['', '---', '', '## 脚注', ''] + footnotes

txt = re.sub(r'\n{3,}', '\n\n', '\n'.join(lines))
open(OUT, 'w').write(txt)
print('wrote', OUT, len(txt), 'bytes,', len(footnotes), 'footnotes')
