#!/usr/bin/env bash
# 重新生成检查用的字体子集：chars.txt = 全部系统卡译文 HTML 里出现的字符。
# 需要 apt install fonts-noto-cjk fonts-liberation 和 pip install fonttools brotli（Ubuntu noble 的包版本见 README）
set -euo pipefail
cd "$(dirname "$0")"
python3 - <<'PY'
import glob, html, re
s = set()
for f in glob.glob('../../../*/*.html'):
    t = open(f, encoding='utf-8').read()
    t = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', t, flags=re.S)
    t = re.sub(r'data:[^"\') ]+', '', t)
    t = html.unescape(re.sub(r'<[^>]+>', '', t))
    s |= {c for c in t if ord(c) > 0x20 and not 0x7f <= ord(c) < 0xa0}
open('chars.txt', 'w', encoding='utf-8').write(''.join(sorted(s)))
PY
for f in SerifCJK-Regular SerifCJK-Bold SansCJK-Regular SansCJK-Bold; do
  pyftsubset /usr/share/fonts/opentype/noto/Noto$f.ttc --font-number=2 --text-file=chars.txt \
    --flavor=woff2 --layout-features='*' --output-file=Noto$f-cards.woff2
done
for w in Regular Bold; do
  pyftsubset /usr/share/fonts/truetype/liberation/LiberationMono-$w.ttf --text-file=chars.txt \
    --flavor=woff2 --layout-features='*' --output-file=LiberationMono-$w.woff2
done
