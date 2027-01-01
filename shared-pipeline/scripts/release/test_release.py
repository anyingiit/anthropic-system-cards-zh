"""发版脚本的测试：python3 -m unittest discover -s shared-pipeline/scripts/release"""
import copy, json, os, re, subprocess, sys, tempfile, unittest, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, cards, check, notice  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = cards.load()
LOG = "# 更新日志\n\n## [1.1.0] - 2026-12-31\n\n改了译文，见 [README](README.md)。\n\n## [1.0.0] - 2026-10-30\n\n首版。\n"
A, B = "a" * 40, "b" * 40


class Changelog(unittest.TestCase):
    def test_top_section_only(self):
        self.assertEqual(check.changelog_section(LOG, "1.1.0"), ("2026-12-31", "改了译文，见 [README](README.md)。\n"))

    def test_problems(self):
        for text, version, message in ((LOG, "1.0.0", "最上面的版本"), (LOG, "1.2.0", "最上面的版本"),
                                       (LOG.replace(" - 2026-12-31", ""), "1.1.0", "YYYY-MM-DD"),
                                       ("## [1.1.0] - 2026-12-31\n\n## [1.0.0] - 2026-10-30\n", "1.1.0", "是空的")):
            with self.assertRaisesRegex(cards.Problem, message):
                check.changelog_section(text, version)


class Repository(unittest.TestCase):
    """仓库现在的内容"""

    def test_consistent(self):
        site, bodies = check.check_all()
        self.assertEqual(set(bodies), set(site["cards"]))

    def test_mismatch_is_reported(self):
        slug = next(iter(SITE["cards"]))
        for path, value, message in ((("version",), "1.0", "不是 X.Y.Z"), (("tag",), "v1.0.0", "tag 应为"), (("date",), "2026-01-01", "日期不一致"),
                                     (("source", "pages"), 1, "README.md 里没有"), (("translation", "section_2_2", "pages"), [1, 2], "README.md 里没有"),
                                     (("files", "html", "sha256"), "0", "大小或 sha256"), (("source", "url"), "https://example.com", "声明不是最新")):
            site = copy.deepcopy(SITE)
            node = site["cards"][slug]
            for k in path[:-1]:
                node = node[k]
            node[path[-1]] = value
            with self.assertRaisesRegex(cards.Problem, message):
                check.check_card(site, slug)

    def test_notes_link_to_this_version(self):
        slug = "opus-5"
        notes = check.release_notes(SITE, slug, "见本目录的 [README](README.md)、[工具](../shared-pipeline/)。")
        base = f"{SITE['repo']}/blob/{SITE['cards'][slug]['tag']}"
        self.assertIn(f"[README]({base}/opus-5/README.md)", notes)
        self.assertIn(f"[工具]({base}/shared-pipeline)", notes)


class Pending(unittest.TestCase):
    def site(self, **versions):
        return {"cards": {s: {"title": s, "version": v, "tag": f"{s}/v{v}", "source": {"released": r}}
                          for (s, v), r in zip(versions.items(), ("2026-05-01", "2026-09-01"))}}

    def test_old_to_new_and_latest(self):
        todo = check.pending(self.site(old="1.0.0", new="1.0.0"), A, {}, set())
        self.assertEqual([(c["slug"], c["latest"]) for c in todo], [("old", False), ("new", True)])

    def test_released_is_skipped(self):
        todo = check.pending(self.site(old="1.0.1", new="1.0.0"), B, {"new/v1.0.0": A, "old/v1.0.0": A}, {"new/v1.0.0", "old/v1.0.0"})
        self.assertEqual([c["tag"] for c in todo], ["old/v1.0.1"])

    def test_stray_tag_and_older_version(self):
        with self.assertRaisesRegex(cards.Problem, "指向别的提交"):
            check.pending(self.site(old="1.0.0"), B, {"old/v1.0.0": A}, set())
        with self.assertRaisesRegex(cards.Problem, "比已发布的"):
            check.pending(self.site(old="1.0.0"), B, {}, {"old/v1.0.1"})


class Notice(unittest.TestCase):
    def card(self, **s22):
        site = copy.deepcopy(SITE)
        card = site["cards"]["opus-5"]
        card["translation"]["section_2_2"].update(s22)
        return site, card

    def test_blog_can_find_and_replace_it(self):
        # 博客 tools/syscard-import/release.py 用的正则
        for card in SITE["cards"].values():
            self.assertRegex(notice.html_note(SITE, card), r'^<div class="note"><b>关于本译本：</b>[^\0]*?</div>\n$')
            self.assertEqual(notice.html_note(SITE, card).count("<div"), 1)

    def test_who_translated_section_2_2(self):
        site, card = self.card(status="separate", tool="某工具")
        self.assertIn("使用 某工具 另行翻译，**未经审校**", notice.md_note(site, card))
        site, card = self.card(status="english")
        for text in (notice.md_note(site, card), str(notice.items(site, card))):
            self.assertIn("保留英文原文", text)
            self.assertNotIn("另行翻译", text)
        site, card = self.card(status="claude")
        for text in (notice.md_note(site, card), str(notice.items(site, card))):
            self.assertNotIn("2.2 节", text)
            self.assertNotIn("保留英文的部分", text)
        site, card = self.card(status="?")
        with self.assertRaises(cards.Problem):
            notice.md_note(site, card)

    def test_exactly_one_block(self):
        block = notice.html_note(SITE, SITE["cards"]["opus-5"])
        self.assertEqual(notice.replaced("前" + block + "后", notice.HTML_NOTE, block, "x"), "前" + block + "后")
        for text in ("没有", block + block):
            with self.assertRaises(cards.Problem):
                notice.replaced(text, notice.HTML_NOTE, block, "x")


