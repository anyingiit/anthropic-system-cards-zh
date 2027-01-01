#!/usr/bin/env python3
"""发版检查：versions.json、CHANGELOG、README、文件校验和、译者声明是否一致，哪些卡的版本还没发过。只用标准库。

    python3 shared-pipeline/scripts/release/check.py                # 本地检查（不联网）
    python3 shared-pipeline/scripts/release/check.py --notes 目录    # 另把各卡的 Release 说明写成 目录/<卡目录>.md

在 GitHub Actions 里（有 GITHUB_REPOSITORY 和 GH_TOKEN）还会查已有的 tag 和 Release，把结果写进 GITHUB_OUTPUT：
  pending  还没发过的卡，JSON 数组，按原版发布日期从旧到新；每项有 slug、tag、name（Release 标题）、latest
  build    这次要构建的卡目录，JSON 数组：就是 pending；PR 上没有待发的卡时拿最新的一份试构建
  publish  true：会发布。条件是 main 分支、不是 PR、仓库是公开的；私有仓库只检查，不构建也不发布
"""
import argparse, json, os, re, subprocess, sys

import notice
from cards import ROOT, VERSIONS, Problem, dumps, load, old_to_new, read, sha256, zh_date


def semver(text):
    m = re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", text)
    if not m:
        raise Problem(f"版本号 {text} 不是 X.Y.Z 的形式")
    return tuple(map(int, m.groups()))


def changelog_section(text, version, path="CHANGELOG.md"):
    """(日期, 正文)：`## [X.Y.Z] - 日期` 这一节去掉标题行的内容；它必须是最上面的一个版本"""
    heads = list(re.finditer(r"^## \[(\d+\.\d+\.\d+)\](.*)$", text, re.M))
    if not heads or heads[0].group(1) != version:
        raise Problem(f"{path} 最上面的版本应是「## [{version}] - 日期」，现在是 {heads[0].group(1) if heads else '空的'}")
    date = re.fullmatch(r" - (\d{4}-\d{2}-\d{2})\s*", heads[0].group(2))
    if not date:
        raise Problem(f"{path} 的标题应写成「## [{version}] - YYYY-MM-DD」")
    body = text[heads[0].end():heads[1].start() if len(heads) > 1 else len(text)].strip()
    if not body:
        raise Problem(f"{path} 里 {version} 这一节是空的")
    return date.group(1), body + "\n"


def check_card(site, slug, root=ROOT):
    """核对一份卡，返回 CHANGELOG 里当前版本的正文"""
    card = site["cards"][slug]
    version, src, tr = card["version"], card["source"], card["translation"]
    semver(version)
    if card["tag"] != f"{slug}/v{version}":
        raise Problem(f"{VERSIONS}：{slug} 的 tag 应为 {slug}/v{version}，现在是 {card['tag']}")
    date, body = changelog_section(read(root, slug, "CHANGELOG.md"), version, f"{slug}/CHANGELOG.md")
    if date != card["date"]:
        raise Problem(f"{slug} {version} 的日期不一致：CHANGELOG.md 是 {date}，{VERSIONS} 是 {card['date']}")

    readme = read(root, slug, "README.md")
    a, b = tr["section_2_2"]["pages"]
    expected = [f"**v{version}**（{date}）", f"《{src['title']}》（{zh_date(src['released'])}，{src['pages']} 页）", f"第 {a}–{b} 页"]
    if tr["scattered"]["count"]:
        expected.append(f"{tr['scattered']['count']} 个零散段落（原文第 {'、'.join(map(str, tr['scattered']['pages']))} 页）")
    if tr["section_2_2"]["tool"]:
        expected.append(f"使用 **{tr['section_2_2']['tool']}** 翻译")
    expected += [f"`{os.path.basename(card['files'][k]['path'])}`" for k in ("pdf", "html")]
    for text in expected:
        if text not in readme:
            raise Problem(f"{slug}/README.md 里没有「{text}」，和 {VERSIONS} 对不上")
    row = next((l for l in read(root, "README.md").split("\n") if l.startswith("|") and f"]({slug}/)" in l), None)
    if not row or zh_date(src["released"]) not in row or f"[v{version}]({slug}/CHANGELOG.md)" not in row:
        raise Problem(f"根目录 README.md 的表格缺 {slug} 这一行，或原版发布日期、译文版本（v{version}）不对")

    for kind, f in card["files"].items():
        path = os.path.join(root, f["path"])
        if not os.path.isfile(path):
            raise Problem(f"{f['path']} 不存在")
        if os.path.getsize(path) != f["bytes"] or sha256(path) != f["sha256"]:
            raise Problem(f"{f['path']} 和 {VERSIONS} 里的大小或 sha256 不同：改了译文要升版本号，再运行 notice.py --write")
    for kind, (now, want) in notice.updated(site, slug, root).items():
        if now != want:
            raise Problem(f"{card['files'][kind]['path']} 的译者声明不是最新的，运行 notice.py --write")
        if kind == "html" and f"<title>{card['title']}</title>" not in now:
            raise Problem(f"{card['files'][kind]['path']} 的 <title> 不是 {card['title']}")
    return body


