"""Apply final/cNN.patch.txt onto trans/all.r2.json -> trans/all.final.json"""
import json, re, glob
d = json.load(open('trans/all.r2.json'))
n = 0
for f in sorted(glob.glob('final/c??.patch.txt')):
    txt = open(f).read()
    for m in re.finditer(r'^@@ (u\d{5})\n(.*?)(?=\n\n@@ |\n*\Z)', txt, re.S | re.M):
        uid, zh = m.group(1), m.group(2).strip('\n')
        if uid not in d:
            print('UNKNOWN', f, uid); continue
        d[uid] = zh; n += 1
# u00851 is the stray "5." line of u00850; its text is merged into u00850
d['u00851'] = ''
# caption must match the localized chart labels (p050_0)
d['u00530'] = d['u00530'].replace('“Mean”', '“平均值”（Mean）').replace('“Full ACEs”', '“完整 ACE”（Full ACEs）')
# cover title reads better without the gloss
d['u00001'] = '系统卡：Claude Opus 5.5'
json.dump(d, open('trans/all.final.json', 'w'), ensure_ascii=False, indent=0)
print('applied', n)
