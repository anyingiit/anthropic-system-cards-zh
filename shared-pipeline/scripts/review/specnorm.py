import sys,collections
WR='-w' in sys.argv; sys.argv=['x']
exec(open('/mnt/project-files/rt/merge_all.py').read().split("if __name__")[0])
IMG=[(r'战略性操纵','策略性操纵'),(r'无故试探边界','自发试探边界'),(r'自我批评(?!偏)','自我苛责'),(r'任何崩溃','任意崩溃'),(r'↓ ?更好','越低越好'),(r'按标价计','按标准定价计'),(r'以往的','此前的'),(r'先前报告','此前的报告'),(r'微不足道 - 超出','极其简单 - 超出'),(r'发现平凡选项','发现极简单的选项'),(r'认定平凡实例化','认定用极简单的实例'),(r'有害性内容','有害的性内容')]
SP=[('p3',k,f) for k in KEYS for f in sorted(glob.glob(f'{Z}{k}-zh/work/images/spec/*.json'))]+[('specc',os.path.basename(f).split('.')[0],f) for f in sorted(glob.glob(RT+'specc/*.json'))]+[('p22',os.path.basename(f).split('.')[0],f) for f in sorted(glob.glob(RT+'spec22/*.json'))]
C=collections.Counter(); hit=[]
for kind,k,f in SP:
    raw=json.load(open(f)); n=os.path.basename(f)[:-5].split('.')[-1]; ch=[]
    o=f'{Z}cards/{k}/images/ocr/{n}.json'; en=open(o).read() if os.path.exists(o) else ''
    def go(x,key=None):
        if isinstance(x,str):
            if not re.search('[一-鿿]',x): return x
            y=norm(x,en)
            for a,b in IMG+RULES.get(k,[])+RULES['*']: y=re.sub(a,b,y)
            if y!=x: ch.append((x,y))
            return y
        if isinstance(x,list): return [go(v) for v in x]
        if isinstance(x,dict): return {a:go(v,a) for a,v in x.items()}
        return x
    new=go(raw)
    if ch:
        hit.append((kind,k,n)); 
        for c in ch: C[c]+=1
        if WR: json.dump(new,open(f,'w'),ensure_ascii=False,indent=1)
print(len(hit),collections.Counter((a,b) for a,b,_ in hit))
if not WR:
    for (a,b),n in C.most_common(): print(n,a[:70],'→',b[:75])
else: json.dump(hit,open(RT+'img_hit.json','w'))
