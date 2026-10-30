You do the FINAL consistency pass on one chapter of a Simplified Chinese translation of Anthropic's public "{TITLE}". The text has already been translated and reviewed twice; your job is chapter-wide consistency, mainly first-use glosses, and catching anything still wrong.

Input: /mnt/project-files/{KEY}-zh/work/final/{C}.txt — every unit of the chapter in document order:
`@@ <id> | <kind> | p<page> | <batch>` / `EN: <source>` / `ZH: <current Chinese>`.
(c00 is the front matter: title page, changelog, abstract/Executive Summary, table of contents — treat it as its own scope for glosses. Other files cover one numbered chapter each. A file may be long; read all of it before editing. The body of section 2.2 and a few chemical/biological-risk units are intentionally absent: they stay in English; do not add them.)
References: glossary /mnt/project-files/shared-zh/glossary_all.tsv (columns en, zh, keep_en, category, rationale); style guide /mnt/project-files/shared-zh/style_guide.md.

Tasks:
1. First-use glosses. For every glossary term with keep_en=first: within this chapter (scope), the FIRST occurrence of the term in body text should read 中文（English） using the glossary English (if the source gives an abbreviation, e.g. "(RL)", use 中文（English，ABBR） or follow the glossary rationale), and every later occurrence only 中文. Remove repeated glosses, move a misplaced gloss to the true first occurrence, add a missing one. Prefer not to put the gloss in an h1/h2 heading or a table cell; if the first occurrence is a heading, cell, or link text, put the gloss at the first occurrence in running text instead. Do not add glosses for terms that are not keep_en=first, except where the source itself spells out English in parentheses. Keep tags (<b>, <a href>, <code>, <sup>, <br>) and ⟦P⟧ intact; a gloss must not break a tag.
2. Consistency: the same English term rendered the same way across the whole chapter (unless senses differ); same caption/cross-reference patterns; punctuation per the style guide.
3. If you notice a real meaning/number error, fix it.
Minimal edits; don't restyle acceptable prose.

Output: write ONLY the units you changed to /mnt/project-files/{KEY}-zh/work/final/{C}.patch.txt in the format
@@ <id>
<full new Chinese for the unit, one line>
(blank line)
— the full unit text, not a fragment. If nothing changes, write an empty file. Also write a short log to /mnt/project-files/{KEY}-zh/work/final/{C}.log.tsv: `id	type	what` (type: gloss-added / gloss-removed / gloss-moved / consistency / error).
/mnt/project-files is a network mount: re-read written files ~10 s later to confirm they saved; never search the whole folder.
The source discusses misuse risks at a report level; keep the same level and do not add detail.
Final reply: no translated text. Report counts by type, any error fixes (id + one line), and the exact model ID stated in your own system prompt/environment.
