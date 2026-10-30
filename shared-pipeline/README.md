# 共用翻译工程文件

本目录是除 Opus 5.5 以外 9 份系统卡共用的翻译流水线，各卡自己的数据和记录在各卡目录的 `pipeline/` 下。

| 路径 | 内容 |
|---|---|
| `glossary/glossary_all.tsv` | 统一术语表（Opus 5.5 术语表 + 各卡新增术语经多代理裁决后合并） |
| `glossary/candidates/` | 各卡抽取的候选术语 |
| `prompts/` | 翻译、两轮审校、按章终审、图片中文化与复核、逐页版式检查与修复的提示词，以及风格指南 |
| `scripts/` | PDF 抽取、分批、术语分发等脚本 |
| `scripts/pipeline/` | 汇总、终审补丁、目录、PDF 排版（render_pdf.py）、书签、HTML/MD 生成、译注、2.2 资源包、版式修复工具 |
| `scripts/images/` | 图片 OCR、标注与重绘脚本 |
| `workflows/` | 编排多代理的工作流脚本 |

字体（Noto CJK、Lora、Poppins、Roboto Mono）未收录，请自行获取后放到 `FONTDIR`。
