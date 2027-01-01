#!/usr/bin/env python3
"""生成一份卡的 Release 附件：PDF、HTML、Markdown（zip，含配图）和 SHA256SUMS.txt。

    python3 shared-pipeline/scripts/release/build.py 卡目录 输出目录 [--preview 目录]

文件从仓库里的译文做，正文不动，只加译者声明（文字在 notice.py）：
  PDF   最前面加一页声明和目录，最后再加一页声明；每页下面加 18pt 页边，印「非官方」标记和页码，不压到原文内容
  HTML  顶部加横幅，标题下的「关于本译本」换成完整声明，结尾再附一份。加的部分用 <!-- sc-dl --> … <!-- /sc-dl --> 包起来
  zip   Markdown 和配图原样打包（Markdown 开头本来就有声明）
声明页用 PyMuPDF 和仓库里的字体（shared-pipeline/fonts/）排版，不需要浏览器，也不用装系统字体。
--preview 另存首页、第 2 页、中间一页和末页的图片（PR 上看效果用）；2.2 节的页不会被选中。
依赖见 requirements.txt。
"""
import argparse, functools, html, io, os, re, shutil, sys, zipfile

import pikepdf
import pymupdf
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

import notice
from cards import ROOT, load, read, sha256, stem, zh_date

W, H, FOOT = 612, 792, 18
MARK = "sc-dl"
FONTS = os.path.join(ROOT, "shared-pipeline/fonts")
FACES = {"zh.ttf": "NotoSansCJKSC.otf", "zhb.ttf": "NotoSansCJKSCBold.otf"}
RE_PAGE = re.compile(r"<!-- p\.(\d+) -->\s*$")

HTML_CSS = """
.dl-banner { position: sticky; top: 0; z-index: 5; background: #fff8e1; border-bottom: 1px solid #e3c770; padding: 6px 16px; font: 13px/1.7 -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif; text-align: center; color: #1f2328; }
.dl-banner a, .dl-notice a { color: #0b57d0; }
.dl-notice { color: #1f2328; font: 15px/1.7 -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif; border: 1px solid #d0d7de; border-left: 4px solid #9a6700; border-radius: 8px; padding: 12px 16px; margin: 24px 0; }
.dl-notice ul { margin: 0; padding-inline-start: 20px; }
.dl-notice li { margin: 4px 0; }
.dl-notice-title { font-weight: 700; margin: 0 0 6px; }
@media (max-width: 600px) { .dl-banner { padding: 4px 10px; font-size: 12px; } .dl-banner .dl-long { display: none; } }
@media print { .dl-banner { display: none; } }
"""
PDF_CSS = """
@font-face { font-family: zh; src: url(zh.ttf); }
@font-face { font-family: zhb; src: url(zhb.ttf); }
body, p, h1 { font-family: zh; margin: 0; padding: 0; }
strong, h1 { font-family: zhb; font-weight: normal; }
"""


# ---------- 声明 ----------

def notice_list(site, card):
    return "".join(f"<li>{f'<strong>{t}</strong>' if t else ''}{body}</li>" for t, body in notice.items(site, card))


def chapters(md):
    """目录：[(章标题, 原版起始页)]，从 Markdown 的二级标题和页码标记取"""
    out, page = [], 1
    for line in md.split("\n"):
        m = RE_PAGE.match(line)
        if m:
            page = int(m.group(1))
        elif line.startswith("## "):
            out.append((re.sub(r"[*`]|<[^>]+>|\\", "", line[3:]).replace("\u00a0", " ").strip(), page))
    return out


# ---------- HTML ----------

def release_html(site, slug):
    card = site["cards"][slug]
    raw = read(ROOT, card["files"]["html"]["path"])

    def wrap(s):
        return f"<!-- {MARK} -->{s}<!-- /{MARK} -->"

    banner = (f'<div class="dl-banner" role="note"><strong>非官方 AI 译本 v{card["version"]}</strong><span class="dl-long">，与 Anthropic 无关，没有人工逐句核对</span>'
              f' · 以 <a href="{html.escape(card["source"]["url"])}">英文原版</a>为准</div>')
    box = f'<div class="dl-notice" role="note"><p class="dl-notice-title">译者声明</p><ul>{notice_list(site, card)}</ul></div>'
    note = notice.HTML_NOTE.search(raw)
    head, body, end = re.search(r"<head[^>]*>", raw), re.search(r"<body[^>]*>", raw), raw.rfind("</body>")
    if not (note and head and body and head.end() < body.end() < note.start() and note.end() < end):
        sys.exit(f"{slug}：HTML 里找不到 <head>、<body>、</body> 或「关于本译本」")
    return (raw[:head.end()] + wrap(f'<meta name="robots" content="noindex"><style>{HTML_CSS}</style>') + raw[head.end():body.end()] + wrap(banner)
            + raw[body.end():note.start()] + wrap(box) + raw[note.end():end] + wrap(box) + raw[end:])


