"""Chapter map + per-chapter final-pass input files from the latest translation (r2 > r1 > zh).

usage: chapters.py <key>
Writes chapter_of.json and final/cNN.txt (cNN = chapter NN; c00 = front matter before chapter 1).
"""
import json, re, glob, os, sys, html
K = sys.argv[1]
W = f'/mnt/project-files/{K}-zh/work'
P = os.path.dirname(os.path.abspath(__file__))
os.system(f'python3 {P}/collect.py {K} r2 > /dev/null')
zh = json.load(open(f'{W}/trans/all.r2.json'))
units = json.load(open(f'{W}/units.json'))
plain = lambda t: html.unescape(re.sub(r'<[^>]+>', '', t)).strip()
chap, cur = {}, 0
for u in units:
    if u['kind'] == 'h1':
        m = re.match(r'^(\d{1,2})\s+[A-Z]', plain(u['text']))
        if m:
            cur = int(m.group(1))
    chap[u['id']] = cur
json.dump(chap, open(f'{W}/chapter_of.json', 'w'))
src = {}
for f in glob.glob(f'{W}/batches/*.src.txt'):
    b = os.path.basename(f).split('.')[0]
    for m in re.finditer(r'^@@ (u\d+) \| (\S+) \| p(\d+)\n(.*?)\n\n', open(f).read(), re.M | re.S):
        src[m.group(1)] = (b, m.group(2), m.group(3), m.group(4))
os.makedirs(f'{W}/final', exist_ok=True)
for c in sorted(set(chap.values())):
    out = []
    for u in units:
        i = u['id']
        if chap[i] == c and i in src and i in zh:
            b, k, p, en = src[i]
            out.append(f'@@ {i} | {k} | p{p} | {b}\nEN: {en}\nZH: {zh[i]}\n')
    if out:
        open(f'{W}/final/c{c:02d}.txt', 'w').write('\n'.join(out))
        print(f'c{c:02d}', len(out))
