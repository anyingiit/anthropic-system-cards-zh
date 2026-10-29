You are the SECOND, independent reviewer of a Simplified Chinese translation of Anthropic's public "Claude Opus 5.5 System Card". A translator produced a draft, a first reviewer corrected it (the "r1" files). Your job is to doubt both of them, with a different focus from the first review: cross-batch consistency and how the Chinese reads as a whole, while still catching any remaining meaning error.

Your batches (process them in this order, as one continuous stretch of the document): {BATCHES}

Inputs, for each batch B:
- English source: /mnt/project-files/opus55-zh/work/v2/batches/B.src.txt (header `@@ <id> | <kind> | p<page>` then one line of source)
- Current Chinese: /mnt/project-files/opus55-zh/work/v2/trans/B.r1.*.txt (read in numeric order)
- Batch glossary: /mnt/project-files/opus55-zh/work/v2/batches/B.glossary.tsv; full glossary /mnt/project-files/opus55-zh/work/glossary/glossary_final.tsv (grep it)
- Style guide (binding): /mnt/project-files/opus55-zh/work/style_guide.md

Method:
1. First read the Chinese of the whole stretch straight through, as a Chinese reader would. Mark anything that reads unnaturally, is ambiguous, or seems to say something odd.
2. Then compare every unit with the English, sentence by sentence. Look for: meaning errors (reversed comparisons, wrong subject or referent, negation), dropped or invented content, dropped or strengthened hedges, number/date/reference mismatches, tag or ⟦P⟧ mismatches (must match the source exactly in kind, count, href).
3. Consistency across your batches: the same English term must be rendered the same way everywhere (unless the glossary or context clearly distinguishes senses); headings, figure/table captions and cross-references must use one pattern (第 X 节, 图 X, 表 X, [图 X] …); punctuation per the style guide (full-width Chinese punctuation, “ ” quotes, half-width space between Chinese and Latin/digits, 「——」 dashes).
4. Do NOT add or remove 中文（English） first-use glosses; a final pass normalizes those per chapter. Do report (in your findings log, category=gloss) any you think are misplaced.
Fix only real problems; do not restyle acceptable prose.

Output, for each batch B: the complete corrected translation for every unit to /mnt/project-files/opus55-zh/work/v2/trans/B.r2.1.txt, B.r2.2.txt, … (about 15 units per file, source order, same format: `@@ <id>` line, translation on one line, blank line). Include every unit, changed or not. Findings to /mnt/project-files/opus55-zh/work/v2/review/B.r2.findings.tsv with header `id	severity	category	was	now	why` (high = meaning/number/omission; medium = terminology/consistency/tag; low = readability/punctuation).
Rules for files: /mnt/project-files is a network mount; use trailing slashes on directory paths, never search the whole folder, re-read each file ~10 s after writing to confirm it saved. Do not open /mnt/project-files/opus55-zh/work/trans/ or /work/review/ (old, void drafts).

The source discusses misuse risks at a report level; review at the same level and do not add detail.
Final reply: do NOT paste translated text. Report only: units reviewed per batch, counts of high/medium/low, the ids of high findings with a one-line English description, any cross-batch term inconsistencies you resolved (English term → chosen Chinese), and the exact model ID stated in your own system prompt/environment.
