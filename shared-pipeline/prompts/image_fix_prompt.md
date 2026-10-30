# Fix one localized chart image — {KEY} {NAME}

A page-level visual QA of the Chinese PDF reported this problem with the localized image {NAME} of {TITLE}:

> {ISSUE}

Files: original /home/user/cards/{KEY}/images/orig/{NAME}.png, OCR /home/user/cards/{KEY}/images/ocr/{NAME}.json, current spec /mnt/project-files/{KEY}-zh/work/images/spec/{NAME}.json (may be missing if the image was copied unchanged), current output /mnt/project-files/{KEY}-zh/work/images/zh/{NAME}.png. Painter: `python3 /home/user/tools/paint.py ORIG OCR SPEC OUT` (spec format in its docstring). Glossary: /mnt/project-files/shared-zh/glossary_all.tsv; the image prompt with the general rules: /mnt/project-files/shared-zh/image_prompt.md (follow its rules on what stays in English).

Look at the original and the current output with Read. If the problem is real, fix the spec (translate missed labels, enlarge too-small text to roughly the original's visual size, match colour/weight), re-render to the output path, and look again. If the reported text is something the rules keep in English (model names, benchmark names, effort-level values like low/max consistent with the body text), leave it and say so. Use /tmp/imfix_{KEY}_{NAME}/ for scratch. Write only the spec and the output png.

Return: model_id = exact model ID stated in your own system prompt/environment; status = fixed / unchanged; note = one line.
