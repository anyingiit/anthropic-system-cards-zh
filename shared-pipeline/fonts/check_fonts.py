#!/usr/bin/env python3
"""核对 shared-pipeline/fonts/ 的字体和各卡 PDF 里排版用的字体相同：

PDF 里流水线排入的每一段文字（PyMuPDF 嵌入的字体，名字不带子集前缀）：按 PDF 的 ToUnicode 取文字，ToUnicode 里没有的
（「——」、fi/fl 连字，按上下文换的 colon.case 等）按嵌入字体自己的 cmap 和 GSUB 反查；再用这里的字体整段重排
（同 PDF 排版：不指定语言、默认的排版特性），排出的字形要和 PDF 里画的一一对应，轮廓逐点相同、字宽相同。

    python3 shared-pipeline/fonts/check_fonts.py          # 全部卡；有不同的字形时退出码 1
"""
import collections
import glob
import io
import os
import sys
import unicodedata

import pymupdf
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
# PDF 里的字体名 → 这里的文件（同博客导入工具 tools/syscard-import/chapters.py 的 FONTS）
FILES = {
    "NotoSerifCJKsc-Regular": "NotoSerifCJKSC.otf", "NotoSerifCJKsc-Bold": "NotoSerifCJKSCBold.otf",
    "NotoSansCJKsc-Regular": "NotoSansCJKSC.otf", "NotoSansCJKsc-Bold": "NotoSansCJKSCBold.otf",
    "NotoSansCJKsc-Medium": "NotoSansCJKSCMedium.otf", "NotoSansMonoCJKsc-Regular": "NotoSansMonoCJKSC.otf",
    "Lora-Regular": "Lora-Regular.ttf", "Lora-Bold": "Lora-Bold.ttf", "Lora-Italic": "Lora-Italic.ttf",
    "Lora-BoldItalic": "Lora-BoldItalic.ttf", "Poppins-Medium": "Poppins-Medium.ttf",
    "Poppins-SemiBold": "Poppins-SemiBold.ttf", "RobotoMono-Regular": "RobotoMono-Regular.ttf",
}


def glyph_texts(tt, cmap=None):
    """字形名 → 文字：cmap，再沿 GSUB 的单替换、连字、多选一反推（取最短的文字）。
    cmap：同一个字体在这份 PDF 里各次嵌入的 cmap 合起来（每次嵌入只带这一次用到的字，连字的组成字可能不在里面）"""
    out = {}
    for u, g in sorted((cmap or tt.getBestCmap()).items()):
        out.setdefault(g, chr(u))
    if "GSUB" not in tt:
        return out
    changed = True
    while changed:
        changed = False
        for lk in tt["GSUB"].table.LookupList.Lookup:
            for st in lk.SubTable:
                st = getattr(st, "ExtSubTable", st)
                pairs = []
                for a, b in (getattr(st, "mapping", None) or {}).items():
                    if isinstance(b, str):  # 一对多的拆分（值是列表）反推不出单个字形的文字
                        pairs.append(([a], b))
                for a, alts in (getattr(st, "alternates", None) or {}).items():
                    pairs += [([a], b) for b in alts]
                for a, ligs in (getattr(st, "ligatures", None) or {}).items():
                    pairs += [([a] + l.Component, l.LigGlyph) for l in ligs]
                for src, dst in pairs:
                    if all(s in out for s in src):
                        t = "".join(out[s] for s in src)
                        if dst not in out or len(t) < len(out[dst]):
                            out[dst] = t
                            changed = True
    return out


class Ref:
    def __init__(self, path):
        self.tt = TTFont(path)
        self.gs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def shape(self, text):
        """按文种分段排（同 PyMuPDF 和浏览器：汉字一段、西文一段，标点空格跟着前面的字）"""
        out, run, kind = [], "", None
        for c in text:
            k = "hani" if unicodedata.east_asian_width(c) in "WF" else "latn" if unicodedata.category(c)[0] in "LN" else None
            if k and kind and k != kind:
                out += self._shape(run)
                run = ""
            kind = k or kind
            run += c
        return out + self._shape(run) if run else out

    def _shape(self, text):
        b = hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        b.language = "und"  # 不指定语言（dflt），同 PDF 排版（PyMuPDF）
        hb.shape(self.font, b, {})
        return [self.order[i.codepoint] for i in b.glyph_infos]


