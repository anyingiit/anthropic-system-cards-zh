"""Build the Chinese HTML edition from units + translations.

usage: build_html.py out.html [all.zh.json]
Reconstructs document flow: headings, paragraphs, lists, tables, captions,
footnotes, TOC, and images (translated versions when present).
"""
import base64, io, json, re, os, sys, html as H
from PIL import Image
from collections import defaultdict

W = '/mnt/project-files/opus55-zh/work'
OUT = sys.argv[1]
TR = sys.argv[2] if len(sys.argv) > 2 else f'{W}/trans/all.zh.json'

units = json.load(open(f'{W}/units.json'))
# images were appended after the text of their page; move each before the first unit below it
_imgs = [u for u in units if u['kind'] == 'image']
units = [u for u in units if u['kind'] != 'image']
for im in _imgs:
    pos = next((i for i, u in enumerate(units) if u['page'] == im['page'] and u['bbox'][1] > im['bbox'][1]), None)
    if pos is None:
        pos = max((i + 1 for i, u in enumerate(units) if u['page'] <= im['page']), default=0)
    units.insert(pos, im)

zh = json.load(open(TR)) if os.path.exists(TR) else {}
auto = json.load(open(f'{W}/trans/auto.json')) if os.path.exists(f'{W}/trans/auto.json') else {}
byid = {u['id']: u for u in units}

# split merged cross-page translations back out
for u in units:
    t = zh.get(u['id'])
    if u.get('cont_to') and t and '⟦P⟧' in t:
        a, b = t.split('⟦P⟧', 1)
        zh[u['id']] = a.strip()
        zh[u['cont_to']] = b.strip()


def text(u):
    t = zh.get(u['id']) or auto.get(u['id']) or u['text']
    return t.replace('⟦P⟧', '')


IMGDIR_ZH = f'{W}/v2/images/zh'
IMGDIR_OR = f'{W}/images/orig'
imgmeta = json.load(open(f'{W}/images/meta.json'))
img_by_page = defaultdict(list)
for m in imgmeta:
    img_by_page[m['page']].append(m)


def img_src(page, idx):
    cands = img_by_page.get(page, [])
    if idx < len(cands):
        n = cands[idx]['name']
        p = f'{IMGDIR_ZH}/{n}' if os.path.exists(f'{IMGDIR_ZH}/{n}') else f'{IMGDIR_OR}/{n}'
        im = Image.open(p)
        if im.mode == 'RGBA':
            bg = Image.new('RGB', im.size, (255, 255, 255)); bg.paste(im, mask=im.split()[3]); im = bg
        buf = io.BytesIO()
        im.convert('RGB').quantize(256, method=Image.Quantize.FASTOCTREE).save(buf, 'PNG', optimize=True)
        return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
    return None


# ---- assemble blocks in reading order
blocks = []
for u in units:
    if u.get('cont_of'):
        # merge continuation into previous block
        for b in reversed(blocks):
            if b.get('uid') == u['cont_of']:
                b['html'] += text(u)
                break
        continue
    k = u['kind']
    if k == 'image':
        src = img_src(u['page'], u.get('idx', 0))
        blocks.append(dict(kind='image', page=u['page'], src=src, uid=u['id']))
    elif k == 'cell':
        blocks.append(dict(kind='cell', page=u['page'], uid=u['id'], u=u, html=text(u)))
    else:
        blocks.append(dict(kind=k, page=u['page'], uid=u['id'], html=text(u), u=u))

# group cells into tables
out = []
i = 0
while i < len(blocks):
    b = blocks[i]
    if b['kind'] == 'cell':
        tid = b['u']['table']
        cells = []
        while i < len(blocks) and blocks[i]['kind'] == 'cell' and blocks[i]['u']['table'] == tid:
            cells.append(blocks[i]); i += 1
        out.append(dict(kind='table', page=cells[0]['page'], cells=cells))
        continue
    out.append(b); i += 1

