"""翻译说明.md for a card. usage: gen_notes_md.py <key> <out.md>"""
import json, sys, os, glob, re, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardmeta import meta
K, OUT = sys.argv[1:3]
W = f'/mnt/project-files/{K}-zh/work'
M = meta(K)
NEW = K == 'opus56-sonnet56'
WHO = 'Claude' if NEW else 'Claude Opus 5.5（`claude-opus-5-5`）'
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
C22 = json.load(open(f'{W}/claude22.json')) if os.path.exists(f'{W}/claude22.json') else {}
REDONE = C22.get('redone')  # 首版 2.2 节由项目发起人另行翻译，后来由 Claude 重译
L = []
L.append(f'# 翻译说明\n')
L.append(f'本目录收录 Anthropic《{M["title_en"]}》（{M["date_zh"]}，{NP} 页）的简体中文译本《{M["title_zh"]}》，'
         '提供 PDF（尽量保留原版版式）、HTML 和 Markdown 三个版本。\n')
L.append('## 译者与流程\n')
if REDONE:
    L.append(f'- 首版（v1.0.0）的正文和图片由 {WHO}翻译，2.2 节除外。流程是：原文 PDF 逐页抽取 → 分批翻译 → 两轮独立交叉审校 → 按章统一术语和首次括注 → 图片中文化与独立复核 → 排版 → 逐页对照原版检查。')
    L.append(f'- v1.1.0 由 Claude 对照英文把全书重新读了一遍：重译 2.2 节，改掉译错和不顺的句子，统一各卡之间的用词，并重画了大部分图片（全书共 {nz} 张，{len(F)} 个文本单元）。')
else:
    L.append(f'- {"除下文说明的保留英文部分外，" if p22 else ""}全部正文（{len(F)} 个文本单元）和 {nz} 张图片由 {WHO} 翻译。'
             '流程是：原文 PDF 逐页抽取 → 分批翻译 → 两轮独立交叉审校 → 按章统一术语和首次括注 → 图片中文化与独立复核 → 排版 → 逐页对照原版检查并修复版式。'
             + ('' if NEW else '每个参与的代理都报告了自己的模型 ID，全部为 `claude-opus-5-5`；中途遇到用量上限时只是暂停后续跑，没有发生模型回退。'))
L.append('- 翻译只以原版 PDF 为源，不使用任何从 PDF 转出的纯文本。')
L.append('- 沿用仓库里其他系统卡共用的术语表，并补充了本卡新出现的术语，译名在各卡之间保持一致。\n' if NEW else '- 仓库里各份系统卡共用一份术语表，译名在各卡之间保持一致。\n')
if M['user22']:
    Z22 = json.load(open(f'{W}/ret22/zh_2_2.json'))
    S22 = set(ex['excluded_2_2'] + bl); UL = list(U.values()); pos = {u['id']: n for n, u in enumerate(UL)}
    pn = lambda i: bool(re.fullmatch(r'\s*\d{1,3}\s*', U[i]['text'])) if i in U else False
    # text units of the pack (as build_pack22 selects them) missing from the return, plus tails chained to a page number
    left = [u['id'] for u in UL if u['id'] not in Z22 and u['kind'] not in ('image', 'toc', 'code')
            and re.search(r'[A-Za-z]{2,}', html.unescape(re.sub(r'<[^>]+>', '', u['text'])))
            and ((u['id'] in S22 and not u.get('cont_of'))
                 or (u.get('cont_of') and pn(u['cont_of']) and u['id'] not in json.load(open(f'{W}/trans/render.json'))
                     and any(v['id'] in S22 for v in UL[max(0, pos[u['id']] - 3):pos[u['id']]])))]
    figs22 = sorted(f[:-5] for f in os.listdir(f'{W}/ret22/spec'))
    L.append('## 2.2 节及相关段落：由项目发起人另行翻译\n')
    L.append(f'1. **为什么 Claude 不翻译**：2.2 节（化学与生物风险评估，原文第 {p22[0]}–{p22[-1]} 页）'
             + (f'以及摘要、风险结论等处的 {len(bl)} 个零散段落（原文第 {"、".join(map(str, blp))} 页）' if bl else '')
             + '的内容会触发 Anthropic 的安全分类器，Claude 无法翻译。翻译 Opus 5.5 系统卡时，这一节曾导致子代理拒绝、主会话被拦截并回退到其他模型，'
             '所以这次在动手前就用脚本按标题定位了 2.2 节，整节不交给任何模型；零散段落被单独拆成小批次，被拦截后按项目约定不重试、不绕过。')
    L.append(f'2. **译文来源**：脚本把上述内容打成自译资源包（Claude 没有阅读其中内容），由项目发起人另行翻译后交回。'
             f'交回的包先用包内自检脚本（格式、标签、数字检查）校验通过，再由脚本合入：正文 {len(Z22)} 个单元，'
             f'图片 {len(figs22)} 张（按标签表和补充标签表在原图上重绘）。目录和书签随之重新生成，2.2 节标题旁的译注改为说明译文来源。')
    L.append('3. **未经 Claude 审校**：这部分译文 Claude 没有阅读、也没有审校；自检脚本只检查格式和数字，不检查语义，排版也未做逐页人工式目视检查。'
             '这部分的术语、文风与其他章节可能不完全一致。')
    if left:
        lp = sorted({U[i]['page'] for i in left})
        why = ('：这些是跨页段落在下一页的后半段，抽取时被误接到页码上，没有进入资源包，因此前半段为中文、后半段仍是英文'
               if all(U[i].get('cont_of') for i in left) else '不在交回的译文中，暂保留英文')
        L.append(f'4. **仍为英文的残留**：{len(left)} 个单元（原文第 {"、".join(map(str, lp))} 页）{why}。')
    L.append(f'{5 if left else 4}. **资源包**：`section-2.2/{K}_2.2_翻译资源包.zip` 是当初发出的原始资源包，'
             '交回的译文与标签表保存在 `pipeline/ret22/`。\n')
