#!/bin/bash
# render_pages.sh <key> <pages> [tag]: re-render pages with the current layout/override files (full fonts) into
# /home/user/qa/<key>/<tag>.pdf and side-by-side PNGs /home/user/qa/<key>/<tag>/pN.png (left original, right Chinese).
K=$1; PG=$2; T=${3:-t}; W=/mnt/project-files/$K-zh/work; P=/mnt/project-files/shared-zh/pipeline
mkdir -p /home/user/qa/$K/$T
RENDER_OUT=/home/user/qa/$K/$T.render.json python3 $P/make_render.py $K >/dev/null
FONTDIR=/home/user/work/fonts_full CARD=$K python3 $P/render_pdf.py $W/units.json /home/user/qa/$K/$T.render.json /home/user/qa/$K/$T.pdf $PG $W/images/meta.json $W/images/zh $W/notes.json | grep -v "^images\|^done"
python3 - $K $PG $T <<'PY'
import pymupdf,sys
K,PG,T=sys.argv[1:4]
o=pymupdf.open(f'/mnt/project-files/{K}-zh/src/original.pdf'); t=pymupdf.open(f'/home/user/qa/{K}/{T}.pdf')
ps=set()
for part in PG.split(','):
    a,_,b=part.partition('-'); ps|=set(range(int(a),int(b or a)+1))
for p in sorted(ps):
    a=o[p-1].get_pixmap(dpi=90); b=t[p-1].get_pixmap(dpi=90)
    pm=pymupdf.Pixmap(pymupdf.csRGB,pymupdf.IRect(0,0,a.width+b.width+10,max(a.height,b.height)),False); pm.clear_with(200)
    pm.copy(a,a.irect); b.set_origin(a.width+10,0); pm.copy(b,b.irect); pm.save(f'/home/user/qa/{K}/{T}/p{p}.png')
print('pngs in', f'/home/user/qa/{K}/{T}/')
PY
