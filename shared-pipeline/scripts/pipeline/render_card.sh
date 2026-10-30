#!/bin/bash
# usage: render_card.sh <key> <out.pdf> [pages-per-chunk]
# Subsets CJK fonts to the card's characters (--retain-gids is required, else glyphs garble),
# renders in chunks (memory), merges, then sets Chinese bookmarks + metadata.
set -e
K=$1; OUT=$2; N=${3:-20}
P=/mnt/project-files/shared-zh/pipeline
W=/mnt/project-files/$K-zh/work
R=/home/user/rc/$K
FULL=/home/user/work/fonts_full
mkdir -p $R/chunks $R/fonts
python3 - "$W" "$R" <<'PY'
import json,sys,glob
W,R=sys.argv[1:3]
s=set()
for f in [f'{W}/trans/render.json',f'{W}/notes.json']+glob.glob(f'{W}/notes.json'):
    try: s|=set(open(f).read())
    except FileNotFoundError: pass
s|=set('（）“”‘’，。；：？！、——…《》「」0123456789%')
open(f'{R}/chars.txt','w').write(''.join(sorted(s)))
PY
for f in NotoSansCJKSC NotoSansCJKSCBold NotoSansCJKSCMedium NotoSansMonoCJKSC NotoSerifCJKSC NotoSerifCJKSCBold; do
  pyftsubset $FULL/$f.otf --text-file=$R/chars.txt --retain-gids --desubroutinize --output-file=$R/fonts/$f.otf &
done
wait
cp $FULL/*.ttf $R/fonts/
cd $R
NP=$(python3 -c "import pymupdf;print(pymupdf.open('/mnt/project-files/$K-zh/src/original.pdf').page_count)")
NOTES=$W/notes.json; [ -f $NOTES ] || echo '[]' > $NOTES
run(){ CARD=$K python3 $P/render_pdf.py $W/units.json $W/trans/render.json chunks/c_$1.pdf $1-$2 $W/images/meta.json $W/images/zh $NOTES > chunks/c_$1.log 2>&1 && python3 -c "
import pymupdf;d=pymupdf.open('chunks/c_$1.pdf');d.select(list(range($1-1,$2)));d.save('chunks/s_$1.pdf',garbage=4,deflate=True)" && rm chunks/c_$1.pdf; }
export FONTDIR=$R/fonts
for s in $(seq 1 $N $NP); do e=$((s+N-1)); [ $e -gt $NP ] && e=$NP; run $s $e &
  while [ $(jobs -r | wc -l) -ge 3 ]; do sleep 2; done; done
wait
python3 - $K $NP $N <<'PY'
import pymupdf,sys
K,NP,N=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
out=pymupdf.open()
for s in range(1,NP+1,N): out.insert_pdf(pymupdf.open(f'chunks/s_{s}.pdf'))
out.ez_save('merged.pdf'); print('pages',out.page_count)
PY
python3 $P/bookmarks.py $K merged.pdf $OUT
grep -h "^FIT\|ERR" chunks/*.log > fit.log || true
echo "fit issues: $(wc -l < fit.log)"
