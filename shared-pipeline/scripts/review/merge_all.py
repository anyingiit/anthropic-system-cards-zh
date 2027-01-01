"""把正文补丁、2.2 节定稿合进各卡，再统一跨卡用词。每次都从 rt/base 重新生成，可反复跑。"""
import json,re,os,glob,sys,shutil,collections
Z='/mnt/project-files/'; RT=Z+'rt/'
KEYS='haiku55 sonnet55 fable51-mythos51 mythos-preview opus5 sonnet5 opus48 opus47 fable5-mythos5 opus55 opus56-sonnet56'.split()
plain=lambda s:re.sub(r'<[^>]+>','',s or '')
def parse(p):
    return {m[1]:m[2].strip() for m in re.finditer(r'^@@ (\S+)[^\n]*\n(.*?)(?=^@@ |\Z)',open(p).read(),re.M|re.S)}
MW=r'(?:以往|先前|过往|此前|之前)'
def norm(t,en=''):
    e=plain(en).lower()
    t=t.replace('其之前的模型','其\x01前的模型').replace('其之前模型','其\x01前的模型')
    t=re.sub(r'最佳(?:的)?(?:先前|以往|此前)(?:的)?模型','此前表现最好的模型',t)
    t=re.sub(MW+r'(?:的)?((?: ?Claude| ?Sonnet| ?Opus| ?Anthropic)? ?)模型的',lambda m:('此前的'+m[1]+'模型的') if m[1].strip() else '此前模型的',t)
    t=re.sub(MW+r'(?:的)?((?: ?Claude| ?Sonnet| ?Opus| ?Anthropic)? ?)模型(?!的)',lambda m:'此前的'+m[1]+'模型',t)
    t=re.sub(r'(?:以往|先前|早期|此前|过往)(?:的)?((?: ?Claude)? ?)系统卡',lambda m:'此前的'+m[1]+'系统卡',t)
    t=re.sub(r'(?<![部百打给获所])(?<!给出的)(?<!打出的)(?<!获得的)(?<!得到的)(?<!所给的)(?<!F1)(?<!F1 )(?<!Elo)(?<!Elo )(?<![zZ])(?<![zZ] )(?<!z</i> )分数(?!据|线|段|表达|形式)','得分',t)
    t=t.replace('最高得分 10','最高分 10').replace('得分得分','得分')
    t=t.replace('有害性内容','有害的性内容').replace('次佳得分','次优得分').replace('秘密密码','秘密口令').replace('误报率','假阳性率').replace('战略性操纵','策略性操纵')
    t=t.replace('平均每任务成本','每任务平均成本').replace('无故试探边界','自发试探边界')
    if 'threshold' in e and 'cross' in e: t=re.sub('跨越(?!式)','越过',t)
    if re.search(r'\bcoding\b',e) and not re.search(r'encod|clinical coding|coding rubric|qualitative coding',e): t=t.replace('编码','编程')
    if 'credential' in e: t=t.replace('凭证','凭据')
    return t.replace('\x01','之')
