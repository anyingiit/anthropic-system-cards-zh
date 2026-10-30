import sys
from PIL import Image
orig, rend, out = sys.argv[1:4]; x0,y0,x1,y1 = map(int, sys.argv[4:8])
o=Image.open(orig).convert('RGB'); r=Image.open(rend).convert('RGB'); po=o.load(); pr=r.load()
def white(p): return min(p)>240
for x in range(x0,x1+1):
    a=po[x,y1+2]; b=po[x,y0-8]
    if white(a) or white(b) or sum(abs(i-j) for i,j in zip(a,b))>80: continue
    for y in range(y0,y1+1):
        p=pr[x,y]
        if white(p): pr[x,y]=a
        elif min(p)>150:  # anti-aliased text edge: blend toward darker
            pr[x,y]=tuple(min(i,j) for i,j in zip(p,a))
print(x0,y0,x1,y1); r.save(out)
