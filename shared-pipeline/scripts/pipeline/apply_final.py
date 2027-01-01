"""Apply final/cNN.patch.txt onto trans/all.r2.json -> trans/all.final.json, then overrides.json (card-specific fixes).
usage: apply_final.py <key>"""
import json, re, glob, sys, os
K = sys.argv[1]
W = f'/mnt/project-files/{K}-zh/work'
d = json.load(open(f'{W}/trans/all.r2.json'))
n = 0
for f in sorted(glob.glob(f'{W}/final/*.patch.txt')):
    txt = open(f).read()
    for m in re.finditer(r'^@@ (u\d{5})\n(.*?)(?=\n\n@@ |\n*\Z)', txt, re.S | re.M):
        uid, zh = m.group(1), m.group(2).strip('\n')
        if uid not in d:
            print('UNKNOWN', f, uid); continue
        d[uid] = zh; n += 1
ov = f'{W}/overrides.json'
if os.path.exists(ov):
    o = json.load(open(ov)); d.update(o); print('overrides', len(o))
MERGE = re.compile(r'(<a href="([^"]*)">(?:(?!</a>).)*)</a>( ?)<a href="\2">', re.S)  # one link split over two PDF spans
for k in d:
    while MERGE.search(d[k]):
        d[k] = MERGE.sub(r'\1\3', d[k])
json.dump(d, open(f'{W}/trans/all.final.json', 'w'), ensure_ascii=False, indent=0)
print('applied', n)
