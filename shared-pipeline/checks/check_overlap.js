// 找出系统卡译文 HTML 里不同文字块的行互相压住的地方（文字重叠）。
// 用法：node shared-pipeline/checks/check_overlap.js <译文.html>… [--browsers chromium,webkit] [--widths 1280,390] [--spacing 0,0.02em] [--system-fonts]
//   --browsers：在哪些浏览器内核里查，默认 Chromium（≈Chrome）和 WebKit（≈Safari）都查。
//   --widths：窗口宽度，默认电脑 1280 和手机 390。
//   --spacing：给正文加的字距，默认 0 和 0.02em，模拟比这里用的字体略宽的字体（读者电脑上的字体不尽相同）。
//   --system-fonts：用本机装的字体，不换成 fonts/ 里的固定字体（排查某台电脑上的问题时用）。
// 默认把 HTML 用到的字体名都换成 fonts/ 里的文件（见那里的 README），所以结果不取决于运行的机器。
// 有重叠时列出并以 1 退出。需要 package.json 锁定的 playwright（npm ci）。
const { chromium, webkit } = require('playwright');
const fs = require('fs'), path = require('path');

const FONTS = path.join(__dirname, 'fonts');
const face = (family, file, w) => `@font-face{font-family:'${family}';font-weight:${w};src:url(/fonts/${file})}`;
const FACES = [
  ...['Noto Serif CJK SC', 'Noto Serif SC', 'Lora', 'Georgia', 'Songti SC'].flatMap(f =>
    [400, 700].map(w => face(f, `NotoSerifCJK-${w === 700 ? 'Bold' : 'Regular'}-cards.woff2`, w))),
  ...['Noto Sans CJK SC', 'Noto Sans SC', 'Poppins'].flatMap(f =>
    [400, 700].map(w => face(f, `NotoSansCJK-${w === 700 ? 'Bold' : 'Regular'}-cards.woff2`, w))),
  ...[400, 700].map(w => face('Roboto Mono', `LiberationMono-${w === 700 ? 'Bold' : 'Regular'}.woff2`, w)),
].join('');

// 译文里有、固定字体子集里没有的字：这些字会退回系统字体，结果就又取决于机器了
function missingChars(html) {
  const have = new Set(fs.readFileSync(path.join(FONTS, 'chars.txt'), 'utf8'));
  // 数字字符引用（&#20159; 等）先换回字符，否则用引用写出的新字查不到
  const text = html.replace(/<(script|style)[^>]*>[\s\S]*?<\/\1>/g, '').replace(/data:[^"') ]+/g, '').replace(/<[^>]+>/g, '')
    .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d)).replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
    .replace(/&[a-z]+;/gi, '');
  return [...new Set(text)].filter(c => /[⺀-鿿＀-￯　-〿]/.test(c) && !have.has(c));
}

// Linux 上 Chromium 默认的字体微调（hinting）会把字宽取整，和 Mac（不取整）不同，要关掉；WebKit 本来就不取整
const launchers = {
  chromium: () => chromium.launch({ args: ['--font-render-hinting=none'] }),
  webkit: () => webkit.launch(),
};

