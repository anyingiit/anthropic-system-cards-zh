"""Variant painter for transcript-style figures (needed because paint.py can't wrap
multi-line paragraphs or redraw inline highlight backgrounds).
usage: paint2.py in.png spec2.json out.png
spec2: {"erase":[{"bbox":[x0,y0,x1,y1],"fill":"#hex"}],
        "blocks":[{"x":..,"y":..,"w":..,"size":..,"lh":..,"color":"#hex","bold":false,
                   "runs":[{"t":"..","hl":"#hex","color":"#hex","sup":false,"bold":false}]}]}
Wraps CJK per char, keeps ASCII words together. "\n" in a run forces a line break.
"""
import sys, json, re
from PIL import Image, ImageDraw, ImageFont
F={False:'/home/user/work/fonts/NotoSansCJKSC.otf',True:'/home/user/work/fonts/NotoSansCJKSCMedium.otf'}
def hexc(h): return tuple(int(h[i:i+2],16) for i in (1,3,5))
src,sp,out=sys.argv[1:4]
img=Image.open(src).convert('RGB'); d=ImageDraw.Draw(img); spec=json.load(open(sp))
for e in spec.get('erase',[]):
    d.rectangle(e['bbox'],fill=hexc(e['fill']))
for b in spec.get('blocks',[]):
    size=b['size']; lh=b['lh']; x0=b['x']; y=b['y']; w=b['w']
    x=x0
    for r in b['runs']:
        sup=r.get('sup',False); bold=r.get('bold',b.get('bold',False) or sup)
        f=ImageFont.truetype(F[bold], int(size*0.72) if sup else r.get('size',size))
        col=hexc(r.get('color',b.get('color','#141414')))
        toks=re.findall(r'\n|——|……|[A-Za-z0-9_<>/.\'"!@#$%^&*()+=\-:;,?\[\]{}|~`]+ ?|.', r['t'])
        for k,t in enumerate(toks):
            if t=='\n': x=x0; y+=lh; continue
            tw=f.getlength(t)
            if x+tw>x0+w and x>x0 and t not in '，。；：、）”’！？…':
                x=x0; y+=lh
                if t==' ': continue
            if r.get('hl'):
                hx1 = x+tw - (f.getlength(' ') if t.endswith(' ') and k==len(toks)-1 and r.get('hl_trim',True) else 0)
                d.rectangle([x-1, y+(lh-size)/2-size*0.22, hx1+1, y+(lh+size)/2+size*0.22], fill=hexc(r['hl']))
            ty = y+(lh-size)/2 - size*b.get('dy',0.22) - (size*0.12 if sup else 0)
            d.text((x,ty),t,font=f,fill=col)
            x+=tw
img.save(out); print('ok',out)
