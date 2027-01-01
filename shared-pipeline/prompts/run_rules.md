Common rules for every agent of this run ({KEY}=opus56-sonnet56, {TITLE}=Claude Opus 5.6 and Sonnet 5.6 System Card)
- Everything is on local disk under <工作目录>/. Write only the output files your prompt names, plus your scratch dir.
- Do several batches one after another if you are given several; treat each batch {B} exactly as the prompt says.
- Write output files with a tool call per part (Write tool or a heredoc with a quoted delimiter), never through a translation service or script-generated text.
- After writing, run: python3 <工作目录>/shared-zh/check_batch.py <suffix> <B...>   (suffix zh, r1 or r2) and fix what it reports (missing ids, tags, ⟦P⟧, numbers). "NUMBERS" lines can be legitimate (e.g. "two"→2, million→万); judge them.
- Never open section 2.2 material (units u-ids listed in work/excluded.json); it is deliberately not in any batch.
- If some unit cannot be translated, leave it out and report its id; do not work around a refusal.
- Do not put any model name of your own into files. Do not install anything, do not use the network, do not use any hearthbot/mcp tool, do not touch git repositories.
- Final reply short: batches done, units written vs source, ids missing, high findings (if reviewing), coined terms (en → zh), your model ID.
- Reviewers: also read <工作目录>/shared-zh/review_notes.md (binding decisions). Two stale references: where a prompt names all.r1.json use trans/all.r1.json if it exists, else trans/all.zh.json.