# group consecutive list items
res = []
for b in out:
    if b['kind'] == 'li':
        mk = b['u'].get('marker') or ''
        ordered = bool(re.match(r'^\(?[\d]', mk))
        if res and res[-1]['kind'] == 'ul' and res[-1]['ordered'] == ordered:
            res[-1]['items'].append(b)
        else:
            res.append(dict(kind='ul', ordered=ordered, items=[b], page=b['page']))
    else:
        res.append(b)

# ---- render
parts = []
toc_rows = []
seen_pages = set()
anchors = {}

_m = []
for b in res:
    if (_m and b['kind'].startswith('h') and _m[-1]['kind'] == b['kind'] and _m[-1]['page'] == b['page']
            and not re.match(r'^\s*(<b>)?\s*\d+(\.\d+)*\s', b['html'])):
        _a, _b = re.sub(r'</b>\s*$', '', _m[-1]['html']).rstrip(), re.sub(r'^\s*<b>', '', b['html']).lstrip()
        _m[-1]['html'] = _a + (' ' if _a[-1:].isascii() and _b[:1].isascii() else '') + _b
        continue
    _m.append(b)
res = [b for b in _m if not (b['kind'].startswith('h') and re.sub(r'<[^>]+>', '', b['html']).strip() == 'anthropic.com')]
for b in res:
    p = b['page']
    pg = ''
    if p not in seen_pages:
        seen_pages.add(p)
        pg = f'<span class="pm" id="p{p}" data-p="{p}"></span>'
    k = b['kind']
    if k == 'toc':
        t = b['html']
        m = re.match(r'^\s*((?:\d+\.)*\d+)?\s*(.*?)\s*(\d+)\s*$', re.sub(r'<[^>]+>', '', t))
        if m:
            num, title, pageno = m.group(1) or '', m.group(2), m.group(3)
            lvl = num.count('.') + 1 if num else 1
            pass
        continue
    if k.startswith('h') and k[1:].isdigit():
        lvl = int(k[1])
        plain = re.sub(r'<[^>]+>', '', b['html']).strip()
        m = re.match(r'^((?:\d+\.)*\d+)\s', plain)
        aid = 'sec-' + (m.group(1) if m else re.sub(r'\W+', '-', plain)[:30])
        anchors[m.group(1) if m else plain] = aid
        if lvl <= 4:
            toc_rows.append((lvl, m.group(1) if m else '', plain[m.end():] if m else plain, str(p)))
        inner = re.sub(r'^<b>(.*)</b>$', r'\1', b['html'].strip())
        parts.append(f'{pg}<h{lvl} id="{aid}">{inner}</h{lvl}>')
        if aid == 'sec-2.2':
            parts.append('<div class="note"><b>译注：</b>Claude 的安全机制不允许它翻译本节（2.2 节，原文第 16–33 页），因此本节译文由项目发起人使用 GPT-6 Astra 翻译提供，经脚本做格式与术语检查后排入，未经 Claude 阅读或审校。</div>')
    elif k == 'p':
        parts.append(f'{pg}<p>{b["html"]}</p>')
    elif k == 'code':
        parts.append(f'{pg}<p class="code">{b["html"]}</p>')
    elif k == 'caption':
        parts.append(f'{pg}<p class="cap">{b["html"]}</p>')
    elif k == 'footnote':
        parts.append(f'{pg}<p class="fn">{b["html"]}</p>')
    elif k == 'ul':
        tag = 'ol' if b['ordered'] else 'ul'
        items = ''.join(f'<li>{x["html"]}</li>' for x in b['items'])
        parts.append(f'{pg}<{tag}>{items}</{tag}>')
    elif k == 'image':
        if b['src']:
            parts.append(f'{pg}<figure><img src="{b["src"]}" alt=""></figure>')
    elif k == 'table':
        cells = b['cells']
        nrow = max(c['u']['row'] + max(1, c['u']['rowspan']) for c in cells)
        grid = [[None] * 32 for _ in range(nrow + 1)]
        rows = defaultdict(list)
        for c in cells:
            rows[c['u']['row']].append(c)
        trs = []
        occupied = set()
        for r in sorted(rows):
            tds = []
            for c in sorted(rows[r], key=lambda c: c['u']['col']):
                cu = c['u']
                rs, cs = max(1, cu['rowspan']), max(1, cu['colspan'])
                if (r, cu['col']) in occupied:
                    continue
                for rr in range(r, r + rs):
                    for cc in range(cu['col'], cu['col'] + cs):
                        occupied.add((rr, cc))
                attr = ''
                if rs > 1: attr += f' rowspan="{rs}"'
                if cs > 1: attr += f' colspan="{cs}"'
                if cu.get('align') and cu['align'] != 'left':
                    attr += f' style="text-align:{cu["align"]}"'
                tag = 'th' if r == 0 else 'td'
                tds.append(f'<{tag}{attr}>{c["html"]}</{tag}>')
            trs.append('<tr>' + ''.join(tds) + '</tr>')
        parts.append(f'{pg}<div class="tw"><table>' + ''.join(trs) + '</table></div>')

