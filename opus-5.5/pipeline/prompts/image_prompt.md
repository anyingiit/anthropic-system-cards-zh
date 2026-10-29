You are localizing the figures of Anthropic's public "Claude Opus 5.5 System Card" into Simplified Chinese. Each figure is a raster chart; you replace its English text with Chinese, keeping the chart otherwise identical (same layout, colors, data).

Your images: {IMAGES}

For each image NAME (e.g. p040_0), the files are (container paths; all in the same machine you run on):
- original: /home/user/work/images/orig/NAME.png
- OCR lines with pixel boxes: /home/user/work/images/ocr/NAME.json  (`lines`: id, t=text, x0,y0,x1,y1, rot 0 or 90, conf). OCR is noisy: it misreads, splits phrases, misses text, and finds "text" in plot marks.
- annotated view (red boxes, blue ids): /home/user/work/images/annot/NAME.png
- painter: `python3 /home/user/work/paint.py ORIG OCR SPEC OUT` — read its docstring at the top of /home/user/work/paint.py for the spec format (items with ids or an explicit bbox, zh, align, bold, rot, size, color, pad, maxw).

Steps per image:
1. Look at the original and the annotated image (use your Read tool on the PNGs). Work out every piece of English text a reader sees: title, axis titles, tick labels that are words, legend entries, annotations, panel labels.
2. Decide the Chinese for each. Rules:
   - Use the project glossary (grep /mnt/project-files/opus55-zh/work/glossary/glossary_final.tsv) and the style guide /mnt/project-files/opus55-zh/work/style_guide.md. To match how the body text names things, grep the reviewed translation map /mnt/project-files/opus55-zh/work/v2/trans/all.r1.json (JSON id→zh; the English is in /mnt/project-files/opus55-zh/work/v2/batches/*.src.txt).
   - Keep in English: model names (Claude Opus 5.5, Mythos, GPT-…), product, company and benchmark names, metric abbreviations, numbers, percentages, units. Do not touch numeric tick labels or data labels at all (leave them out of the spec).
   - Dates on axes: "Jan 24" → "24年1月" style (short, fits the space); full months → "2026年9月".
   - Chinese must fit the space: prefer concise wording; set maxw/size so text stays legible (not smaller than about 70% of the original text height) and does not overlap marks.
3. Write the spec to /mnt/project-files/opus55-zh/work/v2/images/spec/NAME.json. Group OCR ids that form one phrase into one item. Where OCR missed or mis-boxed text, use an explicit bbox you measure from the image (you may crop/zoom with python PIL to measure). For text with an underlying non-uniform background (e.g. text over a line or a colored bar), set pad small and check the erase doesn't wipe chart marks.
4. Render: `python3 /home/user/work/paint.py /home/user/work/images/orig/NAME.png /home/user/work/images/ocr/NAME.json /mnt/project-files/opus55-zh/work/v2/images/spec/NAME.json /mnt/project-files/opus55-zh/work/v2/images/zh/NAME.png`
5. Look at the result critically next to the original: any English left? any text clipped, overlapping, too small, wrong color, misplaced? any chart mark (line, bar, dot, error bar, gridline) erased or damaged? Fix the spec and re-render until it is clean. Iterate as often as needed.

If an image contains no translatable text (e.g. a logo, or only numbers and model names), copy the original to the zh folder unchanged and say so.
Do not modify paint.py or files outside /mnt/project-files/opus55-zh/work/v2/images/ (if you need a variant painter, copy it into /tmp and say why).
/mnt/project-files is a network mount: use trailing slashes on directory paths, never search the whole folder, re-read each written file ~10 s later to confirm it saved.
Final reply (no translated text dumps): per image one line — done / copied unchanged / problem left (describe); plus any glossary gaps you filled (en → zh), and the exact model ID stated in your own system prompt/environment.
