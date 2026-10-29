"""Build per-chapter review files from the latest translation (r2 > r1 > zh)."""
import json, re, glob, os
W = '/mnt/project-files/opus55-zh/work'
os.system(f'python3 {W}/v2/collect.py r2 > /dev/null')
zh = json.load(open(f'{W}/v2/trans/all.r2.json'))
chap = json.load(open(f'{W}/v2/chapter_of.json'))
src = {}
for f in glob.glob(f'{W}/v2/batches/*.src.txt'):
    b = os.path.basename(f).split('.')[0]
    for m in re.finditer(r'^@@ (u\d+) \| (\S+) \| p(\d+)\n(.*?)\n\n', open(f).read(), re.M | re.S):
        src[m.group(1)] = (b, m.group(2), m.group(3), m.group(4))
units = json.load(open(f'{W}/units.json'))
groups = {'c01': (0, 1), 'c02': (2,), 'c03': (3,), 'c04': (4,), 'c05': (5,), 'c06': (6,), 'c07': (7,), 'c08': (8,), 'c09': (9,)}
for g, chs in groups.items():
    out = []
    for u in units:
        i = u['id']
        if chap[i] in chs and i in src and i in zh:
            b, k, p, en = src[i]
            out.append(f'@@ {i} | {k} | p{p} | {b}\nEN: {en}\nZH: {zh[i]}\n')
    open(f'{W}/v2/final/{g}.txt', 'w').write('\n'.join(out))
    print(g, len(out))