FIX={}
exec(open(RT+'fixes.py').read()) if os.path.exists(RT+'fixes.py') else None
if __name__=='__main__':
    only=sys.argv[1:] or KEYS; rep=open(RT+'merge_report.txt','w')
    for k in only:
        B=f'{RT}base/{k}/'; W=f'{Z}{k}-zh/work/'
        F=json.load(open(B+'all.final.json')); EN={u['id']:u['text'] for u in json.load(open(W+'units.json'))}
        OV={os.path.basename(f):json.load(open(f)) for f in sorted(glob.glob(B+'render_overrides.d/*.json'))}
        if os.path.exists(B+'render_overrides.json'): OV['../render_overrides.json']=json.load(open(B+'render_overrides.json'))
        old22=json.load(open(B+'ret22/zh_2_2.json')) if os.path.exists(B+'ret22/zh_2_2.json') else {}
        old={**F,**old22}
        for o in OV.values(): old.update({i:v for i,v in o.items() if isinstance(v,str)})
        if k=='sonnet5':
            for i in 'u00201 u00209 u00239 u00249 u00258 u00266 u00287'.split(): OV['ret22_supp.json'].pop(i,None)
        t3={}
        if os.path.exists(f'{RT}t22/{k}.t3.txt'): t3=parse(f'{RT}t22/{k}.t3.txt'); F.update(t3)
        for i in t3:
            for n,o in OV.items():
                if i in o: print(k,'override 删 2.2 条',n,i,file=rep); o.pop(i)
        P={}
        for f in sorted(glob.glob(f'{RT}patch/{k}.c*.patch.txt')): P.update(parse(f))
        for i,v in {**P,**FIX.get(k,{})}.items():
            hit=False
            for n,o in OV.items():
                if i in o: o[i]=v; hit=True
            if not hit or i in F: F[i]=v
        ch=0; cnt=collections.Counter()
        for D in [F]+list(OV.values()):
            for i,v in D.items():
                if not isinstance(v,str): continue
                n=norm(v,EN.get(i,''))
                for a,b in RULES.get(k,[])+RULES.get('*',[]): n=re.sub(a,b,n)
                if n!=v: ch+=1; D[i]=n; print(k,i,'|',plain(v)[:0],end='',file=rep); 
                for m in re.finditer('|'.join(['得分','此前的?模型','此前的系统卡']),n): pass
        print(k,'patch',len(P),'t3',len(t3),'norm',ch)
        ex=json.load(open(B+'excluded.json')); ex['excluded_2_2']=[]
        if 'blocked' in ex: ex['blocked']=[]
        json.dump(ex,open(W+'excluded.json','w'),ensure_ascii=False)
        if os.path.exists(W+'ret22/zh_2_2.json') and t3: os.remove(W+'ret22/zh_2_2.json')
        gl=lambda s:re.findall(r'（([A-Za-z][A-Za-z \-]{3,}?)(?:，[A-Za-z]+)?）',plain(s))
        rank={u['id']:n for n,u in enumerate(json.load(open(W+'units.json')))}; seen={}
        for i in sorted(F,key=lambda i:rank.get(i,1e9)):
            for g in gl(F[i]): seen.setdefault(g.lower(),i)
        for i in DEDUP.get(k,'').split():
            for D in [F]+list(OV.values()):
                if isinstance(D.get(i),str):
                    for g in gl(D[i]):
                        if g.isupper(): continue
                        if seen.get(g.lower(),i)!=i:
                            D[i]=re.sub('（'+re.escape(g)+'(?:，[A-Za-z]+)?）','',D[i]); print('去重复注释',k,i,g,'首注',seen[g.lower()])
        order=sorted(set(F)|{i for o in OV.values() for i in o},key=lambda i:rank.get(i,1e9)); once=[0]
        # 读者都熟悉的词，全卡只在第一次出现时括注英文
        for g,zh in ONCE.items():
            r=re.compile('('+zh+')（'+g+'(?:，[A-Za-z]+)?）',re.I); first=None
            for i in order:
                for D in [F]+list(OV.values()):
                    if isinstance(D.get(i),str) and r.search(D[i]):
                        if first is None: first=i
                        if i!=first: D[i]=r.sub(r'\1',D[i]); once[0]+=1
        print(k,'once',once[0]); new={**F}
        for o in OV.values(): new.update({i:v for i,v in o.items() if isinstance(v,str)})
        json.dump(F,open(W+'trans/all.final.json','w'),ensure_ascii=False,indent=0)
        os.makedirs(W+'render_overrides.d',exist_ok=True)
        for n,o in OV.items():
            json.dump(o,open(W+'render_overrides.d/'+n if '..' not in n else W+'render_overrides.json','w'),ensure_ascii=False,indent=1)
        tg=lambda s:collections.Counter(re.findall(r'</?[a-z]+\b[^>]*>',s)); nm=lambda s:collections.Counter(re.findall(r'\d+(?:[.,]\d+)*',plain(s)))
        for i,v in new.items():
            if i in old and i not in t3 and (tg(old[i])!=tg(v) or nm(old[i])!=nm(v)): print('\nCHK',k,i,dict(nm(old[i])-nm(v)),dict(nm(v)-nm(old[i])),dict(tg(old[i])-tg(v)),file=rep)
        json.dump({'old':old,'new':new},open(f'{RT}base/{k}.diff.json','w'),ensure_ascii=False)