# ---------- PDF ----------

@functools.cache
def face(name):
    """声明页用的字体。仓库里的是 CID 编号的 OpenType 子集，PyMuPDF 嵌入后会对错字，所以先转成 TrueType"""
    font = TTFont(os.path.join(FONTS, FACES[name]))
    order, glyphs, glyf = font.getGlyphOrder(), font.getGlyphSet(), {}
    for g in order:
        pen = TTGlyphPen(None)
        glyphs[g].draw(Cu2QuPen(pen, max_err=1.0, reverse_direction=True))
        glyf[g] = pen.glyph()
    fb = FontBuilder(font["head"].unitsPerEm, isTTF=True)
    fb.setupGlyphOrder(order)
    cmap, seen = {}, set()  # 一个字形只留一个字符（去掉部首字符、不断行空格等），这样从 PDF 里复制、搜索出来的是普通字符
    for code, g in sorted(font.getBestCmap().items()):
        if g not in seen and not 0x2E80 <= code <= 0x2FDF:
            cmap[code] = g
            seen.add(g)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics({g: (font["hmtx"][g][0], getattr(glyf[g], "xMin", 0)) for g in order})
    fb.setupHorizontalHeader(ascent=880, descent=-120)
    fb.setupOS2(sTypoAscender=880, sTypoDescender=-120, sTypoLineGap=0, usWinAscent=880, usWinDescent=120)
    fb.setupNameTable({"familyName": "SystemCardZH", "styleName": name[:-4], "psName": f"SystemCardZH-{name[:-4]}"})
    fb.setupPost()
    fb.font["head"].created = fb.font["head"].modified = 0
    out = io.BytesIO()
    fb.font.recalcTimestamp = False
    fb.font.save(out)
    return out.getvalue()


def archive():
    a = pymupdf.Archive()
    for name in FACES:
        a.add(face(name), name)
    return a


class Sheet:
    """在一页 612×792pt 上从上往下排 HTML 块"""
    LEFT, RIGHT, TOP, BOTTOM = 54, W - 54, 46, H - 40

    def __init__(self, doc):
        self.page, self.y = doc.new_page(width=W, height=H), self.TOP

    def height(self, markup, width):
        story = pymupdf.Story(markup, user_css=PDF_CSS, archive=archive())
        more, filled = story.place(pymupdf.Rect(0, 0, width, 5000))
        if more:
            raise ValueError("声明页的内容过长")
        return pymupdf.Rect(filled).y1 + 1

    def put(self, markup, rect):
        spare, scale = self.page.insert_htmlbox(rect, markup, css=PDF_CSS, archive=archive(), scale_low=1)
        if spare < 0 or scale != 1:
            raise ValueError("声明页放不下：声明或目录太长")

    def block(self, markup, gap=0):
        h = self.height(markup, self.RIGHT - self.LEFT)
        self.put(markup, pymupdf.Rect(self.LEFT, self.y, self.RIGHT, self.y + h + 2))
        self.y += h + gap

    def box(self, markup, gap=0, bar=None, columns=1, title=""):
        """带边框的一块；bar：左边的色条；columns：分栏时 markup 是每栏一段的列表"""
        pad, space = 10, 18
        x0, x1, y = self.LEFT + pad + (4 if bar else 0), self.RIGHT - pad, self.y + pad
        parts = []
        if title:
            h = self.height(title, x1 - x0)
            parts.append((title, pymupdf.Rect(x0, y, x1, y + h + 2)))
            y += h + 3
        cols = markup if columns > 1 else [markup]
        w = (x1 - x0 - space * (len(cols) - 1)) / len(cols)
        heights = [self.height(c, w) for c in cols]
        for i, c in enumerate(cols):
            left = x0 + i * (w + space)
            parts.append((c, pymupdf.Rect(left, y, left + w, y + heights[i] + 2)))
        bottom = y + max(heights) + pad
        if bottom > self.BOTTOM:
            raise ValueError("声明页放不下：声明或目录太长")
        self.page.draw_rect(pymupdf.Rect(self.LEFT, self.y, self.RIGHT, bottom), color=(0.82, 0.84, 0.87), width=0.75)
        if bar:
            self.page.draw_rect(pymupdf.Rect(self.LEFT, self.y, self.LEFT + 3, bottom), color=None, fill=bar)
        for m, r in parts:
            self.put(m, r)
        self.y = bottom + gap


