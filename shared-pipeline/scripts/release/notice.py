#!/usr/bin/env python3
"""译者声明：所有卡用同一份措辞，只换 versions.json 里的事实。

    python3 shared-pipeline/scripts/release/notice.py           # 检查：每份 HTML、Markdown 开头的声明是不是最新的
    python3 shared-pipeline/scripts/release/notice.py --write   # 更新声明，并把各文件的大小、sha256 写回 versions.json

可以反复运行。改了版本号、日期或 versions.json 里的事实，或用 build_html.py、build_md.py 重新生成译文后，运行一次 --write。
只动声明这一块：HTML 是标题下的 <div class="note"><b>关于本译本：</b>…</div>，Markdown 是第 1 页标记之前的引用块。
博客导入时按「关于本译本」找到并换掉 HTML 的这一块，所以这几个字和不嵌套 </div> 的写法不要改。
仓库里的 PDF 页码和原版一一对应，不加声明；Release 的 PDF 由 build.py 加（文字用下面的 items）。
"""
import html, os, re, sys

from cards import ROOT, VERSIONS, Problem, dumps, load, read, sha256, write, zh_date

HTML_NOTE = re.compile(r'<div class="note"><b>关于本译本：</b>[\s\S]*?</div>\n')
MD_NOTE = re.compile(r"(?<=\n\n)(?:>[^\n]*\n)+(?=\n<!-- p\.1 -->\n)")


def strong_html(t):
    return f"<strong>{t}</strong>"


def link_html(t, url):
    return f'<a href="{html.escape(url)}">{t}</a>'


def strong_md(t):
    return f"**{t}**"


def link_md(t, url):
    return f"[{t}]({url})"


def separate_parts(card):
    """另行翻译的部分：2.2 节（……）和 N 个零散段落（……）"""
    tr = card["translation"]
    a, b = tr["section_2_2"]["pages"]
    text = f"2.2 节（化学与生物风险评估，原版第 {a}–{b} 页）"
    if tr["scattered"]["count"]:
        text += f"和 {tr['scattered']['count']} 个相关的零散段落（原版第 {'、'.join(map(str, tr['scattered']['pages']))} 页）"
    return text


def separate_text(card, strong):
    tr = card["translation"]
    s22 = tr["section_2_2"]
    if s22["status"] == "claude":
        return ""
    if s22["status"] == "english":
        return f"{separate_parts(card)}会触发 Claude 的安全机制，Claude 无法翻译，保留英文原文。"
    if s22["status"] != "separate":
        raise Problem(f"section_2_2.status 只能是 claude（和其他章节一样由 Claude 翻译）、separate（项目发起人另行翻译）或 english（保留英文），现在是 {s22['status']}")
    using = f"使用 {s22['tool']} " if s22["tool"] else ""
    text = f"{separate_parts(card)}会触发 Claude 的安全机制，Claude 无法翻译，由项目发起人{using}另行翻译，{strong('未经审校')}，阅读时请对照英文原版。"
    if tr["unverified_numbers"]:
        text += f"自动校验提示这部分有 {tr['unverified_numbers']} 处原文数字没有在译文里找到，未经核实。"
    return text


def paragraphs(site, card, strong, link):
    """译文文件开头的声明：三段"""
    src = card["source"]
    name = html.escape(src["title"], quote=False) if strong is strong_html else src["title"]
    return [
        f"本文是 Anthropic, PBC《{name}》（{zh_date(src['released'])}发布，{src['pages']} 页）的{strong('非官方简体中文译本')}，"
        f"版本 v{card['version']}（{card['date']}）。译者与 Anthropic 没有关联，译本未经其审阅或授权。仅供参考，一切以{link('英文原版', src['url'])}为准。",
        f"译文由 {card['translation']['model']} 翻译，经多轮 AI 交叉审校，{strong('没有人工逐句核对')}。{separate_text(card, strong)}",
        f"模型名、基准测试名、机构名及参考文献保留英文。原文及其中文字、图表、商标的权利归 Anthropic, PBC 所有。最新版与下载：{link('GitHub 仓库', site['repo'])}。",
    ]


