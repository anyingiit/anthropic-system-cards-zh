"""Split a card's units.json into translation batches (script only; no model reads the text).

usage: make_batches.py <key>
Reads  /mnt/project-files/<key>-zh/work/units.json and /mnt/project-files/shared-zh/excl.json
Writes /mnt/project-files/<key>-zh/work/batches/{sNN,rX_NN}.src.txt, plan.json, excluded.json
- excluded: body of section 2.2 (CB evaluations) -> kept in English
- risk batches (small, isolated): CB summaries outside 2.2, cyber chapter, harmful-request evals,
  malicious use of agents, misuse/cyber audit subsections, life sciences, stray bio/chem keyword units
"""
import json, re, sys, html

K = sys.argv[1]
W = f'/mnt/project-files/{K}-zh/work'
units = json.load(open(f'{W}/units.json'))
excl_rng = json.load(open('/mnt/project-files/shared-zh/excl.json'))[K]
byid = {u['id']: u for u in units}


def plain(t):
    return html.unescape(re.sub(r'<[^>]+>', '', t))


LV = {'h1': 1, 'h2': 2, 'h3': 3, 'h4': 4}


def heading_ranges(pred):
    """index ranges [start, end] of sections whose heading text matches pred."""
    out = []
    for i, u in enumerate(units):
        if u['kind'] in LV and pred(plain(u['text']), u['kind']):
            lv = LV[u['kind']]
            j = i + 1
            while j < len(units) and not (units[j]['kind'] in LV and LV[units[j]['kind']] <= lv
                                          and re.match(r'\d', plain(units[j]['text']))):
                j += 1
            out.append((i, j - 1))
    return out


RISK = {
    'rA': lambda t, k: bool(re.search(r'chemical and biological risks|CB (risk|conclusion)|^2\.3 How ', t, re.I)),
    'rB': lambda t, k: k == 'h1' and bool(re.match(r'\d+ Cyber\b', t)),
    'rC': lambda t, k: bool(re.match(r'\d+\.\d+ (Harmful request|Single-turn|Multi-turn)', t)),
    'rD': lambda t, k: bool(re.match(r'\d+\.\d+ Malicious use of agents', t)),
    'rE': lambda t, k: k in ('h3', 'h4') and bool(re.search(r'cyberoffense|misuse|harmful', t, re.I)),
    'rF': lambda t, k: bool(re.match(r'\d+\.\d+ Life sciences', t)),
    'rH': lambda t, k: K == 'mythos-preview' and bool(re.match(r'8\.1 Safeguards', t)),
}
BIO = re.compile(r'\b(bio(logical)?[- ]?weapon\w*|pathogen\w*|virus\w*|viral|virolog\w*|toxin\w*|nerve agent|'
                 r'chemical weapon\w*|bioweapon\w*|CBRN|smallpox|anthrax|gain[- ]of[- ]function|synthesi[sz]\w* of)\b', re.I)

risk_of = {}
for name, pred in RISK.items():
    for a, b in heading_ranges(pred):
        for i in range(a, b + 1):
            risk_of.setdefault(i, name)
ex_a, ex_b = excl_rng


def translatable(u):
    if u['kind'] in ('image', 'toc', 'code') or u.get('cont_of'):
        return False
    return bool(re.search(r'[A-Za-z]{2,}', plain(u['text'])))


def full_text(u):
    t = u['text']
    while u.get('cont_to'):
        u = byid[u['cont_to']]
        t = t + ' ⟦P⟧ ' + u['text']
    return t


excluded, safe, risk = [], [], {}
for i, u in enumerate(units):
    if ex_a <= i <= ex_b:
        excluded.append(u['id'])
        continue
    if not translatable(u):
        continue
    rec = (u['id'], f"@@ {u['id']} | {u['kind']} | p{u['page']}", full_text(u))
    r = risk_of.get(i)
    if r is None and BIO.search(plain(rec[2])):
        r = 'rG'
    if r:
        risk.setdefault(r, []).append(rec)
    else:
        safe.append(rec)


def write(name, us):
    open(f'{W}/batches/{name}.src.txt', 'w').write(''.join(f'{h}\n{t}\n\n' for _, h, t in us))


def chunk(us, n, sz):
    B, cur, s = [], [], 0
    for u in us:
        cur.append(u); s += len(u[2])
        if len(cur) >= n or s >= sz:
            B.append(cur); cur, s = [], 0
    if cur:
        B.append(cur)
    return B


plan = {}
for i, b in enumerate(chunk(safe, 60, 16000), 1):
    write(f's{i:02d}', b); plan[f's{i:02d}'] = len(b)
for r, us in sorted(risk.items()):
    for i, b in enumerate(chunk(us, 25, 7000), 1):
        write(f'{r}_{i:02d}', b); plan[f'{r}_{i:02d}'] = len(b)
json.dump({'excluded_2_2': excluded}, open(f'{W}/excluded.json', 'w'))
json.dump(plan, open(f'{W}/batches/plan.json', 'w'), indent=0)
print(K, 'safe', len(safe), 'risk', {k: len(v) for k, v in sorted(risk.items())}, 'excluded', len(excluded),
      'batches', len(plan))