def notice_box(sheet, site, card, gap=0):
    rows = "".join(f'<p style="font-size:9pt;line-height:1.5;margin-bottom:3.5pt">· {f"<strong>{t}</strong>" if t else ""}{body}</p>' for t, body in notice.items(site, card))
    sheet.box(rows, gap=gap, bar=(0.6, 0.4, 0), title='<p style="font-size:10.5pt"><strong>译者声明</strong></p>')


def cover_pages(site, slug):
    """首页（标题、版本、声明、目录）和末页（声明），返回 PDF 字节。目录先写成占位网址，拼好后改成页内跳转"""
    card = site["cards"][slug]
    src = card["source"]
    s22 = card["translation"]["section_2_2"]
    first22 = 0 if s22["status"] == "claude" else s22["pages"][0]  # 0：目录里不标 2.2 节
    toc = chapters(read(ROOT, card["files"]["md"]["path"]))
    doc = pymupdf.open()
    sheet = Sheet(doc)
    size = 19 if len(card["title"]) < 30 else 15
    sheet.block(f'<h1 style="font-size:{size}pt;line-height:1.3">{html.escape(card["title"])} · 非官方中文译本</h1>', gap=3)
    sheet.block(f'<p style="font-size:9.5pt;color:#57606a">译本 v{card["version"]}（{card["date"]} 定稿） · 译自 {html.escape(src["title"])}，'
                f'{zh_date(src["released"])}发布，{src["pages"]} 页</p>', gap=10)
    notice_box(sheet, site, card, gap=10)

    def entry(i):
        title, page = toc[i]
        last = toc[i + 1][1] if i + 1 < len(toc) else src["pages"] + 1
        sep = '<span style="color:#9a6700">（含 2.2 节）</span>' if title.startswith("2 ") and page <= first22 <= last else ""
        return (f'<p style="font-size:8.5pt;line-height:1.4;margin-bottom:1.5pt"><a href="https://pdf.invalid/page/{page}">{html.escape(title)}</a>{sep}'
                f'<span style="color:#57606a"> 第 {page} 页</span></p>')
    half = (len(toc) + 1) // 2
    cols = ["".join(entry(i) for i in r) for r in (range(half), range(half, len(toc)))]
    sheet.box(cols, columns=2, title='<p style="font-size:9.5pt"><strong>目录</strong><span style="color:#57606a;font-size:8.5pt">（原版页码；原版第 N 页是本文件第 N+1 页）</span></p>')
    notice_box(Sheet(doc), site, card)
    for page in doc:
        merge_links(page)
    return subset(doc)


def footer_pages(card, total):
    """每页一条页脚，612×18pt"""
    font = pymupdf.Font(fontbuffer=face("zh.ttf"))
    doc = pymupdf.open()
    for i in range(1, total + 1):
        text = f"非官方 AI 译本 v{card['version']} · 与 Anthropic 无关，没有人工逐句核对，以 Anthropic 英文原版为准 · 第 {i} / {total} 页"
        missing = {c for c in text if not font.has_glyph(ord(c))}
        if missing:
            raise ValueError(f"页脚用字不在字体里：{''.join(sorted(missing))}")
        page = doc.new_page(width=W, height=FOOT)
        tw = pymupdf.TextWriter(page.rect, color=(1 / 3,) * 3)
        tw.append(((W - font.text_length(text, 7)) / 2, 11.5), text, font=font, fontsize=7)
        tw.write_text(page)
    return subset(doc)


def merge_links(page):
    """排版引擎给每个字各做一个链接，同一行里相连的合成一个"""
    links = [l for l in page.get_links() if l["kind"] == pymupdf.LINK_URI]
    for l in links:
        page.delete_link(l)
    merged = []
    for l in links:
        last = merged[-1] if merged else None
        if last and last["uri"] == l["uri"] and abs(last["from"].y0 - l["from"].y0) < 1 and abs(last["from"].x1 - l["from"].x0) < 2:
            last["from"] |= l["from"]
        else:
            merged.append({"kind": pymupdf.LINK_URI, "uri": l["uri"], "from": pymupdf.Rect(l["from"])})
    for l in merged:
        page.insert_link(l)


