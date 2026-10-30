"""Batch the units created by fix_toc_pages.py (plus kept units whose continuation now points to a new unit) as sX_01."""
import json, re, html, sys
sys.path.insert(0, '/mnt/project-files/shared-zh')
for K in sys.argv[1:]:
    W = f'/mnt/project-files/{K}-zh/work'
    U = json.load(open(f'{W}/units.json')); byid = {u['id']: u for u in U}
    old = {u['id']: u for u in json.load(open(f'{W}/units.v1.json'))}
    rt = json.load(open(f'{W}/retoc.json'))
    ids = set(rt['new_translatable'])
    for u in U:
        if u['id'] in old and not u.get('cont_of') and u.get('cont_to') != old[u['id']].get('cont_to') and u['kind'] not in ('toc', 'image', 'code'):
            ids.add(u['id'])
    recs = []
    for u in U:
        if u['id'] not in ids: continue
        t, v = u['text'], u
        while v.get('cont_to'):
            v = byid[v['cont_to']]; t += ' ⟦P⟧ ' + v['text']
        recs.append(f"@@ {u['id']} | {u['kind']} | p{u['page']}\n{t}\n\n")
    if recs:
        open(f'{W}/batches/sX_01.src.txt', 'w').write(''.join(recs))
    print(K, len(recs))
