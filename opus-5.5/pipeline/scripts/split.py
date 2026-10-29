import glob,re,csv,json
units=[]  # (id,header,text)
for f in sorted(glob.glob('batches/b*.src.txt')):
    L=open(f).read().split('\n')
    for i,l in enumerate(L):
        if l.startswith('@@'): units.append((l[3:9],l,L[i+1]))
n=lambda i:int(i[1:])
EXCL=(250,363)  # section 2.2, pp.16-33: kept in English per user decision
RISK={'rA_cb_summary':[(9,14),(245,249)],'rB_cyber':[(503,596)],'rC_harmful':[(597,652)],
      'rD_agentic':[(906,989)],'rE_audit':[(1228,1261),(1286,1293)],'rF_lifesci':[(1984,2016)]}
def risk(i):
    for k,rs in RISK.items():
        if any(a<=n(i)<=b for a,b in rs): return k
excl=[u for u in units if EXCL[0]<=n(u[0])<=EXCL[1]]
safe=[u for u in units if not EXCL[0]<=n(u[0])<=EXCL[1] and not risk(u[0])]
riskb={}
for u in units:
    k=risk(u[0])
    if k and not EXCL[0]<=n(u[0])<=EXCL[1]: riskb.setdefault(k,[]).append(u)
gl=[r for r in csv.reader(open('glossary/glossary_final.tsv'),delimiter='\t')]
head,gl=gl[0],gl[1:]
def gsub(us):
    t=' '.join(x[2] for x in us).lower()
    return [r for r in gl if r and re.search(r'(?<![a-z0-9])'+re.escape(r[0].lower())+r'(?![a-z0-9])',t)]
def write(name,us):
    open(f'v2/batches/{name}.src.txt','w').write(''.join(f'{h}\n{t}\n\n' for _,h,t in us))
    with open(f'v2/batches/{name}.glossary.tsv','w') as g:
        w=csv.writer(g,delimiter='\t',lineterminator='\n'); w.writerow(head); w.writerows(gsub(us))
# safe batches: ~60 units, but break chunks by size too
B=[];cur=[];sz=0
for u in safe:
    cur.append(u);sz+=len(u[2])
    if len(cur)>=60 or sz>=16000: B.append(cur);cur=[];sz=0
if cur: B.append(cur)
for i,b in enumerate(B,1): write(f's{i:02d}',b)
for k,us in riskb.items(): write(k,us)
json.dump({'excluded_2_2':[u[0] for u in excl]},open('v2/excluded.json','w'))
print('safe batches',len(B),'safe units',len(safe),'excl',len(excl),{k:len(v) for k,v in riskb.items()},'total',len(units))
