#!/usr/bin/env python3
"""检查 2.2 节译文与图片标签的格式。只需 Python 3.8+，无第三方依赖。

用法（在资源包根目录运行）：
    python3 tools/validate.py
    python3 tools/validate.py --allow-missing   # 允许暂时留空的条目（会保留英文）
"""
import csv, glob, os, re, sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOW_MISSING = '--allow-missing' in sys.argv
TAG = re.compile(r'</?(?:b|i|a|code|sup|span)\b[^>]*>|<br>')
NUM = re.compile(r'\d+(?:[.,]\d+)*')
CJK = re.compile(r'[一-鿿]')
HEAD = re.compile(r'^@@ (u\d{5}) \| (\w+) \| p(\d+)$')
err, warn = [], []


def parse(path):
    out, cur, en = {}, None, {}
    for n, line in enumerate(open(path, encoding='utf-8').read().split('\n'), 1):
        m = HEAD.match(line)
        if m:
            cur = m.group(1)
            if cur in out:
                err.append(f'{cur}: 重复出现（第 {n} 行）')
            out[cur] = []
            continue
        if line.startswith('@@'):
            err.append(f'第 {n} 行：条目头格式不对，应为 “@@ u00250 | h2 | p16”，不要改动条目头')
            continue
        if cur is None:
            if line.strip():
                err.append(f'第 {n} 行：出现在第一个条目头之前的内容')
            continue
        if line.startswith('#EN:'):
            en[cur] = line[4:].strip()
            continue
        if line.strip():
            out[cur].append(line.strip())
    return out, en


def tags(s):
    return Counter(TAG.findall(s))


def nums(s):
    s = re.sub(r'<a href="[^"]*">', '', s)
    s = re.sub(r'(?<=\d),(?=\d{3})', '', s)
    return Counter(NUM.findall(s))


src = {}
for line in open(os.path.join(ROOT, 'source', '2_2_source.txt'), encoding='utf-8').read().split('\n@@ '):
    line = line if line.startswith('@@ ') else '@@ ' + line
    head, _, body = line.partition('\n')
    m = HEAD.match(head.strip())
    if m:
        src[m.group(1)] = body.strip()

zh, _ = parse(os.path.join(ROOT, 'translate', '2_2_zh.txt'))
for i in src:
    if i not in zh:
        err.append(f'{i}: 条目被删除了（请保留所有条目头）')
for i in zh:
    if i not in src:
        err.append(f'{i}: 不是 2.2 节的条目')
done = 0
for i, s in src.items():
    lines = zh.get(i)
    if lines is None:
        continue
    if not lines:
        (warn if ALLOW_MISSING else err).append(f'{i}: 未填写译文' + ('（将保留英文）' if ALLOW_MISSING else ''))
        continue
    if len(lines) > 1:
        err.append(f'{i}: 译文必须写在一行内（换行请用 <br>，且只在原文有 <br> 时使用）')
    t = ' '.join(lines)
    if t == '=':
        done += 1
        continue
    done += 1
    if tags(s) != tags(t):
        miss, extra = tags(s) - tags(t), tags(t) - tags(s)
        err.append(f'{i}: 内联标签与原文不一致；缺少 {dict(miss)}，多出 {dict(extra)}')
    if s.count('⟦P⟧') != t.count('⟦P⟧'):
        err.append(f'{i}: ⟦P⟧ 跨页标记数量应为 {s.count("⟦P⟧")}，现在是 {t.count("⟦P⟧")}')
    ns, nt = nums(s), nums(t)
    if ns - nt:
        warn.append(f'{i}: 原文中的数字在译文里找不到：{dict(ns - nt)}（如确属正常改写可忽略）')
    plain = re.sub(r'<[^>]+>', '', s)
    if CJK.search(plain) is None and not CJK.search(t) and re.search(r'[A-Za-z]{4,}.*\s.*[A-Za-z]{4,}', re.sub(r'<[^>]+>', '', t)):
        warn.append(f'{i}: 译文里没有中文，是否漏译？（若应保留原文，请只写一个 “=”）')
    if re.search(r'[一-鿿][,;:?!()]|[,;:?!(][一-鿿]', re.sub(r'<[^>]+>', '', t)):
        warn.append(f'{i}: 中文旁边用了半角标点，应改为全角（，；：？！（））')

# figures
for p in sorted(glob.glob(os.path.join(ROOT, 'figures', '*.labels.tsv'))):
    name = os.path.basename(p)
    rows = list(csv.reader(open(p, encoding='utf-8'), delimiter='\t'))
    if not rows or rows[0][:3] != ['ids', 'en_ocr', 'zh']:
        err.append(f'{name}: 表头被改动，应为 ids / en_ocr / zh / rot')
        continue
    valid = set()
    for r in rows[1:]:
        for x in r[0].split(','):
            if x.strip().isdigit():
                valid.add(int(x))
    seen = Counter()
    for n, r in enumerate(rows[1:], 2):
        if len(r) < 3:
            err.append(f'{name} 第 {n} 行：列数不足（用 Tab 分隔）')
            continue
        if not r[2].strip():
            continue
        try:
            ids = [int(x) for x in r[0].split(',') if x.strip()]
        except ValueError:
            err.append(f'{name} 第 {n} 行：ids 列只能是逗号分隔的数字')
            continue
        for x in ids:
            seen[x] += 1
    for x, c in seen.items():
        if c > 1:
            err.append(f'{name}: 编号 {x} 在多行有译文，合并成一行时请把其他行的 zh 留空')

print(f'译文条目：{done}/{len(src)} 已填写')
for w in warn:
    print('提醒  ', w)
for e in err:
    print('错误  ', e)
print('通过 ✓' if not err else f'未通过：{len(err)} 个错误需要修正')
sys.exit(1 if err else 0)
