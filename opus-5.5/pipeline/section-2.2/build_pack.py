"""Build the section-2.2 hand-off pack mechanically (no model reads the 2.2 text)."""
import json, re, glob, os, shutil, csv
W = '/mnt/project-files/opus55-zh/work'
OUT = f'{W}/v2/pack22/opus55_2.2_翻译资源包'
shutil.rmtree(OUT, ignore_errors=True)
for d in ('source', 'translate', 'figures', 'reference', 'tools'):
    os.makedirs(f'{OUT}/{d}')
ids = json.load(open(f'{W}/v2/excluded.json'))['excluded_2_2']
U = {u['id']: u for u in json.load(open(f'{W}/units.json'))}
src = {}
for f in sorted(glob.glob(f'{W}/batches/b*.src.txt')):
    for m in re.finditer(r'^@@ (u\d+) \| (\w+) \| p(\d+)\n(.*)$', open(f).read(), re.M):
        src[m.group(1)] = (m.group(2), int(m.group(3)), m.group(4))
missing = [i for i in ids if i not in src]
# source + template
with open(f'{OUT}/source/2_2_source.txt', 'w') as s, open(f'{OUT}/translate/2_2_zh.txt', 'w') as t, \
        open(f'{OUT}/source/2_2_units.tsv', 'w', newline='') as tv:
    w = csv.writer(tv, delimiter='\t', lineterminator='\n')
    w.writerow(['id', 'kind', 'page', 'bbox_pt', 'has_page_break', 'text'])
    for i in ids:
        if i not in src:
            continue
        k, p, x = src[i]
        s.write(f'@@ {i} | {k} | p{p}\n{x}\n\n')
        t.write(f'@@ {i} | {k} | p{p}\n#EN: {x}\n\n\n')
        w.writerow([i, k, p, ','.join(f'{v:.1f}' for v in U[i]['bbox']), 'yes' if '⟦P⟧' in x else '', x])
# figures
meta = json.load(open(f'{W}/images/meta.json'))
figs = [m for m in meta if 16 <= m['page'] <= 33]
for m in figs:
    n = m['name'][:-4]
    shutil.copy(f'/home/user/work/images/orig/{n}.png', f'{OUT}/figures/{n}.orig.png')
    os.system(f'python3 /home/user/work/annotate.py /home/user/work/images/orig/{n}.png /home/user/work/images/ocr/{n}.json {OUT}/figures/{n}.ids.png >/dev/null 2>&1')
    ocr = json.load(open(f'/home/user/work/images/ocr/{n}.json'))['lines']
    with open(f'{OUT}/figures/{n}.labels.tsv', 'w', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['ids', 'en_ocr', 'zh', 'rot'])
        for l in ocr:
            w.writerow([l['id'], l['t'], '', l.get('rot', 0)])
shutil.copy(f'{W}/glossary/glossary_final.tsv', f'{OUT}/reference/glossary.tsv')
shutil.copy(f'{W}/style_guide.md', f'{OUT}/reference/style_guide.md')
shutil.copy(f'{W}/v2/pack22/validate.py', f'{OUT}/tools/validate.py')
shutil.copy(f'{W}/v2/pack22/README.md', f'{OUT}/README.md')
print('units', len(ids) - len(missing), 'missing', missing, 'figures', [m['name'] for m in figs])
