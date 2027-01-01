# 共用翻译工程文件

本目录是各份系统卡共用的翻译流水线，各卡自己的数据和记录在各卡目录的 `pipeline/` 下。Opus 5.5 是最早译的一份，首版用的单卡脚本、提示词和字体留在它自己的 `pipeline/` 里，从 v1.1.0 起也用这里的流水线。

| 路径 | 内容 |
|---|---|
| `glossary/glossary_all.tsv` | 统一术语表（Opus 5.5 术语表 + 各卡新增术语经多代理裁决后合并） |
| `glossary/candidates/` | 各卡抽取的候选术语 |
| `prompts/` | 翻译、两轮审校、按章终审、图片中文化与复核、逐页版式检查与修复的提示词，以及风格指南 |
| `scripts/` | PDF 抽取、分批、术语分发等脚本 |
| `scripts/pipeline/` | 汇总、终审补丁、目录、PDF 排版（render_pdf.py）、书签、HTML/MD 生成、译注、2.2 资源包、版式修复工具 |
| `scripts/images/` | 图片 OCR、标注与重绘脚本；`paint3.py` 重画图表里的文字，`card.py` 重画对话记录和长文图（v1.1.0 起用这两个） |
| `scripts/review/` | v1.1.0 复校用的脚本：合并各卡修改、统一跨卡用词 |
| `scripts/release/` | 译者声明、发版检查、生成 Release 附件（见 [维护与发版](../docs/维护与发版.md)） |
| `workflows/` | 编排多代理的工作流脚本 |
| `fonts/` | 排版字体（全部卡用到的字的子集）及生成、核对脚本 |

排版字体按全部卡用到的字取子集放在 [`fonts/`](fonts/)（见那里的 README）；排新卡时如果出现新字，按 README 重新生成，或自行获取完整字体后放到 `FONTDIR`。
