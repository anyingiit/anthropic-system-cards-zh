"""Re-extract a card with its real TOC pages and keep old unit ids wherever a unit is unchanged.

usage: fix_toc_pages.py <key> '[toc pages]'
Old units.json -> units.v1.json. Units that match an old unit (page, kind, rounded bbox, text) keep its id;
new units get ids u9NNNN. Writes new_units.json listing new translatable ids.
"""
import json, os, subprocess, sys, re, html
K, pages = sys.argv[1], sys.argv[2]
W = f'/mnt/project-files/{K}-zh/work'
tmp = f'/home/user/w/{K}/units.retoc.json'
env = dict(os.environ, TOC_PAGES=pages)
subprocess.run(['python3', '-I', '/mnt/project-files/shared-zh/extract.py', tmp, f'/mnt/project-files/{K}-zh/src/original.pdf'],
               env=env, check=True)
old = json.load(open(f'{W}/units.json'))
new = json.load(open(tmp))
key = lambda u: (u['page'], u['kind'], tuple(round(x) for x in u['bbox']), u['text'])
oldmap = {}
for u in old:
    oldmap.setdefault(key(u), u['id'])
remap, used, n = {}, set(), 90000
for u in new:
    oid = oldmap.get(key(u))
    if oid and oid not in used:
        remap[u['id']] = oid; used.add(oid)
    else:
        n += 1; remap[u['id']] = f'u{n:05d}'
for u in new:
    u['id'] = remap[u['id']]
    for f in ('cont_to', 'cont_of'):
        if u.get(f):
            u[f] = remap[u[f]]
if not os.path.exists(f'{W}/units.v1.json'):
    os.rename(f'{W}/units.json', f'{W}/units.v1.json')
json.dump(new, open(f'{W}/units.json', 'w'))
fresh = [u for u in new if u['id'] >= 'u90000']
gone = [u['id'] for u in old if u['id'] not in used]
plain = lambda t: html.unescape(re.sub(r'<[^>]+>', '', t))
tr = [u['id'] for u in fresh if u['kind'] not in ('image', 'toc', 'code') and not u.get('cont_of')
      and re.search(r'[A-Za-z]{2,}', plain(u['text']))]
json.dump({'new': [u['id'] for u in fresh], 'new_translatable': tr, 'gone': gone}, open(f'{W}/retoc.json', 'w'))
print(K, 'units', len(old), '->', len(new), 'new', len(fresh), 'translatable new', len(tr), 'gone', len(gone),
      'pages of new', sorted({u['page'] for u in fresh}))
