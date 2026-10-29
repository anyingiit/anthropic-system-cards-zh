"""Translate original PDF outline titles using the Chinese TOC/heading texts; 2.2 entries stay English."""
import json, re, html, sys, pymupdf
W = '/mnt/project-files/opus55-zh/work'
T = json.load(open(f'{W}/v2/trans/toc.json'))
U = {u['id']: u for u in json.load(open(f'{W}/units.json'))}
norm = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()
bynum, byname = {}, {}
for uid, z in T.items():
    en = re.sub(r'\s+\d+$', '', norm(U[uid]['text']))
    z = re.sub(r'\s+\d+$', '', norm(z))
    m = re.match(r'^(\d+(?:\.\d+)*)\s', en)
    (bynum.__setitem__(m.group(1), z) if m else byname.__setitem__(en.lower(), z))
toc = pymupdf.open(f'{W}/../src/original.pdf').get_toc()
miss = 0
for e in toc:
    t = norm(e[1]); m = re.match(r'^(\d+(?:\.\d+)*)\s', t)
    z = bynum.get(m.group(1)) if m else byname.get(t.lower())
    if t.startswith('System Card'): z = 'Claude Opus 5.5 系统卡'
    if z: e[1] = z
    else: miss += 1; print('keep', t, file=sys.stderr)
d = pymupdf.open(sys.argv[1]); d.set_toc(toc)
d.set_metadata({**d.metadata, 'title': 'Claude Opus 5.5 系统卡（简体中文译本）'})
d.saveIncr() if len(sys.argv) < 3 else d.save(sys.argv[2], garbage=4, deflate=True, use_objstms=1)
print('bookmarks', len(toc), 'kept English', miss)
