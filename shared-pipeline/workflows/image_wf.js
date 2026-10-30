export const meta = {
  name: 'cards-images',
  description: 'Localize chart images into Chinese, then independently verify each group',
  phases: [{ title: 'Paint' }, { title: 'Verify' }],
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
    images: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, status: { type: 'string', enum: ['done', 'copied', 'ok', 'fixed', 'problem'] }, note: { type: 'string' } }, required: ['name', 'status'] } },
  },
  required: ['model_id', 'images'],
}
const items = args.map(([key, names]) => ({ key, names }))
const sub = it => `{KEY}=${it.key}, {TITLE}=${TITLES[it.key]}, {IMAGES}=${it.names.join(', ')}`
const out = await pipeline(items,
  it => agent(`Read /mnt/project-files/shared-zh/image_prompt.md and follow it exactly with ${sub(it)}. Write outputs only under /mnt/project-files/${it.key}-zh/work/images/ (spec/ and zh/); use /tmp/img_${it.key}_${it.names[0]}/ for scratch. Return the structured result: model_id = exact model ID stated in your own system prompt/environment; images = one entry per image with status done/copied/problem and a short note.`,
    { label: `img ${it.key} ${it.names[0]}`, phase: 'Paint', schema: RES }),
  (p, it) => agent(`Read /mnt/project-files/shared-zh/image_verify_prompt.md and follow it exactly with ${sub(it)}. Use /tmp/imv_${it.key}_${it.names[0]}/ for scratch. Return the structured result: model_id = exact model ID stated in your own system prompt/environment; images = one entry per image with status ok/fixed/problem and a short note.`,
    { label: `imv ${it.key} ${it.names[0]}`, phase: 'Verify', schema: RES }).then(v => ({ k: it.key, names: it.names, p, v })),
)
return out.map((r, i) => r || { k: items[i].key, names: items[i].names, failed: true })
