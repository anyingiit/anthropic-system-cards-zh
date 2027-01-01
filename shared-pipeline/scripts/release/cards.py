"""发版脚本共用：读写 versions.json、算文件名。只用标准库。

versions.json 是单一来源：每份卡的名称、版本、日期、文件校验和，以及译者声明要用的事实（原版日期、页数、地址、
哪些部分是另行翻译的）。声明、发版检查、Release 附件都从这里取；加新卡只要在这里加一项。
"""
import hashlib, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
VERSIONS = "versions.json"


class Problem(Exception):
    """能直接告诉维护者怎么改的问题"""


def read(*path):
    with open(os.path.join(*path), encoding="utf-8", newline="") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def load(root=ROOT):
    return json.loads(read(root, VERSIONS))


def dumps(site):
    """versions.json 的写法：缩进 2 格，数字数组写成一行"""
    text = json.dumps(site, ensure_ascii=False, indent=2)
    return re.sub(r"\[\n\s+([\d,\s]+?)\n\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)) + "]", text) + "\n"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def stem(slug, card):
    """Release 附件名（不含扩展名）：claude-<目录>-system-card-zh-unofficial-vX.Y.Z"""
    name = slug if slug.startswith("claude-") else f"claude-{slug}"
    return f"{name}-system-card-zh-unofficial-v{card['version']}"


def zh_date(iso):
    y, m, d = iso.split("-")
    return f"{y} 年 {int(m)} 月 {int(d)} 日"


def old_to_new(site):
    """[(目录, 卡)]，按原版发布日期从旧到新：发布按这个顺序，最新的卡最后发"""
    return sorted(site["cards"].items(), key=lambda x: (x[1]["source"]["released"], x[0]))
