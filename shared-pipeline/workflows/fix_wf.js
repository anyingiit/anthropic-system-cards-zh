export const meta = {
  name: 'cards-layout-fix',
  description: 'Fix visual-QA layout defects per page range via per-card layout/override files',
  phases: [{ title: 'Fix' }],
}
const TITLES = {
  'haiku55': 'Claude Haiku 5.5 System Card', 'sonnet55': 'Claude Sonnet 5.5 System Card',
  'fable51-mythos51': 'Claude Fable 5.1 & Claude Mythos 5.1 System Card', 'mythos-preview': 'Claude Mythos Preview System Card',
  'opus5': 'Claude Opus 5 System Card', 'sonnet5': 'Claude Sonnet 5 System Card', 'opus48': 'Claude Opus 4.8 System Card',
  'opus47': 'Claude Opus 4.7 System Card', 'fable5-mythos5': 'Claude Fable 5 & Claude Mythos 5 System Card',
}
const RES = { type: 'object', properties: { model_id: { type: 'string' }, fixed: { type: 'integer' }, not_fixed: { type: 'array', items: { type: 'string' } }, renderer_requests: { type: 'array', items: { type: 'string' } } }, required: ['model_id', 'fixed', 'not_fixed', 'renderer_requests'] }
const out = await parallel(args.map(([key, tag, pages]) => () =>
  agent(`Read /mnt/project-files/shared-zh/fix_prompt.md and follow it exactly with {KEY}=${key}, {TITLE}=${TITLES[key]}, {TAG}=${tag}, {PAGES}=${pages}. Return the structured result.`,
    { label: `fix ${key} ${tag}`, phase: 'Fix', schema: RES }).then(r => ({ key, tag, r }))))
return out
