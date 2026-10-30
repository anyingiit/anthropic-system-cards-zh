You are adjudicating terminology for Simplified Chinese translations of 9 Anthropic system cards. All must stay consistent with each other and with the existing base glossary (used for the already-published Claude Opus 5.5 translation).

Inputs:
- Base glossary (binding; do not change its entries): /mnt/project-files/shared-zh/glossary_base.tsv (grep it)
- Style guide: /mnt/project-files/shared-zh/style_guide.md
- Conflicts: /mnt/project-files/shared-zh/glossary_new/conflicts.tsv — rows grouped by `key`; each key got different Chinese renderings from different card agents.
- Already-agreed new terms (for consistency reference): /mnt/project-files/shared-zh/glossary_new/merged.tsv
- Card sources if you need context: /mnt/project-files/<card>-zh/work/batches/*.src.txt (grep the example_id).

Task A — for every conflict key, choose ONE en form and ONE zh rendering (and keep_en), consistent with base-glossary conventions (e.g. persona=人设, grader=评分者, verbalize=言语化, prompt=提示词, harness=运行框架). Prefer the rendering most consistent with related base and merged entries.

Task B — base-glossary senses. Card agents reported that some base entries do not fit every sense in the new cards. Do NOT edit base entries; instead add sense-specific entries (en with a disambiguating parenthetical, e.g. `flag (CTF / capture target)`) where needed. Decide on at least these: flag (CTF sense vs flag-as-mark), validation (technical sense vs welfare 认可), surface (attack/usage surface vs product surface), deprecation (model retirement — base exit interview=退役访谈), transcript (RL/agent trajectories), elicitation (eliciting behaviours/beliefs vs capabilities), policy level (applying to all instances), uplift (productivity uplift), rewind vs fallback, campaign (influence campaign), unprompted, investigator model (one form), web search vs web fetch. Also scan merged.tsv for entries that contradict base conventions or each other (e.g. capability flags given as 能力标志 vs 能力旗标) and fix them.

Output: /mnt/project-files/shared-zh/glossary_new/{OUT}.tsv with header `en	zh	keep_en	category	rationale`, containing one row per resolved conflict key, every Task B sense entry, and every corrected merged.tsv entry (corrections use the exact merged.tsv en string). Work in your own scratch directory /tmp/{OUT}/ only.
Rules for files: /mnt/project-files is a network mount; use trailing slashes on directory paths, never search the whole of /mnt/project-files, and re-read your output ~10 s after writing to confirm it saved.
Reply only with: row counts (conflicts resolved, sense entries, merged corrections), the 10 hardest calls with one line of reasoning each, and the exact model ID stated in your own system prompt/environment.