class Build(unittest.TestCase):
    def test_names(self):
        self.assertEqual(cards.stem("opus-5", {"version": "1.0.0"}), "claude-opus-5-system-card-zh-unofficial-v1.0.0")
        self.assertEqual(cards.stem("claude-x", {"version": "1.0.0"}), "claude-x-system-card-zh-unofficial-v1.0.0")

    def test_chapters(self):
        self.assertEqual(build.chapters("<!-- p.1 -->\n# x\n<!-- p.3 -->\n\n## 1 **引言**\n### 1.1 y\n<!-- p.9 -->\n## 2 评估\n"), [("1 引言", 3), ("2 评估", 9)])

    def test_html_body_unchanged(self):
        for slug, card in SITE["cards"].items():
            raw = cards.read(cards.ROOT, card["files"]["html"]["path"])
            out = re.sub(r"<!-- sc-dl -->[\s\S]*?<!-- /sc-dl -->", "", build.release_html(SITE, slug))
            self.assertTrue(out == notice.HTML_NOTE.sub("", raw), slug)

    def test_smallest_card(self):
        slug = min(SITE["cards"], key=lambda s: SITE["cards"][s]["files"]["pdf"]["bytes"])
        name = cards.stem(slug, SITE["cards"][slug])
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "dist")
            subprocess.run([sys.executable, os.path.join(HERE, "build.py"), slug, out], check=True, capture_output=True)
            self.assertEqual(sorted(os.listdir(out)), sorted([name + ".pdf", name + ".html", name + "-markdown.zip", "SHA256SUMS.txt"]))
            doc = build.pymupdf.open(os.path.join(out, name + ".pdf"))
            goto = [l["page"] for l in doc[0].get_links() if l["kind"] == build.pymupdf.LINK_GOTO]
            toc = build.chapters(cards.read(cards.ROOT, SITE["cards"][slug]["files"]["md"]["path"]))
            self.assertEqual(sorted(goto), sorted(p for _, p in toc))  # 原版第 N 页 = 本文件从 0 数的第 N 页
            with zipfile.ZipFile(os.path.join(out, name + "-markdown.zip")) as z:
                self.assertEqual(z.read(f"{name}/{name}.md").decode(), cards.read(cards.ROOT, SITE["cards"][slug]["files"]["md"]["path"]))


class Publish(unittest.TestCase):
    """publish.sh：用假的 gh 看它依次做了什么"""
    GH = """#!/usr/bin/env python3
import os, sys
a = sys.argv[1:]
moved = os.environ["MOVED"] and "release create" in open(os.environ["LOG"]).read()
open(os.environ["LOG"], "a").write(" ".join(a) + "\\n")
if "commits/main" in " ".join(a) or "git/ref/tags" in " ".join(a): print(os.environ["MOVED"] if moved else os.environ["HEAD"])
"""

    def run_it(self, head, files=4, moved=""):
        with tempfile.TemporaryDirectory() as tmp:
            def put(path, text=""):
                os.makedirs(os.path.dirname(os.path.join(tmp, path)), exist_ok=True)
                cards.write(os.path.join(tmp, path), text)
            put("bin/gh", self.GH)
            os.chmod(os.path.join(tmp, "bin/gh"), 0o755)
            put("log")
            todo = [{"slug": s, "tag": f"{s}/v1.0.0", "name": f"{s} 中文 译本", "latest": s == "b"} for s in "ab"]
            put("pending.json", json.dumps(todo))
            for s in "ab":
                for i in range(files):
                    put(f"dist/{s}/f{i}")
            env = {**os.environ, "PATH": f"{tmp}/bin:{os.environ['PATH']}", "LOG": f"{tmp}/log", "HEAD": head, "MOVED": moved, "GH_REPO": "o/r", "RUNNER_TEMP": tmp}
            r = subprocess.run(["bash", os.path.join(HERE, "publish.sh"), A, f"{tmp}/pending.json", f"{tmp}/notes", f"{tmp}/dist"], env=env, capture_output=True, text=True)
            return r, [l for l in cards.read(tmp, "log").split("\n") if l.startswith("release")]

    def test_draft_then_public_in_order(self):
        r, log = self.run_it(A)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([l.split()[1:3] for l in log], [["create", "a/v1.0.0"], ["edit", "a/v1.0.0"], ["create", "b/v1.0.0"], ["edit", "b/v1.0.0"]])
        self.assertIn("--draft ", log[0])
        self.assertTrue(log[1].endswith("--draft=false --latest=false") and log[3].endswith("--draft=false --latest=true"))

    def test_main_moved_or_files_missing(self):
        r, log = self.run_it(B)
        self.assertEqual((r.returncode, log), (0, []))
        r, log = self.run_it(A, moved=B)  # 传附件时 main 有了新提交：只留草稿，不公开
        self.assertEqual((r.returncode, [l.split()[1] for l in log]), (0, ["create"]))
        r, log = self.run_it(A, files=3)
        self.assertEqual((r.returncode != 0, log), (True, []))


if __name__ == "__main__":
    unittest.main()
