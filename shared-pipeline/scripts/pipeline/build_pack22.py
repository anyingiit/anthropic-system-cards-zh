"""Build a card's section-2.2 self-translate pack mechanically (no model reads the 2.2 / blocked text).
usage: build_pack22.py <key> -> /mnt/project-files/<key>-zh/out/<key>_2.2_翻译资源包.zip"""
import json, re, os, shutil, csv, sys, html
K = sys.argv[1]
S = '/mnt/project-files/shared-zh'
W = f'/mnt/project-files/{K}-zh/work'
NAME = f'{K}_2.2_翻译资源包'
OUT = f'/home/user/pack22/{NAME}'
shutil.rmtree(OUT, ignore_errors=True)
for d in ('source', 'translate', 'figures', 'reference', 'tools'):
    os.makedirs(f'{OUT}/{d}')
U = json.load(open(f'{W}/units.json')); byid = {u['id']: u for u in U}
ex = json.load(open(f'{W}/excluded.json'))
plain = lambda t: html.unescape(re.sub(r'<[^>]+>', '', t))
def full(u):
    t = u['text']
    while u.get('cont_to'):
        u = byid[u['cont_to']]; t += ' ⟦P⟧ ' + u['text']
    return t
ok = lambda u: u['kind'] not in ('image', 'toc', 'code') and not u.get('cont_of') and re.search(r'[A-Za-z]{2,}', plain(u['text']))
ids22 = [i for i in ex['excluded_2_2'] if ok(byid[i])]
blocked = [i for i in ex.get('blocked', []) if ok(byid[i])]
with open(f'{OUT}/source/2_2_source.txt', 'w') as s, open(f'{OUT}/translate/2_2_zh.txt', 'w') as t, \
        open(f'{OUT}/source/2_2_units.tsv', 'w', newline='') as tv:
    w = csv.writer(tv, delimiter='\t', lineterminator='\n')
    w.writerow(['id', 'kind', 'page', 'bbox_pt', 'has_page_break', 'part', 'text'])
    for part, ids in (('2.2', ids22), ('其他', blocked)):
        for i in ids:
            u = byid[i]; x = full(u)
            s.write(f'@@ {i} | {u["kind"]} | p{u["page"]}\n{x}\n\n')
            t.write(f'@@ {i} | {u["kind"]} | p{u["page"]}\n#EN: {x}\n\n\n')
            w.writerow([i, u['kind'], u['page'], ','.join(f'{v:.1f}' for v in u['bbox']), 'yes' if '⟦P⟧' in x else '', part, x])
pages22 = sorted({byid[i]['page'] for i in ex['excluded_2_2']})
meta = json.load(open(f'{W}/images/meta.json'))
I = f'/home/user/cards/{K}/images'
figs = [m for m in meta if m['page'] in pages22 and not os.path.exists(f'{W}/images/zh/{m["name"]}')]
for m in figs:
    n = m['name'][:-4]
    shutil.copy(f'{I}/orig/{n}.png', f'{OUT}/figures/{n}.orig.png')
    if os.path.exists(f'{I}/annot/{n}.png'):
        shutil.copy(f'{I}/annot/{n}.png', f'{OUT}/figures/{n}.ids.png')
    else:
        os.system(f'python3 /home/user/tools/annotate.py {I}/orig/{n}.png {I}/ocr/{n}.json {OUT}/figures/{n}.ids.png >/dev/null 2>&1')
    ocr = json.load(open(f'{I}/ocr/{n}.json'))['lines']
    with open(f'{OUT}/figures/{n}.labels.tsv', 'w', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n'); w.writerow(['ids', 'en_ocr', 'zh', 'rot'])
        for l in ocr: w.writerow([l['id'], l['t'], '', l.get('rot', 0)])
shutil.copy(f'{S}/glossary_all.tsv', f'{OUT}/reference/glossary.tsv')
shutil.copy(f'{S}/style_guide.md', f'{OUT}/reference/style_guide.md')
shutil.copy('/mnt/project-files/opus55-zh/work/v2/pack22/validate.py', f'{OUT}/tools/validate.py')
title = json.load(open(f'{S}/cards_zh.json'))[K]
h22 = next(plain(byid[i]['text']) for i in ex['excluded_2_2'] if byid[i]['kind'].startswith('h'))
bl_pages = sorted({byid[i]['page'] for i in blocked})
rd = open('/mnt/project-files/opus55-zh/work/v2/pack22/README.md').read()
rd = rd.replace('Claude Opus 5.5 系统卡', title)
rd = rd.replace('这一节（2.2 CB evaluations，原文第 16–33 页）', f'这一节（2.2 节，原文第 {pages22[0]}–{pages22[-1]} 页）')
rd = re.sub(r'共 \d+ 个条目', f'共 {len(ids22) + len(blocked)} 个条目', rd)
rd = re.sub(r'本节 \d+ 张图', f'本节 {len(figs)} 张图', rd).replace('5 个 `figures', f'{len(figs)} 个 `figures').replace('重绘 5 张图', f'重绘 {len(figs)} 张图')
rd = rd.replace('@@ u00251 | h3 | p16\n#EN: 2.2.1 What we measured', f'@@ {ids22[1]} | {byid[ids22[1]]["kind"]} | p{byid[ids22[1]]["page"]}\n#EN: …')
if blocked:
    rd = rd.replace('## 一、正文怎么填', f'> 除 2.2 节的 {len(ids22)} 条外，文件末尾还有 {len(blocked)} 条散落在其他章节（原文第 {"、".join(map(str, bl_pages))} 页）的段落，'
                    '它们同样涉及化学与生物风险，Claude 无法翻译，填写方法相同；`source/2_2_units.tsv` 的 part 列标为「其他」。\n\n## 一、正文怎么填')
if not figs:
    rd = re.sub(r'## 四、图片怎么填.*?(?=## 五)', '## 四、图片\n\n本节没有需要翻译的图片。\n\n', rd, flags=re.S)
open(f'{OUT}/README.md', 'w').write(rd)
os.makedirs(f'/mnt/project-files/{K}-zh/out', exist_ok=True)
zp = shutil.make_archive(f'/mnt/project-files/{K}-zh/out/{NAME}', 'zip', '/home/user/pack22', NAME)
print(K, '2.2 units', len(ids22), 'blocked', len(blocked), 'figures', [m['name'] for m in figs], zp)
