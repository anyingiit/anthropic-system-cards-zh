# Visual layout QA — {TITLE} (Chinese translation)

You check that the Chinese PDF keeps the original's layout. Pages to check: {PAGES}.
For each page N there is a side-by-side image /home/user/qa/{KEY}/sbs/pN.png (left = English original, right = Chinese translation, same scale). Look at every page with the Read tool.

Report only real layout / rendering defects in the Chinese page (right side), for example:
- text overflowing its box, overlapping other text, figures, table lines, or page edges; text cut off or missing
- a paragraph, list item, table cell, caption or footnote that is still in English when the left side shows ordinary prose (model names, benchmark names, code, references and URLs are kept in English on purpose; a few sections are intentionally English and carry a brown 【译注】 note — not a defect)
- leftover English fragments / ghost glyphs where the original text was erased; garbled glyphs, tofu boxes
- wrong order, misplaced table cells, list markers lost, headings at the wrong level/size
- text much too small compared with the original (smaller than about 60% of the original size) or visibly cramped
- images that are missing, or chart images where English labels remain while others were translated
Do not report translation wording, or normal differences in line breaks / text length.

Write a TSV to /mnt/project-files/{KEY}-zh/work/qa/{TAG}.tsv with header `page	severity	what	where` (severity: high = unreadable/missing/overlapping content; med = clearly visible flaw; low = cosmetic). One line per defect, in English. If a page is clean, write nothing for it. Re-read the file after writing to confirm it saved.