def outline(gs, name):
    pen = DecomposingRecordingPen(gs)
    gs[name].draw(pen)
    return pen.value, gs[name].width


def main():
    refs = {k: Ref(os.path.join(HERE, f)) for k, f in FILES.items()}
    seen, bad, ok, texts_cache = set(), [], collections.Counter(), {}
    cards = sorted(d for d in os.listdir(ROOT) if glob.glob(os.path.join(ROOT, d, "*.pdf")))
    skipped = 0
    for d in cards:
        doc = pymupdf.open(glob.glob(os.path.join(ROOT, d, "*.pdf"))[0])
        fonts = {}  # xref → (PostScript 名, 流水线排入的?, TTFont, 字形轮廓, 字形顺序)
        texts_cache.clear()  # 按 id() 记的，换一份 PDF 后 id 可能被新对象重用
        seen.clear()  # 同上；各卡、各次嵌入的字形各自核对（同名字体换过版本时轮廓可能不同）
        for pg in doc:
            here = collections.defaultdict(list)  # 这一页上：PostScript 名 → [字体信息]
            for f in pg.get_fonts():
                if f[0] not in fonts:
                    name, ext, typ, buf = doc.extract_font(f[0])
                    info = None
                    if buf:
                        try:
                            tt = TTFont(io.BytesIO(buf))
                            info = (tt["name"].getDebugName(6) if "name" in tt else name.split("+")[-1], "+" not in name,
                                    tt, tt.getGlyphSet(), tt.getGlyphOrder())
                        except Exception:
                            pass
                    fonts[f[0]] = info
                if fonts[f[0]]:
                    here[fonts[f[0]][0]].append(fonts[f[0]])
            for sp in pg.get_texttrace():
                fn = sp["font"]  # PyMuPDF 去掉了子集前缀：英文原版自己的 Lora 也叫 Lora-Regular
                chars = [c for c in sp["chars"] if c[1] != 0 and c[0] != 0x200B]  # .notdef、零宽空格：什么也没画
                if fn not in refs or not chars:
                    continue

                def fits(f):  # 每个字形号在这个字体里都有，字宽和 PDF 里这个字占的宽度相同
                    return all(g < len(f[4]) and abs(f[3][f[4][g]].width / f[2]["head"].unitsPerEm * sp["size"] - (b[2] - b[0])) < 0.02
                               for u, g, o, b in chars)
                pipe = [f for f in here[fn] if f[1] and fits(f)]
                if not pipe or any(fits(f) for f in here[fn] if not f[1]):
                    skipped += 1  # 原版字体画的（或分不清）
                    continue
                _, _, tt, gs, order = pipe[0]
                if id(tt) not in texts_cache:
                    merged = {}
                    for f in fonts.values():
                        if f and f[1] and f[0] == fn:
                            merged.update(f[2].getBestCmap())
                    texts_cache[id(tt)] = glyph_texts(tt, merged)
                # ToUnicode 里没有的字（U+FFFD）按嵌入字体的 cmap 和 GSUB 反查（「——」、fi 等连字）
                parts = [texts_cache[id(tt)].get(order[g]) if u == 0xFFFD else chr(u) for u, g, o, b in chars]
                where = f"{d} 第 {pg.number + 1} 页 {fn}"
                if not all(parts):
                    bad.append(f"{where}：字形 {[order[g] for (u, g, o, b), t in zip(chars, parts) if not t]} 反查不出文字")
                    continue
                text = "".join(parts)
                names = refs[fn].shape(text)
                if len(names) != len(chars):
                    bad.append(f"{where}「{text}」：这里的字体排出 {len(names)} 个字形，PDF 里是 {len(chars)} 个")
                    continue
                for (u, g, o, b), part, name in zip(chars, parts, names):
                    if (id(tt), g, name) in seen:
                        continue
                    seen.add((id(tt), g, name))
                    if outline(gs, order[g]) != outline(refs[fn].gs, name):
                        bad.append(f"{where}「{text}」里的「{part}」：字形轮廓或字宽不同")
                    else:
                        ok[fn] += 1
        print(d, file=sys.stderr)
    print(f"英文原版字体画的、或分不清是哪个字体画的文字段（跳过）：{skipped} 段")
    for fn, n in sorted(ok.items()):
        print(f"{fn:28} {n:>5} 个字形相同")
    for b in bad:
        print("不同：" + b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
