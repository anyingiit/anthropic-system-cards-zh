# Recenters a two-entry legend row after Chinese text shortened it: moves entry 2 next to entry 1, then centers both.
import sys
from PIL import Image
p=sys.argv[1]; im=Image.open(p).convert('RGB'); px=im.load()
def ext(y0,y1,x0,x1):
    cols=[x for x in range(x0,x1) if any(sum(px[x,y])<600 for y in range(y0,y1))]
    return cols[0],cols[-1]
for (y0,y1,x0,x1,split,center) in [(1112,1162,180,880,540,502),(1615,1668,1080,1760,1380,1402)]:
    a=ext(y0,y1,x0,split); b=ext(y0,y1,split,x1)
    g1=im.crop((a[0],y0,a[1]+1,y1)); g2=im.crop((b[0],y0,b[1]+1,y1))
    gap=34; total=g1.width+gap+g2.width; nx=int(center-total/2)
    im.paste((255,255,255),(x0,y0,x1,y1))
    im.paste(g1,(nx,y0)); im.paste(g2,(nx+g1.width+gap,y0))
    print(a,b,nx)
im.save(p)