def check_all(root=ROOT):
    """核对全部卡，返回 (versions.json, {目录: CHANGELOG 正文})"""
    site = load(root)
    if read(root, VERSIONS) != dumps(site):
        raise Problem(f"{VERSIONS} 的排版不统一，运行 notice.py --write")
    dirs = {d for d in os.listdir(root) if os.path.isfile(os.path.join(root, d, "CHANGELOG.md"))}
    if dirs != set(site["cards"]):
        raise Problem(f"{VERSIONS} 和卡目录对不上：{'、'.join(sorted(dirs ^ set(site['cards'])))}")
    return site, {slug: check_card(site, slug, root) for slug in site["cards"]}


def release_notes(site, slug, body):
    """Release 说明：CHANGELOG 里这一节（相对链接换成这个版本的网址），加几句声明"""
    card = site["cards"][slug]
    base = f"{site['repo']}/blob/{card['tag']}"
    body = re.sub(r"\]\((?!https?://|#|mailto:)([^)\s]+)\)", lambda m: f"]({base}/{os.path.normpath(os.path.join(slug, m.group(1)))})", body)
    src = card["source"]
    return (f"{body.strip()}\n\n**非官方译本**：译自 Anthropic, PBC《{src['title']}》（{zh_date(src['released'])}，{src['pages']} 页），"
            f"译者与 Anthropic 没有关联。AI 翻译，没有人工逐句核对，一切以[英文原版]({src['url']})为准。\n\n"
            "附件里的 PDF 和 HTML 加了译者声明，PDF 比原版多首末两页，所以原版第 N 页是 PDF 第 N+1 页。\n")


def pending(site, commit, tags, releases):
    """还没发过的卡。tags：{名字: 提交号}；releases：已公开的 Release 对应的 tag 名"""
    order, out = old_to_new(site), []
    for slug, card in order:
        tag = card["tag"]
        if tag in releases:
            continue
        if tags.get(tag, commit) != commit:
            raise Problem(f"tag {tag} 已存在但没有 Release，而且指向别的提交 {tags[tag][:7]}：先弄清它是怎么来的，再删掉 tag 或升版本号")
        newer = [t for t in releases if re.fullmatch(re.escape(slug) + r"/v\d+\.\d+\.\d+", t) and semver(t.split("/v")[1]) > semver(card["version"])]
        if newer:
            raise Problem(f"{tag} 比已发布的 {newer[0]} 旧")
        out.append({"slug": slug, "tag": tag, "name": f"{card['title']} 中文译本（非官方）v{card['version']}", "latest": slug == order[-1][0]})
    return out


def github_state(site):
    repo, commit = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_SHA"]

    def api(path, jq):
        return subprocess.run(["gh", "api", "--paginate", path, "--jq", jq], check=True, capture_output=True, text=True).stdout.split("\n")[:-1]

    tags = dict(l.split(" ") for l in api(f"repos/{repo}/tags?per_page=100", '.[] | .name + " " + .commit.sha'))
    releases = set(api(f"repos/{repo}/releases?per_page=100", ".[] | select(.draft | not) | .tag_name"))
    public = api(f"repos/{repo}", ".private") == ["false"]
    return pending(site, commit, tags, releases), public


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--notes", help="把各卡的 Release 说明写到这个目录")
    a = ap.parse_args()
    actions = bool(os.environ.get("GITHUB_ACTIONS"))
    try:
        site, bodies = check_all()
        out = {}
        if os.environ.get("GITHUB_REPOSITORY"):
            todo, public = github_state(site)
            pr = os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
            publish = public and not pr and os.environ.get("GITHUB_REF") == "refs/heads/main" and bool(todo)
            build = [c["slug"] for c in todo] if pr or publish else []
            if pr and not build:
                build = [old_to_new(site)[-1][0]]
            out = {"pending": json.dumps(todo, ensure_ascii=False), "build": json.dumps(build), "publish": json.dumps(publish)}
            if todo and not public and not pr:
                print(f"::notice::仓库是私有的，{len(todo)} 份卡的 Release 先不发；公开后在 Actions 页面手动运行 Release 工作流就会发布")
    except Problem as e:
        sys.exit(("::error::" if actions else "") + f"发版检查没过：{e}")
    if a.notes:
        os.makedirs(a.notes, exist_ok=True)
        for slug, body in bodies.items():
            with open(os.path.join(a.notes, f"{slug}.md"), "w", encoding="utf-8") as f:
                f.write(release_notes(site, slug, body))
    print(f"{len(bodies)} 份卡都一致" + ("" if out else "（没查有没有发过：不在 GitHub Actions 里）"))
    for k, v in out.items():
        print(f"{k}={v}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.writelines(f"{k}={v}\n" for k, v in out.items())


if __name__ == "__main__":
    main()
