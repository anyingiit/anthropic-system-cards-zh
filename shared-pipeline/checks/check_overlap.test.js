// check_overlap.js 的回归测试（CI：.github/workflows/check.yml）。
// 每份系统卡译文在 Chromium 和 WebKit、电脑和手机宽度、原字距和加宽 0.02em 时都必须 0 处重叠；
// 反向验证：把图注改成固定一行高（多出的行会压到下面的正文上）后，同样的检查必须查得出来。
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs'), os = require('os'), path = require('path');
const { findOverlaps, missingChars } = require('./check_overlap.js');

const ROOT = path.join(__dirname, '../..');
const CARDS = fs.readdirSync(ROOT).flatMap(d => {
  const dir = path.join(ROOT, d);
  return fs.statSync(dir).isDirectory() ? fs.readdirSync(dir).filter(f => f.endsWith('.html')).map(f => path.join(dir, f)) : [];
});
const BROWSERS = ['chromium', 'webkit'];

test('每份系统卡都有一份译文 HTML（以 versions.json 为准）', () => {
  const { cards } = JSON.parse(fs.readFileSync(path.join(ROOT, 'versions.json'), 'utf8'));
  assert.deepEqual(CARDS.map(f => path.relative(ROOT, f)).sort(), Object.values(cards).map(c => c.files.html.path).sort());
});

test('固定字体子集包含全部译文用到的汉字', () => {
  for (const f of CARDS) assert.deepEqual(missingChars(fs.readFileSync(f, 'utf8')), [], `${f}：运行 fonts/make_subset.sh 重新生成`);
});

for (const browser of BROWSERS) {
  for (const card of CARDS) {
    test(`${browser}：${path.basename(card)} 文字不互相压住`, async () => {
      const r = await findOverlaps(card, { browser });
      for (const [width, bySpacing] of Object.entries(r))
        for (const [sp, hits] of Object.entries(bySpacing)) assert.deepEqual(hits, [], `${width}px，字距 ${sp}`);
    });
  }

  test(`${browser}：反向验证，图注被限成一行高时查得出重叠`, async () => {
    const card = CARDS.find(f => f.includes('opus-5.5'));
    const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'cards-')), 'planted.html');
    fs.writeFileSync(file, fs.readFileSync(card, 'utf8').replace('</head>', '<style>.cap{height:1.2em;margin-bottom:0}</style></head>'));
    const r = await findOverlaps(file, { browser, widths: [390], spacings: ['0'] });
    assert.ok(r[390]['0'].length > 0, '图注多出的行压到正文上，应当查出来');
  });
}
