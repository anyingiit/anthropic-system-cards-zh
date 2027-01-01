"""把 2.2 节按小节切成小批（只按标题和长度切，用于用户要求的小批试译）。写 batches/t22_NN.src.txt 和 plan22.json"""
import json,re,html
W='/mnt/project-files/opus56-sonnet56-zh/work/'
U=json.load(open(W+'units.json'));by={u['id']:u for u in U};ex=set(json.load(open(W+'excluded.before22.json'))['excluded_2_2'])
plain=lambda t:html.unescape(re.sub(r'<[^>]+>','',t))
def full(u):
    t=u['text']
    while u.get('cont_to'): u=by[u['cont_to']]; t+=' ⟦P⟧ '+u['text']
    return t
B=[]
for u in U:
    if u['id'] not in ex or u['kind'] in('image','toc','code') or u.get('cont_of') or not re.search(r'[A-Za-z]{2,}',plain(u['text'])): continue
    big=B and sum(len(x['text']) for x in B[-1])>3500 and u['kind'] in('p','caption')
    if not B or u['kind'] in('h3','h4') and not all(x['kind'][0]=='h' for x in B[-1]) or big: B.append([])
    B[-1].append(u)
plan={}
for i,b in enumerate(B,1):
    n=f't22_{i:02d}'; open(f'{W}batches/{n}.src.txt','w').write(''.join(f"@@ {u['id']} | {u['kind']} | p{u['page']}\n{full(u)}\n\n" for u in b)); plan[n]=len(b)
    print(n,len(b),sum(len(u['text']) for u in b),'p%d-%d'%(b[0]['page'],b[-1]['page']))
print(sum(plan.values())); json.dump(plan,open(W+'batches/plan22.json','w'))
