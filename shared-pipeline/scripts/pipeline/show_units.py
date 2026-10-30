"""show_units.py <key> <page> : list the text units on a page (after layout files) with their current Chinese."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardmeta import load_units, merged_json
K, P = sys.argv[1], int(sys.argv[2])
W = f'/mnt/project-files/{K}-zh/work'
F = json.load(open(f'{W}/trans/all.final.json')); F.update(json.load(open(f'{W}/trans/toc.json')))
F.update(merged_json(f'{W}/render_overrides.json', f'{W}/render_overrides.d'))
ex = json.load(open(f'{W}/excluded.json')); keep = set(ex['excluded_2_2']) | set(ex.get('blocked', []))
for u in load_units(K):
    if u['page'] != P: continue
    meta = {k: u.get(k) for k in ('size', 'align', 'font', 'indent', 'marker', 'cont_to', 'cont_of') if u.get(k) not in (None, '')}
    print(f"@@ {u['id']} | {u['kind']} | bbox={[round(v, 1) for v in u['bbox']]} | {json.dumps(meta, ensure_ascii=False)}")
    if u['id'] in keep:
        print('   (kept in English on purpose — do not touch)'); continue
    print('   EN:', u['text'][:400])
    print('   ZH:', (F.get(u['id']) or '(none — original kept)')[:400])
