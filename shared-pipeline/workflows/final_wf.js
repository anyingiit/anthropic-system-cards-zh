export const meta = {
  name: 'cards-final',
  description: 'Final chapter-wide consistency pass (first-use glosses, consistency, residual errors)',
  phases: [{ title: 'Final' }],
}
const TITLES = {
  'haiku55': 'Claude Haiku 5.5 System Card', 'sonnet55': 'Claude Sonnet 5.5 System Card',
  'fable51-mythos51': 'Claude Fable 5.1 & Claude Mythos 5.1 System Card', 'mythos-preview': 'Claude Mythos Preview System Card',
  'opus5': 'Claude Opus 5 System Card', 'sonnet5': 'Claude Sonnet 5 System Card', 'opus48': 'Claude Opus 4.8 System Card',
  'opus47': 'Claude Opus 4.7 System Card', 'fable5-mythos5': 'Claude Fable 5 & Claude Mythos 5 System Card',
}
const RES = { type: 'object', properties: { model_id: { type: 'string' }, units_changed: { type: 'integer' }, errors_fixed: { type: 'integer' }, notes: { type: 'string' } }, required: ['model_id', 'units_changed', 'notes'] }
const out = await parallel(args.map(([key, c]) => () =>
  agent(`Read /mnt/project-files/shared-zh/final_prompt.md and follow it exactly with {KEY}=${key}, {TITLE}=${TITLES[key]}, {C}=${c}. Use only /tmp/fin_${key}_${c}/ for scratch. Return the structured result: model_id = exact model ID stated in your own system prompt/environment; units_changed = units written to the patch file; errors_fixed = real meaning/number errors fixed; notes = counts by type and one line per error fix (no translated body text).`,
    { label: `final ${key} ${c}`, phase: 'Final', schema: RES }).then(r => ({ k: key, c, r }))))
return out
