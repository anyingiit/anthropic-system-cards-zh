import json,re,sys,html
K=re.compile(r'\b(CBRN|CB|chemical|biolog\w*|bio\w*|virolog\w*|pathogen\w*|radiolog\w*|nuclear|weapon\w*|life scien\w*|DNA|synthesis|uplift|wet[- ]lab|protocol|agentic misuse|cyber\w*)\b',re.I)
def strip(t): return html.unescape(re.sub(r'<[^>]+>','',t))
for k in sys.argv[1:]:
    u=json.load(open(f'{k}/units.json'))
    print('=====',k,len(u))
    for i,x in enumerate(u):
        if x['kind'] in('h1','h2','h3') or (x['kind']=='h4' and K.search(strip(x.get('src',x.get('text',''))))):
            t=strip(x.get('src',x.get('text','')))
            flag='  <<<' if K.search(t) else ''
            print(f"  {i:5d} p{x['page']:<4}{x['kind']} {t[:90]}{flag}")