def subset(doc):
    doc.subset_fonts()
    used = {f[3].split("+")[-1] for page in doc for f in page.get_fonts()}
    if not used <= {"SystemCardZH-zh", "SystemCardZH-zhb", "SystemCardZH zh", "SystemCardZH zhb"}:
        raise ValueError(f"声明页用了仓库以外的字体（多半是 shared-pipeline/fonts/ 里缺字）：{'、'.join(sorted(used))}")
    return doc.tobytes(garbage=3, deflate=True)


def release_pdf(site, slug, dst):
    card = site["cards"][slug]
    src = card["source"]
    pdf = pikepdf.open(os.path.join(ROOT, card["files"]["pdf"]["path"]))
    n = len(pdf.pages)
    if n != src["pages"]:
        raise ValueError(f"PDF 有 {n} 页，versions.json 写的是 {src['pages']}")
    cover = pikepdf.open(io.BytesIO(cover_pages(site, slug)))
    foot = pikepdf.open(io.BytesIO(footer_pages(card, n + 2)))
    pdf.pages.insert(0, cover.pages[0])
    pdf.pages.append(cover.pages[1])
    originals = [pdf.pages[i].obj for i in range(1, n + 1)]
    for i, page in enumerate(pdf.pages):
        x0, y0, x1, y1 = [float(x) for x in page.mediabox]
        if (round(x1 - x0), round(y1 - y0)) != (W, H) or int(page.obj.get("/Rotate", 0)) % 360:
            raise ValueError(f"第 {i + 1} 页不是 {W}×{H}pt 的竖版页")
        page.obj.MediaBox = pikepdf.Array([x0, y0 - FOOT, x1, y1])
        for k in ("/CropBox", "/BleedBox", "/TrimBox", "/ArtBox"):
            if k in page.obj:
                del page.obj[k]
        page.add_overlay(foot.pages[i], pikepdf.Rectangle(x0, y0 - FOOT, x1, y0))
    links = 0
    for a in pdf.pages[0].obj.get("/Annots", []):
        m = re.fullmatch(r"https://pdf\.invalid/page/(\d+)", str(a.get("/A", {}).get("/URI", "")))
        if m:
            a.A = pikepdf.Dictionary(S=pikepdf.Name.GoTo, D=pikepdf.Array([originals[int(m.group(1)) - 1], pikepdf.Name.Fit]))
            links += 1
    if not links:
        raise ValueError("首页目录没有链接")
    with pdf.open_outline() as ol:
        if ol.root:
            ol.root.insert(0, pikepdf.OutlineItem("译者声明", 0))
    pdf.docinfo["/Title"] = f"{card['title']} · 非官方中文译本 v{card['version']}"
    pdf.docinfo["/Author"] = "非官方译本（译者与 Anthropic, PBC 无关）"
    pdf.docinfo["/Subject"] = (f"Anthropic, PBC《{src['title']}》的非官方中文译本 v{card['version']}。AI 翻译，没有人工逐句核对，"
                               "以 Anthropic 英文原版为准。原文权利归 Anthropic, PBC 所有。")
    pdf.docinfo["/Keywords"] = "非官方译本, AI 翻译, Anthropic, System Card, 系统卡"
    if "/Metadata" in pdf.Root:  # XMP 里的旧标题会盖过上面的信息
        del pdf.Root["/Metadata"]
    pdf.save(dst, object_stream_mode=pikepdf.ObjectStreamMode.generate, compress_streams=True, deterministic_id=True)
    check_pdf(dst, n)


def check_pdf(path, pages):
    """页数、每页尺寸和页脚、首末页的声明"""
    doc = pymupdf.open(path)
    total = pages + 2
    if len(doc) != total:
        raise ValueError(f"PDF 有 {len(doc)} 页，应为 {total}")
    for i, page in enumerate(doc, 1):
        if (round(page.rect.width), round(page.rect.height)) != (W, H + FOOT):
            raise ValueError(f"PDF 第 {i} 页尺寸是 {page.rect.width}×{page.rect.height}")
        text = page.get_text(clip=pymupdf.Rect(0, H, W, H + FOOT))
        if "非官方" not in text or f"第 {i} / {total} 页" not in text:
            raise ValueError(f"PDF 第 {i} 页没有「非官方」页脚")
        if i in (1, total):
            whole = page.get_text()
            if "译者声明" not in whole or any(0x2E80 <= ord(c) <= 0x2FDF for c in whole):
                raise ValueError(f"PDF 第 {i} 页不是译者声明，或文字层有部首字符")


