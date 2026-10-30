"""Collect translated part files into one map and run automatic checks.

usage: collect.py <key> [suffix]   (suffix: zh (default) or e.g. r1 for reviewed versions)
Writes trans/all.json (id -> zh) and trans/check_report.tsv
"""
import json, re, glob, os, sys
from collections import Counter

K = sys.argv[1]
W = f'/mnt/project-files/{K}-zh/work'
SUF = sys.argv[2] if len(sys.argv) > 2 else 'zh'
units = json.load(open(f'{W}/units.json'))
byid = {u['id']: u for u in units}

src = {}
for f in sorted(glob.glob(f'{W}/batches/*.src.txt')):
    b = os.path.basename(f).split('.')[0]
    for m in re.finditer(r'^@@ (u\d+) \| (\S+) \| p(\d+)\n(.*?)\n\n', open(f).read(), re.M | re.S):
        src[m.group(1)] = dict(batch=b, kind=m.group(2), text=m.group(4))


def parse(path):
    out = {}
    txt = open(path).read()
    for m in re.finditer(r'^@@ (u\d+)[^\n]*\n(.*?)(?=^@@ |\Z)', txt, re.M | re.S):
        out[m.group(1)] = m.group(2).strip()
    return out


def part_key(p):
    m = re.search(r'\.(\d+)\.txt$', p)
    return int(m.group(1)) if m else 0


zh = {}
batches = sorted({v['batch'] for v in src.values()})
for b in batches:
    files = sorted(glob.glob(f'{W}/trans/{b}.{SUF}.*.txt'), key=part_key)
    for alt in ('r2', 'r1', 'zh'):
        if files:
            break
        files = sorted(glob.glob(f'{W}/trans/{b}.{alt}.*.txt'), key=part_key)
    for f in files:
        zh.update(parse(f))

TAG = re.compile(r'</?(b|i|a|code|sup)\b[^>]*>|<br>')
NUM = re.compile(r'\d+(?:[.,]\d+)*')


def tags(s):
    return Counter(m.group(0) if not m.group(0).startswith('<a ') else m.group(0) for m in TAG.finditer(s))


def nums(s):
    s = re.sub(r'<a href="[^"]*">', '', s)
    s = re.sub(r'(?<=\d),(?=\d{3})', '', s)
    return Counter(NUM.findall(s))


rep = []
for uid, s in src.items():
    t = zh.get(uid)
    if t is None:
        rep.append((s['batch'], uid, 'MISSING', ''))
        continue
    if tags(s['text']) != tags(t):
        rep.append((s['batch'], uid, 'TAGS', f'{dict(tags(s["text"]) - tags(t))} vs {dict(tags(t) - tags(s["text"]))}'))
    if s['text'].count('⟦P⟧') != t.count('⟦P⟧'):
        rep.append((s['batch'], uid, 'PAGEMARK', ''))
    ns, nt = nums(s['text']), nums(t)
    if ns - nt:
        rep.append((s['batch'], uid, 'NUMBERS', f'missing {dict(ns - nt)} extra {dict(nt - ns)}'))
    plain = re.sub(r'<[^>]+>', '', t)
    if s['kind'] not in ('cell', 'code', 'footnote') and len(plain) > 30:
        cjk = len(re.findall(r'[一-鿿]', plain))
        if cjk < 0.15 * len(plain) and len(re.findall(r'[a-z]{4,}', plain)) > 8:
            rep.append((s['batch'], uid, 'UNTRANSLATED?', plain[:60]))

zh = {k: v for k, v in zh.items() if k in byid and not byid[k].get('cont_of')}  # drop ids a re-extraction removed or merged
json.dump(zh, open(f'{W}/trans/all.{SUF}.json', 'w'), ensure_ascii=False)
with open(f'{W}/trans/check_report.{SUF}.tsv', 'w') as o:
    for r in rep:
        o.write('\t'.join(r) + '\n')
c = Counter(r[2] for r in rep)
print('translated', len([u for u in src if u in zh]), '/', len(src), dict(c))
