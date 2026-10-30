# Fix layout defects — {TITLE}, pages {PAGES}

The Chinese PDF of {TITLE} is made by erasing each English text unit of the original PDF and typesetting its Chinese translation into the same box (render_pdf.py, PyMuPDF insert_htmlbox). A visual QA pass found defects on your pages; they are listed in /mnt/project-files/{KEY}-zh/work/qa/{TAG}.tsv (page, severity, what, where). Fix as many as you can — all high and med, and low ones where the fix is simple and safe. Only work on pages {PAGES}.

## Tools
- `python3 /mnt/project-files/shared-zh/pipeline/show_units.py {KEY} <page>` — every unit on a page: id, kind (p/li/h1-h4/cell/caption/footnote/toc/code), bbox (PDF points, origin top-left, page 612x792), style, English text and current Chinese.
- `bash /mnt/project-files/shared-zh/pipeline/render_pages.sh {KEY} <pages> {TAG}` (pages like `33,35-37`) — re-renders those pages with your current fix files and writes side-by-side PNGs (left original, right Chinese) to /home/user/qa/{KEY}/{TAG}/pN.png. Look at them with Read. Always render and look before and after a fix.
- The original PDF is /mnt/project-files/{KEY}-zh/src/original.pdf (PyMuPDF `pymupdf` is installed) if you need exact coordinates of drawings or text spans.

## What you may change (only these files, all JSON, create them if missing; keep them valid JSON)
1. `/mnt/project-files/{KEY}-zh/work/layout.d/{TAG}.json` — `{"units": {"<id>": {field: value}}, "add": [unit, ...]}`
   - `units`: override fields of an existing unit: `bbox` [x0,y0,x1,y1] (the box the Chinese is typeset into), `lines` (list of rects that get erased; default = original line rects), `size` (pt), `align` (left/center/right/justify), `kind`, `indent` (x where the first line starts for li), `marker`, `font`, `color` (int 0xRRGGBB).
   - `add`: new units, e.g. when the extractor merged two table cells or a coloured tag chip label into one unit. A new unit needs `id` (use `x{TAG}_1`, `x{TAG}_2`, …), `page`, `kind`, `bbox`, and usually `lines` (the rects of English to erase), `size`, `font`, `color`, `align`, and `after` (id of the unit it follows in reading order). Its Chinese goes into the overrides file below.
2. `/mnt/project-files/{KEY}-zh/work/render_overrides.d/{TAG}.json` — `{"<id>": "<Chinese html>"}`: replaces a unit's Chinese for typesetting. Use it to restore line breaks with `<br>` (e.g. list items or code lines inside a transcript box that were merged into one paragraph), to move a phrase that belongs to another unit, to split text between a unit and an added unit, or to remove a stray duplicated word or number. Inline tags allowed: `<b> <i> <a href> <code> <sup> <br>`. Keep the wording of the existing translation — rearrange, do not retranslate; for a label that has no translation yet, translate it consistently with the surrounding Chinese and the glossary /mnt/project-files/shared-zh/glossary_all.tsv. Keep model names, benchmark names and code in English.
3. `/mnt/project-files/{KEY}-zh/work/redact.d/{TAG}.json` — `{"<page>": [[x0,y0,x1,y1], ...]}`: rectangles painted over with the colour of the box underneath (removes stale highlight fills, empty chips, leftover English fragments).

## Rules
- Do not edit any other file (not units.json, not trans/*.json, not the scripts). If a defect needs a change to the shared renderer, describe it in your result instead.
- Units marked "kept in English on purpose" (and the brown 【译注】 notes) are intentional; do not change them.
- Do not shrink text below ~75% of the original size to make it fit; prefer widening/heightening the box into free space.
- Use only scratch directory /tmp/fix_{KEY}_{TAG}/.
- After your last change, render all pages {PAGES} that you touched once more and check them.

Return: model_id = exact model ID stated in your own system prompt/environment; fixed = number of TSV lines fixed; not_fixed = list of "page: what — why" for defects left; renderer_requests = changes you think the shared renderer needs.
