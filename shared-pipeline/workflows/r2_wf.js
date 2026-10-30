export const meta = {
  name: 'cards-review2',
  description: 'Second independent review (consistency + meaning) of system-card batches',
  phases: [{ title: 'Review2' }],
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
    per_batch: { type: 'array', items: { type: 'object', properties: { b: { type: 'string' }, units_written: { type: 'integer' }, units_source: { type: 'integer' } }, required: ['b', 'units_written', 'units_source'] } },
    high_findings: { type: 'integer' },
    notes: { type: 'string' },
  },
  required: ['model_id', 'per_batch', 'high_findings', 'notes'],
}
// args: [[key, [b1, b2, ...]], ...]
const out = await parallel(args.map(([key, bs]) => () =>
  agent(`Read /mnt/project-files/shared-zh/reviewer2_prompt.md and follow it exactly with {KEY}=${key}, {TITLE}=${TITLES[key]}, {BATCHES}=${bs.join(', ')}. Use only your own scratch directory /tmp/r2_${key}_${bs[0]}/ for temporary files. Return the structured result: model_id = exact model ID stated in your own system prompt/environment; per_batch = units written to r2 files vs units in source per batch; high_findings count; notes = counts high/medium/low, ids of high findings with one-line English description, cross-batch term decisions (no translated body text).`,
    { label: `r2 ${key} ${bs[0]}`, phase: 'Review2', schema: RES }).then(r => ({ k: key, bs, r }))))
return out