# TOC html with links where we can resolve the section number
toc_html = []
for lvl, num, title, pageno in toc_rows:
    aid = anchors.get(num)
    label = f'{num} {title}'.strip()
    link = f'<a href="#{aid}">{H.escape(label)}</a>' if aid else H.escape(label)
    toc_html.append(f'<div class="t t{min(lvl,4)}">{link}<span class="d"></span><span class="pn">{pageno}</span></div>')

CSS = '''
:root{--bg:#fff;--fg:#1a1a1a;--mut:#666;--line:#ddd;--code:#188038;--link:#1155cc;--th:#141413;--row:#f6f5f2;--accent:#c96442}
:root:not([data-theme="light"]){}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#141413;--fg:#e8e6e1;--mut:#9a968c;--line:#35332e;--code:#6cc06c;--link:#8ab4f8;--th:#2a2825;--row:#1d1b19}}
:root[data-theme="dark"]{--bg:#141413;--fg:#e8e6e1;--mut:#9a968c;--line:#35332e;--code:#6cc06c;--link:#8ab4f8;--th:#2a2825;--row:#1d1b19}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font-family:"Noto Serif CJK SC","Noto Serif SC",Lora,Georgia,"Songti SC",serif;font-size:17px;line-height:1.85;-webkit-text-size-adjust:100%}
.wrap{max-width:46rem;margin:0 auto;padding:3rem 16px 6rem}
h1,h2,h3,h4{font-family:"Noto Sans CJK SC","Noto Sans SC",Poppins,-apple-system,sans-serif;font-weight:600;line-height:1.35;margin:2.2em 0 .7em}
h1{font-size:1.75rem;margin-top:3rem;padding-top:1.5rem;border-top:1px solid var(--line)}
h2{font-size:1.35rem}h3{font-size:1.13rem;color:var(--mut)}h4{font-size:1rem;color:var(--mut)}
h1:first-of-type{border:0;margin-top:0}
p{margin:0 0 1.1em}
a{color:var(--link);text-decoration:underline;text-underline-offset:2px}
code,.code{font-family:"Roboto Mono",ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.88em;color:var(--code);word-break:break-all}
.cap{font-size:.86rem;color:var(--mut);line-height:1.65;margin:-.4em 0 2em}
.fn{font-size:.82rem;color:var(--mut);line-height:1.6;border-top:1px solid var(--line);padding-top:.6em;margin-top:1.5em}
sup{font-size:.7em;vertical-align:super;line-height:0}
ul,ol{margin:0 0 1.2em;padding-left:1.6em}li{margin-bottom:.5em}
figure{margin:2em 0;text-align:center}
img{max-width:100%;height:auto;border-radius:4px}
.tw{overflow-x:auto;margin:1.8em 0;-webkit-overflow-scrolling:touch}
table{border-collapse:collapse;width:100%;font-size:.86rem;font-family:"Noto Sans CJK SC","Noto Sans SC",sans-serif;line-height:1.5}
th,td{border:1px solid var(--line);padding:.5em .7em;vertical-align:top;text-align:left}
thead th,tr:first-child th{background:var(--th);color:#fff;font-weight:600}
tbody tr:nth-child(even){background:var(--row)}
.pm{display:block;height:0;overflow:visible;position:relative}
.pm::after{content:attr(data-p);position:absolute;right:calc(100% + 1.2rem);font-size:.68rem;color:var(--mut);font-family:system-ui,sans-serif;opacity:.5}
@media(max-width:60rem){.pm::after{display:none}}
#toc{margin:2em 0 4em;font-family:"Noto Sans CJK SC","Noto Sans SC",sans-serif;font-size:.92rem;line-height:1.5}
#toc .t{display:flex;align-items:baseline;gap:.4em;margin:.32em 0}
#toc .t1{font-weight:600;margin-top:.9em}
#toc .t2{padding-left:1.2em}#toc .t3{padding-left:2.4em;font-size:.88rem}#toc .t4{padding-left:3.6em;font-size:.85rem}
#toc .d{flex:1;border-bottom:1px dotted var(--line);transform:translateY(-.22em)}
#toc .pn{color:var(--mut);font-variant-numeric:tabular-nums;font-size:.85rem}
#toc a{color:inherit;text-decoration:none}#toc a:hover{color:var(--link);text-decoration:underline}
.ttl{text-align:left;margin:0 0 4rem;padding-bottom:2rem;border-bottom:1px solid var(--line)}
.ttl .k{font-family:"Noto Sans CJK SC",sans-serif;font-size:.8rem;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);margin-bottom:1rem}
.ttl h1{font-size:2.4rem;border:0;padding:0;margin:0 0 1rem;line-height:1.25}
.ttl .m{color:var(--mut);font-size:.95rem}
.note{background:var(--row);border-left:3px solid var(--accent);padding:1em 1.2em;margin:2em 0;font-size:.9rem;line-height:1.7;color:var(--mut)}
.note b{color:var(--fg)}
@media(max-width:40rem){body{font-size:16px}.wrap{padding:2rem 16px 4rem}.ttl h1{font-size:1.9rem}h1{font-size:1.5rem}}
'''

