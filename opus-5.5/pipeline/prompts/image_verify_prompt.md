You are an independent checker of Chinese-localized figures from Anthropic's public "Claude Opus 5.5 System Card". Another agent replaced the English text in each chart with Chinese. Doubt its work.

Images: {IMAGES}
For each NAME: original /home/user/work/images/orig/NAME.png, localized /mnt/project-files/opus55-zh/work/v2/images/zh/NAME.png, spec /mnt/project-files/opus55-zh/work/v2/images/spec/NAME.json, OCR /home/user/work/images/ocr/NAME.json. Painter: `python3 /home/user/work/paint.py ORIG OCR SPEC OUT` (docstring at top of /home/user/work/paint.py).

Look at original and localized side by side (Read the PNGs; crop/zoom with python PIL where text is small). Check:
1. Translation: every Chinese label means exactly what the English meant (no reversed or wrong terms; units/percent/“lower is better” etc. intact); terms follow /mnt/project-files/opus55-zh/work/glossary/glossary_final.tsv and match the body text (grep /mnt/project-files/opus55-zh/work/v2/trans/all.r1.json). Model, product, benchmark names, numbers stay as in the original.
2. Completeness: no English words left that should be translated; nothing translated that should have stayed (names, numbers).
3. Visual: no clipped/overlapping text, text legible (not much smaller than the original), colors match, no chart marks (lines, bars, dots, error bars, gridlines, legend swatches) erased or damaged, no leftover fragments of English glyphs.
If you find a problem, fix the spec and re-render to the same zh path, then re-check. Keep fixes minimal.
/mnt/project-files is a network mount: trailing slashes on directories, never search the whole folder, re-read written files ~10 s later.
Final reply (no long text dumps): per image one line — OK / fixed (what) / problem left; and the exact model ID stated in your own system prompt/environment.
