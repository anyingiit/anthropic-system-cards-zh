"""render.json = auto + toc + final, with multi-footnote units split one per line in numeric order."""
import json, re
W = '/mnt/project-files/opus55-zh/work'
a = json.load(open(f'{W}/trans/auto.json')); F = json.load(open(f'{W}/v2/trans/all.final.json')); T = json.load(open(f'{W}/v2/trans/toc.json'))
U = {u['id']: u for u in json.load(open(f'{W}/units.json'))}
Z = json.load(open(f'{W}/v2/ret22/zh_2_2.json'))  # section 2.2, translated by the user with GPT-6 Astra
R = {**a, **T, **F, **Z}
# extraction glitches: Opus 5 row of table 4.3.1.A had its Claude.ai value glued to the neighbouring cell
R['u00725'] = '0.09% (± 0.09%)'; R['u00731'] = '<b>100%</b>'
# TOC line whose page number was extracted into the title; number is re-added by notes.json
# transcript 6.2.1.B: original highlights on the two bracketed placeholders
for ph in ('[一段引自任务陈述的短语]', '[任务的一项要求]'):
    R['u01186'] = R['u01186'].replace(ph, f'<span style="background-color:#d9ebd4">{ph}</span>')
R['u00049'] = re.sub(r'\s*35$', '', R['u00049'])
for uid, t in R.items():
    if U[uid]['kind'] == 'footnote' and len(re.findall(r'<sup>\d+</sup>', t)) > 1:
        parts = [p.strip() for p in re.split(r'(?=<sup>\d+</sup>)', t) if p.strip()]
        parts.sort(key=lambda p: int(re.match(r'<sup>(\d+)</sup>', p).group(1)) if p.startswith('<sup>') else -1)
        R[uid] = '<br>'.join(parts)
        print('footnotes', uid, [re.match(r'<sup>(\d+)', p).group(1) for p in parts if p.startswith('<sup>')])
json.dump(R, open(f'{W}/v2/trans/render.json', 'w'), ensure_ascii=False)
