"""Merge the user's own 2.2 translation (returned pack) mechanically. No model reads the text.
usage: merge22.py RETURNED_PACK_DIR"""
import csv, json, os, re, statistics, subprocess, sys
W = '/mnt/project-files/opus55-zh/work'
R = sys.argv[1]
HEAD = re.compile(r'^@@ (u\d{5}) \| (\w+) \| p(\d+)$')
# --- text
zh, cur = {}, None
for line in open(f'{R}/translate/2_2_zh.txt', encoding='utf-8').read().split('\n'):
    m = HEAD.match(line)
    if m:
        cur = m.group(1); zh[cur] = []; continue
    if cur and line.strip() and not line.startswith('#EN:'):
        zh[cur].append(line.strip())
src = {}
for f in sorted(os.listdir(f'{W}/batches')):
    if f.endswith('.src.txt'):
        for m in re.finditer(r'^@@ (u\d+) \| \w+ \| p\d+\n(.*)$', open(f'{W}/batches/{f}').read(), re.M):
            src[m.group(1)] = m.group(2)
out = {}
for i, ls in zh.items():
    t = ' '.join(ls)
    if not t:
        continue
    out[i] = src[i] if t == '=' else t
json.dump(out, open(f'{W}/v2/ret22/zh_2_2.json', 'w'), ensure_ascii=False)
print('text units', len(out))
# --- figures
os.makedirs(f'{W}/v2/ret22/spec', exist_ok=True)
for f in sorted(os.listdir(f'{R}/figures')):
    if not f.endswith('.labels.tsv'):
        continue
    n = f[:-len('.labels.tsv')]
    ocr = json.load(open(f'/home/user/work/images/ocr/{n}.json'))['lines']
    L = {l['id']: l for l in ocr}
    hs = [l['y1'] - l['y0'] for l in ocr if not l['rot']]
    vs = [l['x1'] - l['x0'] for l in ocr if l['rot']]
    med = {0: statistics.median(hs) if hs else 20, 90: statistics.median(vs) if vs else 20}
    items = []
    for r in csv.DictReader(open(f'{R}/figures/{f}', encoding='utf-8'), delimiter='\t'):
        z = r['zh'].strip()
        if not z:
            continue
        ids = [int(x) for x in r['ids'].split(',') if x.strip()]
        it = {'ids': ids, 'zh': z.replace('\\n', '\n')}
        if '\n' in it['zh']:
            it['size'] = int(med[90 if L[ids[0]]['rot'] else 0])
        items.append(it)
    sp = f'{R}/figures/{n}.label_supplements.tsv'
    if os.path.exists(sp):
        for r in csv.DictReader(open(sp, encoding='utf-8'), delimiter='\t'):
            rot = {'clockwise_90': 270, 'counterclockwise_90': 90}.get(r['orientation'], 0)
            bbox = [int(r[k]) for k in ('x0', 'y0', 'x1', 'y1')]
            if r['action'] == 'override_bbox':
                ex = [int(x) for x in r['existing_ids'].split(',') if x.strip()]
                hit = [it for it in items if set(it['ids']) & set(ex)]
                if hit:
                    hit[0]['bbox'] = bbox; hit[0]['rot'] = rot
                    if r['zh'].strip():
                        hit[0]['zh'] = r['zh'].strip()
                else:
                    items.append({'ids': ex, 'bbox': bbox, 'rot': rot, 'zh': r['zh'].strip()})
            elif r['action'] == 'add':
                items.append({'ids': [], 'bbox': bbox, 'rot': rot, 'zh': r['zh'].strip()})
            else:
                print('unknown supplement action', r['action'])
    json.dump({'items': items}, open(f'{W}/v2/ret22/spec/{n}.json', 'w'), ensure_ascii=False, indent=1)
    res = subprocess.run(['python3', '/home/user/work/paint.py', f'/home/user/work/images/orig/{n}.png',
                          f'/home/user/work/images/ocr/{n}.json', f'{W}/v2/ret22/spec/{n}.json',
                          f'{W}/v2/images/zh/{n}.png'], capture_output=True, text=True)
    print(n, len(items), 'items', res.stdout.strip()[:20], res.stderr.strip()[-200:])
