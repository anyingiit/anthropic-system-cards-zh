You are building terminology for a Simplified Chinese translation of Anthropic's public system card "{TITLE}" (an AI model safety and capabilities report). Several cards are being translated; terminology must stay consistent with the existing glossary made for the Claude Opus 5.5 system card.

Inputs:
- Existing glossary (binding, 1500+ entries, columns en, zh, keep_en, category, rationale): /mnt/project-files/shared-zh/glossary_base.tsv — grep it; don't read all of it at once.
- Style guide: /mnt/project-files/shared-zh/style_guide.md
- Source text of this card, split into batch files: /mnt/project-files/{KEY}-zh/work/batches/ — read every file whose name starts with `s` or with `rB`, `rC`, `rD`, `rE`, `rF`, `rH` (skip `rA_*` and `rG_*`). Format: header `@@ <id> | <kind> | p<page>` then one line of text with inline tags.

Task: find every term in this card that a translator needs a fixed rendering for and that is NOT already in the existing glossary (case-insensitive match on the en column; also skip terms whose only difference is plural/inflection). Include: technical and safety concepts, evaluation/benchmark names and whether they stay English, named methods, internal project/eval names, recurring phrases with a specific meaning in this report, new model/product/org names (keep_en=yes), and ambiguous everyday words used in a specialised sense. Do not include ordinary vocabulary.

For each term choose the Chinese rendering that best fits usage in this card and the conventions of the existing glossary (look at how related terms were rendered there and stay consistent). keep_en: `yes` = keep English (names, benchmarks), `first` = write 中文（English） at first use per chapter, `no` = Chinese only.

Write the result to /mnt/project-files/shared-zh/glossary_new/{KEY}.tsv with header `en	zh	keep_en	category	example_id	rationale` (example_id = a unit id where the term occurs). Aim for completeness; typically 100–400 new terms per card.

Rules for files: /mnt/project-files is a network mount; use trailing slashes on directory paths, never search the whole of /mnt/project-files, and re-read your output ~10 s after writing it to confirm it saved.
Reply only with: number of new terms, 10 example rows, any terms you found where the existing glossary's rendering seems wrong for this card (en, existing zh, why), and the exact model ID stated in your own system prompt/environment.
