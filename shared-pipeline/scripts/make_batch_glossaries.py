import csv,re,glob,sys,os
gl=list(csv.reader(open('/mnt/project-files/shared-zh/glossary_all.tsv'),delimiter='\t',quoting=csv.QUOTE_NONE))
head,gl=gl[0],gl[1:]
pats=[]
for r in gl:
    terms=[t.strip() for t in re.split(r'\s+/\s+',re.sub(r'\s*\([^)]*\)','',r[0])) if t.strip()] or [r[0]]
    pats.append((r,[re.compile(r'(?<![a-z0-9])'+re.escape(t.lower())+r'(?:s|es)?(?![a-z0-9])') for t in terms]))
for k in sys.argv[1:]:
    for f in sorted(glob.glob(f'/mnt/project-files/{k}-zh/work/batches/*.src.txt')):
        t=re.sub(r'<[^>]+>',' ',open(f).read()).lower()
        rows=[r for r,ps in pats if any(p.search(t) for p in ps)]
        with open(f.replace('.src.txt','.glossary.tsv'),'w') as g:
            w=csv.writer(g,delimiter='\t',lineterminator='\n',quoting=csv.QUOTE_NONE,escapechar='\\'); w.writerow(head); w.writerows(rows)
    print(k,'ok')
