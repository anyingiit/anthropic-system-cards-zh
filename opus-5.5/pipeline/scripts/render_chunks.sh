#!/bin/bash
# render 230 pages in chunks (memory), 2 at a time, then merge
cd /home/user/work
W=/mnt/project-files/opus55-zh/work
run(){ python3 render_pdf.py $W/units.json $W/v2/trans/render.json chunks/c_$1.pdf $1-$2 $W/images/meta.json $W/v2/images/zh $W/v2/notes.json > chunks/c_$1.log 2>&1 && python3 -c "
import pymupdf;d=pymupdf.open('chunks/c_$1.pdf');d.select(list(range($1-1,$2)));d.save('chunks/s_$1.pdf',garbage=4,deflate=True)"; }
for s in $(seq 1 20 230); do e=$((s+19)); [ $e -gt 230 ] && e=230; run $s $e & 
  while [ $(jobs -r | wc -l) -ge 2 ]; do sleep 2; done; done
wait
python3 - <<'PY'
import pymupdf,glob
out=pymupdf.open()
for s in range(1,231,20): out.insert_pdf(pymupdf.open(f'chunks/s_{s}.pdf'))
out.set_toc(pymupdf.open('/mnt/project-files/opus55-zh/src/original.pdf').get_toc())
out.ez_save('full.pdf'); print('pages',out.page_count)
PY