# ---------- 其他 ----------

def release_zip(site, slug, name, dst):
    """Markdown 和它引用的配图；文件时间固定为版本日期，同样的内容每次打出同样的包"""
    card = site["cards"][slug]
    md = card["files"]["md"]["path"]
    folder = os.path.dirname(md)
    when = (*map(int, card["date"].split("-")), 0, 0, 0)
    members = [(f"{name}/{name}.md", md)]
    for base, dirs, files in os.walk(os.path.join(ROOT, folder)):
        dirs.sort()
        for f in sorted(files):
            rel = os.path.relpath(os.path.join(base, f), os.path.join(ROOT, folder))
            if not f.endswith(".md"):
                members.append((f"{name}/{rel}", os.path.join(folder, rel)))
    names = {m[0] for m in members}
    for link in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)|<img[^>]+src=\"([^\"]+)\"", read(ROOT, md)):
        ref = link[0] or link[1]
        if not re.match(r"https?:|data:", ref) and f"{name}/{os.path.normpath(ref)}" not in names:
            raise ValueError(f"Markdown 引用的配图不在包里：{ref}")
    with zipfile.ZipFile(dst, "w") as z:
        for arc, path in members:
            info = zipfile.ZipInfo(arc, when)
            info.external_attr = 0o644 << 16
            packed = zipfile.ZIP_STORED if path.endswith((".png", ".jpg", ".jpeg")) else zipfile.ZIP_DEFLATED
            with open(os.path.join(ROOT, path), "rb") as f:
                z.writestr(info, f.read(), compress_type=packed)


def preview(path, card, out):
    """首页、第 2 页、中间一页（避开 2.2 节）、末页的图片"""
    os.makedirs(out, exist_ok=True)
    doc = pymupdf.open(path)
    a, b = card["translation"]["section_2_2"]["pages"]
    avoid = set(range(a, b + 1)) | set(card["translation"]["scattered"]["pages"])
    middle = next(p for p in range(card["source"]["pages"] // 2, card["source"]["pages"]) if p not in avoid)
    for i in (1, 2, middle + 1, len(doc)):
        doc[i - 1].get_pixmap(dpi=100).save(os.path.join(out, f"p{i:03d}.png"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", help="卡目录名，如 opus-5")
    ap.add_argument("out", help="输出目录；已有内容会清掉")
    ap.add_argument("--preview", help="把几页的图片存到这个目录")
    a = ap.parse_args()
    site = load()
    if a.slug not in site["cards"]:
        sys.exit(f"versions.json 里没有 {a.slug}；有：{'、'.join(site['cards'])}")
    card, name = site["cards"][a.slug], stem(a.slug, site["cards"][a.slug])
    for f in card["files"].values():
        if sha256(os.path.join(ROOT, f["path"])) != f["sha256"]:
            sys.exit(f"{f['path']} 和 versions.json 里的 sha256 不同")
    if os.path.isdir(a.out):
        if any(not f.startswith("claude-") and f != "SHA256SUMS.txt" for f in os.listdir(a.out)):
            sys.exit(f"{a.out} 里有别的文件，换一个空目录")
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    path = {k: os.path.join(a.out, name + v) for k, v in (("pdf", ".pdf"), ("html", ".html"), ("zip", "-markdown.zip"))}
    try:
        release_pdf(site, a.slug, path["pdf"])
        with open(path["html"], "w", encoding="utf-8", newline="") as f:
            f.write(release_html(site, a.slug))
        release_zip(site, a.slug, name, path["zip"])
    except ValueError as e:
        sys.exit(f"{a.slug}：{e}")
    with open(os.path.join(a.out, "SHA256SUMS.txt"), "w", encoding="utf-8") as f:
        f.writelines(f"{sha256(p)}  {os.path.basename(p)}\n" for p in path.values())
    if a.preview:
        preview(path["pdf"], card, a.preview)
    print(f"{a.slug} v{card['version']}：" + "，".join(f"{os.path.basename(p)} {os.path.getsize(p) / 2**20:.1f} MiB" for p in path.values()))


if __name__ == "__main__":
    main()
