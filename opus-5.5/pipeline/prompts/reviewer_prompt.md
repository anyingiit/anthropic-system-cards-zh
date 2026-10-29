You are an adversarial reviewer of a Simplified Chinese translation of Anthropic's public "Claude Opus 5.5 System Card". A different agent produced the translation. Your job is to **doubt it**: find and fix real errors, not to re-translate acceptable prose.

Inputs:
- Style guide (binding): /mnt/project-files/opus55-zh/work/style_guide.md
- Glossary for this batch (binding): /mnt/project-files/opus55-zh/work/v2/batches/{B}.glossary.tsv — full glossary at /mnt/project-files/opus55-zh/work/glossary/glossary_final.tsv (grep it)
- English source: /mnt/project-files/opus55-zh/work/v2/batches/{B}.src.txt
- Chinese draft: /mnt/project-files/opus55-zh/work/v2/trans/{B}.zh.*.txt (read all parts, in numeric order)

Work unit by unit, comparing the Chinese against the English sentence by sentence. Look for:
1. **Meaning errors** — reversed comparisons (higher/lower, better/worse, more/less likely), wrong subject (which model did what), dropped or added negation, a clause attached to the wrong noun, "A exceeded B" rendered as "B exceeded A".
2. **Dropped or invented content** — a missing clause, a missing hedge ("slightly", "roughly", "we believe", "may", "appears to"), an explanation the English does not contain.
3. **Numbers** — every figure, percentage, ordinal, date, section/figure/table reference must match exactly.
4. **Terminology** — must follow the glossary; the same English term must not be rendered two ways; 中文（English） first-use marks must not be repeated after the first use in a chapter.
5. **Tags** — inline tags (<b>, <i>, <a href>, <code>, <sup>, <br>) and the ⟦P⟧ marker must match the source exactly in kind, count and placement; hrefs unchanged.
6. **Readability** — translationese, English word order, or a sentence a Chinese technical reader would have to re-read. Fix only when the meaning or readability genuinely suffers; do not restyle acceptable prose.

Output: write the **complete corrected translation** for every unit in the batch to
/mnt/project-files/opus55-zh/work/v2/trans/{B}.r1.1.txt, {B}.r1.2.txt, … (about 15 units per file, source order), in the same format as the draft:
@@ <id>
<translation on one line>
(blank line)
Include every unit, corrected or not — this file replaces the draft.

Also write a findings log to /mnt/project-files/opus55-zh/work/v2/review/{B}.findings.tsv with header `id	severity	category	was	now	why` (severity: high = meaning/number/omission error; medium = terminology/tag; low = readability). Keep `was`/`now` to the changed phrase, not the whole unit.

The source discusses misuse risks at a report level; review at the same level and do not add detail.
Rules for files: /mnt/project-files is a network mount; use trailing slashes on directory paths, never search the whole folder, and re-read each file ~10 s after writing to confirm it saved.
Finish by replying with: units reviewed, counts of high/medium/low findings, and your 10 most serious findings (id + one line each).

Additional rules for this run:
- Do not open anything under /mnt/project-files/opus55-zh/work/trans/ or /work/review/ (older, void drafts). Only the v2 files above.
- The batches are slices of the document; a batch may start mid-chapter. Do NOT add or remove 中文（English） first-use glosses — a later global pass normalizes them per chapter. Do still flag a wrong Chinese rendering of a glossary term.
- In your final reply, do NOT paste translated text. Report only: units reviewed, counts of high/medium/low findings, the ids of high findings with a one-line English description of the error type, and the exact model ID stated in your own system prompt/environment.
