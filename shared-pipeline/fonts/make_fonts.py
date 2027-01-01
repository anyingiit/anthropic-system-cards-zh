#!/usr/bin/env python3
"""生成 shared-pipeline/fonts/ 里的中文字体：各卡 PDF 排版用的 Noto CJK SC 字体，取全部卡用到的字。

PDF 排版（scripts/pipeline/render_pdf.py）用的是完整的 Noto Serif CJK SC 2.002 / Noto Sans CJK SC 2.004，
opus-5.5/pipeline/fonts/ 里那份只取了 Opus 5.5 用到的字，其余卡里有上百个字它没有。这里从 Debian 的
fonts-noto-cjk（1:20230817，Serif 2.002、Sans 2.004，和排版用的版本相同）取 SC 字面，按全部卡（PDF、HTML、
Markdown）用到的字取子集，保留全部排版特性（「——」连字、locl 等）。check_fonts.py 逐个核对 PDF 里的每个字形
和这里的字形轮廓相同。

西文字体（Lora、Poppins、Roboto Mono）原本就是完整的，从 opus-5.5/pipeline/fonts/ 原样复制。

    sudo apt install fonts-noto-cjk          # 1:20230817+repack1-3
    python3 shared-pipeline/fonts/make_fonts.py [Noto CJK 的目录，默认 /usr/share/fonts/opentype/noto]

加了新卡要重新运行（新卡里出现新字时），然后运行 check_fonts.py。
"""
import glob
import hashlib
import json
import os
import re
import shutil
import sys

import pymupdf
from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
# 输出文件 → (TTC 文件, SC 字面的家族名)；文件名同 opus-5.5/pipeline/fonts/
CJK = {
    "NotoSerifCJKSC.otf": ("NotoSerifCJK-Regular.ttc", "Noto Serif CJK SC"),
    "NotoSerifCJKSCBold.otf": ("NotoSerifCJK-Bold.ttc", "Noto Serif CJK SC"),
    "NotoSansCJKSC.otf": ("NotoSansCJK-Regular.ttc", "Noto Sans CJK SC"),
    "NotoSansCJKSCBold.otf": ("NotoSansCJK-Bold.ttc", "Noto Sans CJK SC"),
    "NotoSansCJKSCMedium.otf": ("NotoSansCJK-Medium.ttc", "Noto Sans CJK SC"),
    "NotoSansMonoCJKSC.otf": ("NotoSansCJK-Regular.ttc", "Noto Sans Mono CJK SC"),
}
LATIN = ["Lora-Regular.ttf", "Lora-Bold.ttf", "Lora-Italic.ttf", "Lora-BoldItalic.ttf",
         "Poppins-Medium.ttf", "Poppins-SemiBold.ttf", "RobotoMono-Regular.ttf"]
VERSIONS = {"Noto Serif CJK SC": "Version 2.002", "Noto Sans CJK SC": "Version 2.004", "Noto Sans Mono CJK SC": "Version 2.004"}


def cards():
    return sorted(d for d in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, d, "README.md")) and d != "shared-pipeline"
                  and glob.glob(os.path.join(ROOT, d, "*.pdf")))


def used_chars():
    """全部卡的 PDF 文字、HTML 和 Markdown 里出现的字（PDF 里编码丢失的字形不在其中，它们是 —— 等常用字）"""
    chars = set(chr(c) for c in range(0x20, 0x7F))
    for d in cards():
        for f in glob.glob(os.path.join(ROOT, d, "*.html")) + glob.glob(os.path.join(ROOT, d, "md", "*.md")):
            chars |= set(open(f, encoding="utf-8").read())
        for f in glob.glob(os.path.join(ROOT, d, "*.pdf")):
            with pymupdf.open(f) as doc:
                for page in doc:
                    chars |= set(page.get_text())
    return chars


def face(path, family):
    i = 0
    while True:
        tt = TTFont(path, fontNumber=i, lazy=True)
        if family in (tt["name"].getDebugName(16), tt["name"].getDebugName(1)):
            return i
        i += 1


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "/usr/share/fonts/opentype/noto"
    chars = used_chars()
    manifest = {}
    for out, (ttc, family) in CJK.items():
        path = os.path.join(src, ttc)
        tt = TTFont(path, fontNumber=face(path, family), recalcTimestamp=False)
        version = tt["name"].getDebugName(5)
        if not version.startswith(VERSIONS[family]):
            sys.exit(f"{ttc} {family} 是 {version}，PDF 排版用的是 {VERSIONS[family]}")
        o = subset.Options()
        o.layout_features = ["*"]
        o.name_IDs = ["*"]
        o.name_languages = ["*"]
        o.notdef_outline = True
        o.glyph_names = True
        o.hinting = True
        s = subset.Subsetter(o)
        s.populate(unicodes=[ord(c) for c in chars])
        s.subset(tt)
        tt.save(os.path.join(HERE, out))
        manifest[out] = dict(source=f"fonts-noto-cjk 1:20230817 {ttc}（{family}）", version=version)
    for f in LATIN:
        shutil.copyfile(os.path.join(ROOT, "opus-5.5", "pipeline", "fonts", f), os.path.join(HERE, f))
        manifest[f] = dict(source="opus-5.5/pipeline/fonts/" + f, version=TTFont(os.path.join(HERE, f))["name"].getDebugName(5))
    for f in sorted(manifest):
        p = os.path.join(HERE, f)
        manifest[f].update(bytes=os.path.getsize(p), sha256=hashlib.sha256(open(p, "rb").read()).hexdigest(),
                           chars=len(TTFont(p).getBestCmap()))
    with open(os.path.join(HERE, "fonts.json"), "w", encoding="utf-8") as fp:
        json.dump(dict(sorted(manifest.items())), fp, ensure_ascii=False, indent=1)
        fp.write("\n")
    for f, m in sorted(manifest.items()):
        print(f"{f:28} {m['bytes']:>9,} B  {m['chars']:>5} 字  {m['version']}")


if __name__ == "__main__":
    main()
