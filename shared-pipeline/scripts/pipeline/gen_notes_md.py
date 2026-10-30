"""翻译说明.md for a card. usage: gen_notes_md.py <key> <out.md>"""
import json, sys, os, glob, re, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardmeta import meta
K, OUT = sys.argv[1:3]
W = f'/mnt/project-files/{K}-zh/work'
M = meta(K)
import pymupdf
NP = pymupdf.open(f'/mnt/project-files/{K}-zh/src/original.pdf').page_count
U = {u['id']: u for u in json.load(open(f'{W}/units.json'))}
ex = json.load(open(f'{W}/excluded.json'))
bl = ex.get('blocked', [])
blp = sorted({U[i]['page'] for i in bl})
imgs = json.load(open(f'{W}/images/meta.json'))
nz = len([m for m in imgs if os.path.exists(f'{W}/images/zh/{m["name"]}')])
p22 = M['pages22']
fig22 = len([m for m in imgs if m['page'] in p22 and not os.path.exists(f'{W}/images/zh/{m["name"]}')])
F = json.load(open(f'{W}/trans/all.final.json'))
qa = sum(len(open(f).read().splitlines()) - 1 for f in glob.glob(f'{W}/qa/qa_*.tsv'))
fixes = len(glob.glob(f'{W}/layout.d/*.json')) + len(glob.glob(f'{W}/render_overrides.d/*.json'))
L = []
L.append(f'# 翻译说明\n')
L.append(f'本目录收录 Anthropic《{M["title_en"]}》（{M["date_zh"]}，{NP} 页）的简体中文译本《{M["title_zh"]}》，'
         '提供 PDF（尽量保留原版版式）、HTML 和 Markdown 三个版本。\n')
L.append('## 译者与流程\n')
L.append(f'- 除下文说明的保留英文部分外，全部正文（{len(F)} 个文本单元）和 {nz} 张图片由 Claude Opus 5.5（`claude-opus-5-5`）翻译。'
         '流程是：原文 PDF 逐页抽取 → 分批翻译 → 两轮独立交叉审校 → 按章统一术语和首次括注 → 图片中文化与独立复核 → 排版 → 逐页对照原版检查并修复版式。'
         '每个参与的代理都报告了自己的模型 ID，全部为 `claude-opus-5-5`；中途遇到用量上限时只是暂停后续跑，没有发生模型回退。')
L.append('- 翻译只以原版 PDF 为源，不使用任何从 PDF 转出的纯文本。')
L.append('- 9 份系统卡（本仓库除 Opus 5.5 外的其余卡）共用一份术语表（在 Opus 5.5 术语表基础上扩充、经多代理裁决），译名在各卡之间保持一致。\n')
L.append('## 保留英文的部分及原因\n')
L.append(f'1. **2.2 节**（化学与生物风险评估，原文第 {p22[0]}–{p22[-1]} 页，正文 {len(ex["excluded_2_2"])} 个单元'
         + (f'、{fig22} 张图' if fig22 else '') + '）：这一节的内容会触发 Anthropic 的安全分类器，Claude 无法翻译。'
         '翻译 Opus 5.5 系统卡时，这一节曾导致子代理拒绝、主会话被拦截并回退到其他模型，所以这次在动手前就用脚本按标题定位了每份卡的 2.2 节，'
         '整节不交给任何模型，保留英文原文，并在节标题旁加译注。2.2 节的小节标题在目录和书签中也保持英文。')
if bl:
    L.append(f'2. **其他零散段落**（{len(bl)} 个单元，原文第 {"、".join(map(str, blp))} 页）：这些段落位于摘要、风险评估结论等处，'
             '同样讨论化学与生物风险。翻译前预扫描时它们被单独拆成小批次、交给彼此隔离的代理处理；这些批次被安全分类器拦下，'
             '按项目约定不重试、不绕过，保留英文原文，并在所在页顶部加译注。')
L.append(f'{"3" if bl else "2"}. **自译资源包**：`section-2.2/{K}_2.2_翻译资源包.zip` 由脚本生成（Claude 没有阅读其中内容），'
         '包含上述全部保留英文的条目、填写模板、图片标签表、术语表、风格指南和自检脚本。'
         '如果日后用其他方式翻译这些内容并交回，可以只用脚本合入（格式校验、排版、重新生成目录和书签），流程与 Opus 5.5 的 2.2 节相同。\n')
L.append('## 版式说明与已知局限\n')
L.append(f'- 排版方式是在原版 PDF 每一页上擦除英文文本、在原位置排入中文，因此页码、图表位置、目录页码与原版一一对应。'
         f'全卡逐页对照原版做了视觉检查，共发现 {qa} 处问题并逐一修复后复查；仍有少量外观差异未处理，见下。')
L.append('- 中文比英文短，为了让每页内容与原版对应，不少页面的段落之间留有空白。')
L.append('- 文中指向本文档其他章节的内部链接（如「第 4.1 节」）在擦除英文时丢失，目前只保留文字，不可点击；指向外部网址的链接保留。')
L.append('- 原文中个别 emoji、对话记录中高亮标记的底色，在中文版里可能缺失或与原版不同。')
L.append('- 图片中的模型名、基准测试名以及部分沿用英文的取值（如推理强度 low / high / max）保持英文，与正文一致。')
L.append('- 参考文献、模型名、基准测试名、代码和链接保持英文。')
L.append('- 如与英文原版有出入，以英文原版为准。\n')
L.append('## 目录结构\n')
L.append('| 路径 | 内容 |\n|---|---|')
L.append(f'| `{M["title_zh"].replace(" ", "_")}.pdf` | 中文 PDF |')
L.append(f'| `{M["title_zh"].replace(" ", "_")}.html` | 单文件 HTML（图片内嵌） |')
L.append('| `md/` | Markdown 版本及其图片 |')
L.append('| `section-2.2/` | 保留英文部分的自译资源包 |')
L.append('| `pipeline/` | 本卡的翻译工程文件：抽取的文本单元、译文与审校记录、终审日志、图片规格、版式检查与修复文件 |')
L.append('\n共用的脚本、提示词、术语表和风格指南在仓库根目录的 [`shared-pipeline/`](../shared-pipeline/)。')
open(OUT, 'w').write('\n'.join(L) + '\n')
print('wrote', OUT)