def html_note(site, card):
    first, *rest = paragraphs(site, card, strong_html, link_html)
    rest[-1] += "左侧灰色数字为原版页码。"
    return ('<div class="note"><b>关于本译本：</b>' + first
            + "".join(f'<p style="margin:.6em 0 0">{t}</p>' for t in rest) + "</div>\n")


def md_note(site, card):
    first, *rest = paragraphs(site, card, strong_md, link_md)
    rest[-1] += "`<!-- p.N -->` 注释标记原版页码。"
    return "\n>\n".join(f"> {t}" for t in ["**关于本译本：** " + first, *rest]) + "\n"


def items(site, card):
    """完整声明：[(小标题或空, HTML)]，用在 Release 的 HTML 和 PDF 里"""
    src, tr = card["source"], card["translation"]
    e = html.escape
    separate = separate_text(card, strong_html)
    return [
        ("", f"本文是 Anthropic, PBC 于 {zh_date(src['released'])}发布的《{e(src['title'])}》（{src['pages']} 页）的<strong>非官方简体中文译本</strong>。"
             "译者与 Anthropic 没有任何关联，本译本未经 Anthropic 审阅或授权。"),
        ("翻译方式：", f"以原版 PDF 为源，由 {tr['model']} 以多代理方式翻译，经过两轮独立交叉审校和按章终审，图片里的文字译成中文后重绘。"
                  "<strong>没有人工逐句核对译文与原文</strong>，译文可能存在错译、漏译、数字或术语错误。"),
        *([("另行翻译的部分：" if tr["section_2_2"]["status"] == "separate" else "保留英文的部分：", separate)] if separate else []),
        ("版式：", "PDF 在原版每一页上擦除英文、排入中文，页码和图表位置与原版一一对应；中文比英文短，不少页面段落之间留有空白。"),
        ("原文：", f"{link_html('Anthropic 官网', src['url'])}。<strong>译本版本：</strong>v{card['version']}（{card['date']} 定稿）。"
                f"<strong>最新版与下载：</strong>{link_html('GitHub 仓库', site['repo'])}。"),
        ("", "译文仅供参考，一切以 Anthropic 官网的英文原版为准。译者不对译文的准确性、完整性及任何使用后果承担责任。"),
        ("", "原文及其中文字、图表、商标的全部权利归 Anthropic, PBC 所有。如权利人认为本文不宜公开，请发邮件到 "
             f"{link_html(e(site['contact']), 'mailto:' + site['contact'])}，维护者会立即删除。"),
    ]


def replaced(text, pattern, block, path):
    """把唯一的一处声明换成 block"""
    if len(pattern.findall(text)) != 1:
        raise Problem(f"{path}：应当正好有一处译者声明（HTML 找「关于本译本」，Markdown 找第 1 页标记前的引用块）")
    return pattern.sub(lambda _: block, text, count=1)


def updated(site, slug, root=ROOT):
    """{种类: (现在的文字, 应有的文字)}"""
    card = site["cards"][slug]
    out = {}
    for kind, pattern, block in (("html", HTML_NOTE, html_note(site, card)), ("md", MD_NOTE, md_note(site, card))):
        path = card["files"][kind]["path"]
        text = read(root, path)
        out[kind] = (text, replaced(text, pattern, block, path))
    return out


def main(argv):
    if argv not in ([], ["--write"]):
        sys.exit(__doc__)
    site, stale = load(), []
    try:
        for slug, card in site["cards"].items():
            for kind, (now, want) in updated(site, slug).items():
                path = card["files"][kind]["path"]
                if now != want:
                    stale.append(path)
                    if argv:
                        write(os.path.join(ROOT, path), want)
            if argv:
                for f in card["files"].values():
                    f["bytes"], f["sha256"] = os.path.getsize(os.path.join(ROOT, f["path"])), sha256(os.path.join(ROOT, f["path"]))
    except Problem as e:
        sys.exit(f"notice.py: {e}")
    if argv:
        write(os.path.join(ROOT, VERSIONS), dumps(site))
        print(f"更新了 {len(stale)} 个文件的声明")
    elif stale:
        sys.exit("这些文件的译者声明不是最新的，运行 notice.py --write：\n" + "\n".join(stale))
    else:
        print("译者声明都是最新的")


if __name__ == "__main__":
    main(sys.argv[1:])
