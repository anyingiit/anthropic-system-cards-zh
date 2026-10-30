"""render.json = final + toc (+ user-supplied 2.2 if present), multi-footnote units split one per line.
usage: make_render.py <key>"""
import json, re, sys, os
K = sys.argv[1]
W = f'/mnt/project-files/{K}-zh/work'
F = json.load(open(f'{W}/trans/all.final.json'))
T = json.load(open(f'{W}/trans/toc.json'))
sys.path.insert(0, '/mnt/project-files/shared-zh/pipeline')
from cardmeta import load_units
U = {u['id']: u for u in load_units(K)}
R = {**T, **F}
if os.path.exists(f'{W}/ret22/zh_2_2.json'):
    R.update(json.load(open(f'{W}/ret22/zh_2_2.json')))
from cardmeta import merged_json
R.update(merged_json(f'{W}/render_overrides.json', f'{W}/render_overrides.d'))
R = {k: v for k, v in R.items() if k in U}  # ids dropped by a re-extraction
for uid, t in R.items():
    if U[uid]['kind'] == 'footnote' and len(re.findall(r'<sup>\d+</sup>', t)) > 1:
        parts = [p.strip() for p in re.split(r'(?=<sup>\d+</sup>)', t) if p.strip()]
        parts.sort(key=lambda p: int(re.match(r'<sup>(\d+)</sup>', p).group(1)) if p.startswith('<sup>') else -1)
        R[uid] = '<br>'.join(parts)
json.dump(R, open(os.environ.get('RENDER_OUT') or f'{W}/trans/render.json', 'w'), ensure_ascii=False)
print('render units', len(R))