elif p22:
    L.append('## 保留英文的部分及原因\n')
    L.append(f'1. **2.2 节**（化学与生物风险评估，原文第 {p22[0]}–{p22[-1]} 页，正文 {len(ex["excluded_2_2"])} 个单元'
             + (f'、{fig22} 张图' if fig22 else '') + '）：这一节的内容会触发 Anthropic 的安全分类器，Claude 无法翻译。'
             f'翻译 Opus 5.5 系统卡时，这一节曾导致子代理拒绝、主会话被拦截并回退到其他模型，所以这次在动手前就用脚本按标题定位了{"" if NEW else "每份卡的 "}2.2 节，'
             '整节不交给任何模型，保留英文原文，并在节标题旁加译注。2.2 节的小节标题在目录和书签中也保持英文。')
    if bl:
        L.append(f'2. **其他零散段落**（{len(bl)} 个单元，原文第 {"、".join(map(str, blp))} 页）：这些段落位于摘要、风险评估结论等处，'
                 '同样讨论化学与生物风险。翻译前预扫描时它们被单独拆成小批次、交给彼此隔离的代理处理；这些批次被安全分类器拦下，'
                 '按项目约定不重试、不绕过，保留英文原文，并在所在页顶部加译注。')
    L.append(f'{"3" if bl else "2"}. **自译资源包**：`section-2.2/{K}_2.2_翻译资源包.zip` 由脚本生成（Claude 没有阅读其中内容），'
             '包含上述全部保留英文的条目、填写模板、图片标签表、术语表、风格指南和自检脚本。'
             '如果日后用其他方式翻译这些内容并交回，可以只用脚本合入（格式校验、排版、重新生成目录和书签），流程与 Opus 5.5 的 2.2 节相同。\n')
else:
    L.append('## 2.2 节也由 Claude 翻译\n')
    head = f'2.2 节（化学与生物风险评估，原文第 {C22["pages"][0]}–{C22["pages"][1]} 页，正文 {C22["units"]} 个单元、{C22["figures"]} 张图）'
    sc = C22.get('scattered') or 0
    if REDONE:
        L.append(head + (f'和其他章节里 {sc} 个零散段落（原文第 {"、".join(map(str, C22["scattered_pages"]))} 页）' if sc else '')
                 + '在首版里会触发 Claude 的安全机制，当时由项目发起人用其他工具翻译，没有经过审校。v1.1.0 由 Claude 对照英文全部重译并校对了两轮，'
                 '没有一条被拒，图也全部重画。首版那一节的译文可以在 Git 历史里找到。\n')
    else:
        L.append(head + '先按小节切成小批试译，没有一条被拒，所以整节由 Claude 译完，校对、统稿、图片复核和逐页检查的流程与其他章节相同。\n')
L.append('## 版式说明与已知局限\n')
L.append(f'- 排版方式是在原版 PDF 每一页上擦除英文文本、在原位置排入中文，因此页码、图表位置、目录页码与原版一一对应。'
         f'{"除 2.2 节外，" if NEW and p22 else ""}{"首版" if REDONE else ""}全卡逐页对照原版做了视觉检查，共发现 {qa} 处问题并逐一修复后复查；{"v1.1.0 重新排版后用脚本逐页与首版比对，并抽查了改动较多的页面；" if REDONE else ""}仍有少量外观差异未处理，见下。')
L.append('- 中文比英文短，为了让每页内容与原版对应，不少页面的段落之间留有空白。')
L.append('- 文中指向本文档其他章节的内部链接（如「第 4.1 节」）在擦除英文时丢失，目前只保留文字，不可点击；指向外部网址的链接保留。')
L.append('- 原文中个别 emoji、对话记录中高亮标记的底色，在中文版里可能缺失或与原版不同。')
L.append('- 图片中的模型名、基准测试名以及部分沿用英文的取值（如推理强度 low / high / max）保持英文，与正文一致。')
L.append('- 参考文献、模型名、基准测试名、代码和链接保持英文。')
L.append('- 如与英文原版有出入，以英文原版为准。\n')
L.append('## 目录结构\n')
L.append('| 路径 | 内容 |\n|---|---|')
L.append(f'| `{M["title_zh"].replace(" ", "_")}_中文.pdf` | 中文 PDF |')
L.append(f'| `{M["title_zh"].replace(" ", "_")}_中文.html` | 单文件 HTML（图片内嵌） |')
L.append('| `md/` | Markdown 版本及其图片 |')
if p22:
    L.append('| `section-2.2/` | 保留英文部分的自译资源包 |')
L.append('| `pipeline/` | 本卡的翻译工程文件：抽取的文本单元、译文与审校记录、终审日志、图片规格、版式检查与修复文件 |')
L.append('\n共用的脚本、提示词、术语表和风格指南在仓库根目录的 [`shared-pipeline/`](../shared-pipeline/)。')
open(OUT, 'w').write('\n'.join(L) + '\n')
print('wrote', OUT)
