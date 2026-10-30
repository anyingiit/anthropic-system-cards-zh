"""Chinese TOC entries from translated headings (incl. user-supplied 2.2)."""
import json, re, html, sys
K = sys.argv[1]
W = f'/mnt/project-files/{K}-zh/work'
U = json.load(open(f'{W}/units.json'))
F = json.load(open(f'{W}/trans/all.final.json'))
import os
if os.path.exists(f'{W}/ret22/zh_2_2.json'): F.update(json.load(open(f'{W}/ret22/zh_2_2.json')))
norm = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()
bynum, byname = {}, {}
for u in U:
    if u['kind'] in ('h1', 'h2', 'h3', 'h4'):
        t = norm(u['text']); m = re.match(r'^(\d+(?:\.\d+)*)\s', t)
        (bynum.setdefault(m.group(1), []) if m else byname.setdefault(t.lower(), [])).append(u)
# a few low-level headings were extracted as bold paragraphs
for u in U:
    t = norm(u['text']); m = re.match(r'^(\d+(?:\.\d+){3,})\s', t)
    if u['kind'] == 'p' and m and len(t) < 120:
        bynum.setdefault(m.group(1), []).append(u)
out, miss = {}, []
for u in [u for u in U if u['kind'] == 'toc']:
    t = norm(u['text']); bold = u['text'].startswith('<b>')
    t2 = re.sub(r'\s+\d+$', '', t); m = re.match(r'^(\d+(?:\.\d+)*)\s', t2)
    hs = bynum.get(m.group(1)) if m else byname.get(t2.lower())
    if not hs or hs[0]['id'] not in F:
        miss.append(u['id']); continue
    h = hs[0]; z = norm(F[h['id']]); idx = U.index(h); prev = h
    while True:
        n = U[idx + 1]
        if h['kind'] != 'p' and n['kind'] == h['kind'] and n['page'] == h['page'] and n['bbox'][1] - prev['bbox'][3] < 12 \
                and not re.match(r'^\d+(\.\d+)*\s', norm(n['text'])) and F.get(n['id']):
            z += norm(F[n['id']]); idx += 1; prev = n
        else:
            break
    if t2 != t and not z.rstrip('</b>').endswith(t[len(t2):].strip()):
        z = z + ' ' + t[len(t2):].strip()
    out[u['id']] = f'<b>{z}</b>' if bold else z
json.dump(out, open(f'{W}/trans/toc.json', 'w'), ensure_ascii=False, indent=0)
print('toc', len(out), 'untranslated', miss)