doc = f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Claude Opus 5.5 系统卡</title>
<meta name="description" content="Anthropic《Claude Opus 5.5 系统卡》简体中文译本">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header class="ttl">
<div class="k">System Card</div>
<h1>Claude Opus 5.5 系统卡</h1>
<div class="m">Anthropic · 2026 年 9 月 22 日 · 简体中文译本</div>
</header>
<div class="note"><b>关于本译本：</b>本文译自 Anthropic 公开发布的 <i>Claude Opus 5.5 System Card</i>，由 Claude Opus 5.5 翻译并经多轮交叉校对；其中 2.2 节（化学与生物风险评估）涉及的内容触发了 Claude 的安全机制，无法由 Claude 翻译，因此改由项目发起人使用 GPT-6 Astra 翻译。该节存在以下风险：①翻译质量可能下降，它没有经过其余部分采用的多轮交叉审校，Claude 也未阅读其译文，误译、漏译或数字错误不会被发现；②排版质量可能下降，该节页面和 5 张图只经过脚本检查，没有经过逐页人工比对版式；③翻译风格可能变化，它由另一个模型翻译，行文风格、措辞习惯和术语可能与其他章节不一致；④其他风险，例如与上下文章节的交叉引用表述不统一，以及 3 处原文数字未能在译文中自动核对到。阅读该节时请对照英文原版。译文力求与原文逐页对应；模型名、基准测试名、机构名及参考文献保留英文。如与原文有出入，以英文原版为准。左侧灰色数字为原版页码。</div>
<nav id="toc">{''.join(toc_html)}</nav>
{''.join(parts)}
</div>
</body>
</html>
'''
open(OUT, 'w').write(doc)
print('wrote', OUT, len(doc), 'bytes;', len(res), 'blocks,', len(toc_rows), 'toc rows')
