#!/bin/bash
# finalize_card.sh <key>: rebuild toc/render/notes, render the PDF, build HTML + MD + 翻译说明, write /mnt/project-files/<key>-zh/out/
set -e
K=$1; P=/mnt/project-files/shared-zh/pipeline; W=/mnt/project-files/$K-zh/work; O=/mnt/project-files/$K-zh/out
T=$(python3 -c "import json;print(json.load(open('/mnt/project-files/shared-zh/cards_zh.json'))['$K'].replace(' ','_'))")_中文
mkdir -p $O /home/user/final/$K
python3 $P/make_toc.py $K >/dev/null; python3 $P/make_render.py $K >/dev/null; python3 $P/make_notes.py $K >/dev/null
bash $P/render_card.sh $K /home/user/final/$K/$T.pdf > /home/user/final/$K/render.log 2>&1
python3 $P/build_html.py $K /home/user/final/$K/$T.html > /dev/null
rm -rf /home/user/final/$K/md; mkdir -p /home/user/final/$K/md
python3 $P/build_md.py $K /home/user/final/$K/md/$T.md > /dev/null
python3 $P/gen_notes_md.py $K /home/user/final/$K/翻译说明.md > /dev/null
cp /home/user/final/$K/$T.pdf /home/user/final/$K/$T.html /home/user/final/$K/翻译说明.md $O/
rm -rf $O/md; cp -r /home/user/final/$K/md $O/md
echo "$K done: $(tail -n1 /home/user/final/$K/render.log)"