// 返回 { 宽度: { 字距: [重叠描述…] } }
async function findOverlaps(file, { browser = 'chromium', widths = [1280, 390], spacings = ['0', '0.02em'], systemFonts = false } = {}) {
  const html = fs.readFileSync(file);
  const b = await launchers[browser]();
  try {
    const out = {};
    for (const width of widths) {
      const page = await b.newPage({ viewport: { width, height: 900 } });
      // 页面放在虚拟地址下，只提供 HTML 和字体，其余外部请求一律不取（图片都内嵌在 HTML 里），不受网络影响
      await page.route('**/*', r => {
        const u = new URL(r.request().url());
        if (u.pathname === '/card.html') return r.fulfill({ contentType: 'text/html; charset=utf-8', body: html });
        if (u.pathname.startsWith('/fonts/')) return r.fulfill({ contentType: 'font/woff2', body: fs.readFileSync(path.join(FONTS, path.basename(u.pathname))) });
        return r.abort();
      });
      await page.goto('http://cards.test/card.html', { waitUntil: 'load', timeout: 300000 });
      await page.addStyleTag({ content: (systemFonts ? '' : FACES) + 'body{letter-spacing:var(--check-spacing,0)}' });
      // 字体列表里没有中文字体的地方（如代码用的 Roboto Mono），汉字会退回机器上的字体；
      // 检查时在列表末尾补上固定的中文字体（serif 补宋体类，其余补黑体类）
      if (!systemFonts) {
        const left = await page.evaluate(() => {
          const CJK = /noto (serif|sans) (cjk )?sc|songti|lora|georgia|poppins/i, HAN = /[\u2e80-\u9fff\uff00-\uffef\u3000-\u303f]/;
          const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          const els = new Set();
          for (let n; (n = w.nextNode());) if (HAN.test(n.data) && !n.parentElement.closest('script,style')) els.add(n.parentElement);
          for (const el of els) {
            const f = getComputedStyle(el).fontFamily;
            if (!CJK.test(f)) el.style.fontFamily = f + (/\bserif\s*$/.test(f) && !/sans-serif\s*$/.test(f) ? ", 'Noto Serif CJK SC'" : ", 'Noto Sans CJK SC'");
          }
          return [...els].filter(el => !CJK.test(getComputedStyle(el).fontFamily)).length;
        });
        if (left) throw new Error(`${left} 处汉字没有固定的中文字体`);
      }
      const failed = await page.evaluate(async () => {
        await Promise.allSettled([...document.fonts].map(f => f.load()));
        return [...document.fonts].filter(f => f.status !== 'loaded').map(f => f.family);
      });
      if (failed.length) throw new Error(`固定字体没有加载成功：${failed.join('、')}`);
      out[width] = {};
      for (const sp of spacings) {
        out[width][sp] = await page.evaluate(async sp => {
          document.documentElement.style.setProperty('--check-spacing', sp);
          document.body.offsetHeight;
          await document.fonts.ready;
          // 每个文字节点的每一行；“块”= 最近的非行内元素（段落、标题、表格单元格、列表项等）
          const boxes = [], owners = new Map();
          const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          for (let n; (n = w.nextNode());) {
            if (!n.data.trim()) continue;
            let o = n.parentElement;
            if (o.closest('script,style,noscript')) continue;
            while (o.parentElement && getComputedStyle(o).display === 'inline' && getComputedStyle(o).position !== 'absolute') o = o.parentElement;
            if (!owners.has(o)) owners.set(o, owners.size);
            const r = document.createRange(); r.selectNodeContents(n);
            for (const q of r.getClientRects())
              if (q.width >= 1 && q.height >= 1) boxes.push({ o: owners.get(o), x: q.left + scrollX, y: q.top + scrollY, w: q.width, h: q.height, t: n.data.trim().slice(0, 30) });
          }
          boxes.sort((a, b) => a.y - b.y);
          const hits = [];
          for (let i = 0; i < boxes.length; i++) {
            const a = boxes[i];
            for (let j = i + 1; j < boxes.length && boxes[j].y < a.y + a.h; j++) {
              const c = boxes[j];
              if (c.o === a.o) continue;
              const ox = Math.min(a.x + a.w, c.x + c.w) - Math.max(a.x, c.x);
              const oy = Math.min(a.y + a.h, c.y + c.h) - Math.max(a.y, c.y);
              // 相邻行的行框本来就会略有交叠；超过较矮一行的 35% 才算文字压住
              if (ox > 1 && oy / Math.min(a.h, c.h) > 0.35) hits.push(`y=${Math.round(a.y)}「${a.t}」×「${c.t}」`);
            }
          }
          return hits;
        }, sp);
      }
      await page.close();
    }
    return out;
  } finally {
    await b.close();
  }
}

module.exports = { findOverlaps, missingChars };

if (require.main === module) {
  const args = process.argv.slice(2);
  const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args.splice(i, 2)[1] : d; };
  const flag = k => { const i = args.indexOf(k); return i >= 0 && !!args.splice(i, 1); };
  const browsers = opt('--browsers', 'chromium,webkit').split(',');
  const widths = opt('--widths', '1280,390').split(',').map(Number);
  const spacings = opt('--spacing', '0,0.02em').split(',');
  const systemFonts = flag('--system-fonts');
  (async () => {
    let total = 0;
    for (const file of args) {
      if (!systemFonts) {
        const miss = missingChars(fs.readFileSync(file, 'utf8'));
        if (miss.length) { console.log(`${file}：固定字体子集缺 ${miss.length} 个字：${miss.join('')}（按 fonts/README.md 重新生成）`); total++; }
      }
      for (const br of browsers) {
        const r = await findOverlaps(file, { browser: br, widths, spacings, systemFonts });
        for (const wd of widths) for (const sp of spacings) {
          for (const h of r[wd][sp]) console.log(`  [${br} ${wd}px 字距 ${sp}] ${h}`);
          console.log(`${path.basename(file)}：${br}，${wd}px，字距 ${sp}：${r[wd][sp].length} 处重叠`);
          total += r[wd][sp].length;
        }
      }
    }
    process.exit(total ? 1 : 0);
  })().catch(e => { console.error(e); process.exit(2); });
}
