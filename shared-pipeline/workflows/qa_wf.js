export const meta = {
  name: 'cards-visual-qa',
  description: 'Per-page visual layout QA of translated system-card PDFs against the originals',
  phases: [{ title: 'QA' }],
}
const TITLES = {
  'haiku55': 'Claude Haiku 5.5 System Card', 'sonnet55': 'Claude Sonnet 5.5 System Card',
  'fable51-mythos51': 'Claude Fable 5.1 & Claude Mythos 5.1 System Card', 'mythos-preview': 'Claude Mythos Preview System Card',
  'opus5': 'Claude Opus 5 System Card', 'sonnet5': 'Claude Sonnet 5 System Card', 'opus48': 'Claude Opus 4.8 System Card',
  'opus47': 'Claude Opus 4.7 System Card', 'fable5-mythos5': 'Claude Fable 5 & Claude Mythos 5 System Card',
}
const RES = { type: 'object', properties: { model_id: { type: 'string' }, pages_checked: { type: 'integer' }, defects: { type: 'integer' }, high: { type: 'integer' } }, required: ['model_id', 'pages_checked', 'defects'] }
const out = await parallel(args.map(([key, tag, pages]) => () =>
  agent(`Read /mnt/project-files/shared-zh/qa_prompt.md and follow it exactly with {KEY}=${key}, {TITLE}=${TITLES[key]}, {TAG}=${tag}, {PAGES}=${pages.join(', ')}. Return: model_id = exact model ID stated in your own system prompt/environment; pages_checked; defects (lines written); high (count of high-severity).`,
    { label: `qa ${key} ${tag}`, phase: 'QA', schema: RES }).then(r => ({ key, tag, r }))))
return out
