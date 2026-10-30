export const meta = {
  name: 'cards-translate',
  description: 'Translate + adversarially review system-card batches (group of cards)',
  phases: [{ title: 'Translate' }, { title: 'Review' }],
}
const TITLES = {
  'haiku55': 'Claude Haiku 5.5 System Card', 'sonnet55': 'Claude Sonnet 5.5 System Card',
  'fable51-mythos51': 'Claude Fable 5.1 & Claude Mythos 5.1 System Card', 'mythos-preview': 'Claude Mythos Preview System Card',
  'opus5': 'Claude Opus 5 System Card', 'sonnet5': 'Claude Sonnet 5 System Card', 'opus48': 'Claude Opus 4.8 System Card',
  'opus47': 'Claude Opus 4.7 System Card', 'fable5-mythos5': 'Claude Fable 5 & Claude Mythos 5 System Card',
}
const RES = {
  type: 'object',
  properties: {
    model_id: { type: 'string' },
    units_done: { type: 'integer' },
    units_source: { type: 'integer' },
    missing_ids: { type: 'array', items: { type: 'string' } },
    high_findings: { type: 'integer' },
    notes: { type: 'string' },
  },
  required: ['model_id', 'units_done', 'units_source', 'missing_ids', 'notes'],
}
const items = args.map(([key, b]) => ({ key, b, title: TITLES[key] }))
const sub = it => `{KEY}=${it.key}, {B}=${it.b}, {TITLE}=${it.title}`
const out = await pipeline(items,
  it => agent(`Read /mnt/project-files/shared-zh/translator_prompt.md and follow it exactly with ${sub(it)}. Use only your own scratch directory /tmp/tr_${it.key}_${it.b}/ for any temporary files. Return the structured result: model_id = exact model ID stated in your own system prompt/environment; units_done/units_source counts; missing_ids = ids not translated; notes = new coined terms (en → zh) and anything else (no translated body text).`,
    { label: `tr ${it.key} ${it.b}`, phase: 'Translate', schema: RES }),
  (tr, it) => agent(`Read /mnt/project-files/shared-zh/reviewer_prompt.md and follow it exactly with ${sub(it)}. Use only your own scratch directory /tmp/rv_${it.key}_${it.b}/ for any temporary files. Return the structured result: model_id = exact model ID stated in your own system prompt/environment; units_done = units reviewed and written to r1 files; units_source = units in source; missing_ids = ids absent from your r1 output; high_findings = count of high-severity findings; notes = counts high/medium/low and ids of high findings with one-line English description (no translated body text).`,
    { label: `rv ${it.key} ${it.b}`, phase: 'Review', schema: RES }).then(rv => ({ k: it.key, b: it.b, tr, rv })),
)
return out.map((r, i) => r || { k: items[i].key, b: items[i].b, failed: true })
