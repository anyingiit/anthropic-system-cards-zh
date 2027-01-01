# Anthropic 模型系统卡 · 中文译本（非官方）

Anthropic 每发布一个模型，会同时发布一份系统卡（System Card），说明这个模型的能力、风险和安全评估。本仓库收录它们的简体中文译本。

**这是非官方译文，与 Anthropic 没有关联**，也未经其审阅或授权。由 AI 翻译和审校，没有人工逐句核对，仅供参考，一切以英文原版为准。

## 在线阅读与下载

- [在线阅读](https://douseful.eu.org/translations/system-cards/)
- [下载 PDF、HTML 或 Markdown](https://github.com/anyingiit/anthropic-system-cards-zh/releases)（每份系统卡一个 Release）

| 系统卡 | 原版发布日期 | 页数 | 译文版本 | 说明 |
|---|---|---|---|---|
| [Claude Opus 5.6 and Sonnet 5.6 System Card](opus-5.6-sonnet-5.6/) | 2026 年 12 月 21 日 | 276 | [v1.0.0](opus-5.6-sonnet-5.6/CHANGELOG.md) | 全书由 Claude 翻译，含 2.2 节 |
| [Claude Haiku 5.5 System Card](haiku-5.5/) | 2026 年 10 月 7 日 | 144 | [v1.0.0](haiku-5.5/CHANGELOG.md) | 2.2 节由项目发起人另行翻译 |
| [Claude Sonnet 5.5 System Card](sonnet-5.5/) | 2026 年 9 月 28 日 | 148 | [v1.0.0](sonnet-5.5/CHANGELOG.md) | 2.2 节由项目发起人另行翻译 |
| [Claude Opus 5.5 System Card](opus-5.5/) | 2026 年 9 月 22 日 | 230 | [v1.0.0](opus-5.5/CHANGELOG.md) | 2.2 节由项目发起人使用 GPT-6 Astra 另行翻译 |
| [Claude Fable 5.1 & Claude Mythos 5.1 System Card](fable-5.1-mythos-5.1/) | 2026 年 9 月 1 日 | 212 | [v1.0.0](fable-5.1-mythos-5.1/CHANGELOG.md) | 2.2 节由项目发起人另行翻译 |
| [Claude Opus 5 System Card](opus-5/) | 2026 年 7 月 24 日 | 198 | [v1.0.0](opus-5/CHANGELOG.md) | 2.2 节由项目发起人另行翻译，另有 10 个零散段落同样处理 |
| [Claude Sonnet 5 System Card](sonnet-5/) | 2026 年 6 月 30 日 | 146 | [v1.0.0](sonnet-5/CHANGELOG.md) | 2.2 节由项目发起人另行翻译，另有 5 个零散段落同样处理 |
| [Claude Fable 5 & Claude Mythos 5 System Card](fable-5-mythos-5/) | 2026 年 6 月 9 日 | 317 | [v1.0.0](fable-5-mythos-5/CHANGELOG.md) | 2.2 节由项目发起人另行翻译，另有 12 个零散段落同样处理 |
| [Claude Opus 4.8 System Card](opus-4.8/) | 2026 年 5 月 28 日 | 246 | [v1.0.0](opus-4.8/CHANGELOG.md) | 2.2 节由项目发起人另行翻译，另有 12 个零散段落同样处理 |
| [Claude Opus 4.7 System Card](opus-4.7/) | 2026 年 4 月 16 日 | 232 | [v1.0.0](opus-4.7/CHANGELOG.md) | 2.2 节由项目发起人另行翻译 |
| [Claude Mythos Preview System Card](mythos-preview/) | 2026 年 4 月 7 日 | 245 | [v1.0.0](mythos-preview/CHANGELOG.md) | 2.2 节由项目发起人另行翻译 |

点系统卡名称进入目录，里面有三种格式的译文和这份卡的翻译说明。

## 怎么翻译的

以英文原版 PDF 为源，由 Claude 分批翻译，经过两轮独立交叉审校和按章统一术语，图片里的文字译成中文后重绘，最后逐页对照原版检查版式。各卡用统一的术语表。

## 已知限制

- **除 Opus 5.6 与 Sonnet 5.6 外，各卡的 2.2 节（化学与生物风险评估）没有经过审校。** 翻译这些卡时，这一节会触发 Claude 的安全机制，Claude 无法翻译，由项目发起人另行翻译。阅读时请对照英文原版。
- PDF 的页码和图表位置与原版一一对应。中文比英文短，所以不少页面段落之间留有空白。
- 文中指向其他章节的链接大多丢失，不能点击；外部链接保留。

## 目录结构

```
<卡目录>/           译文 PDF、HTML、md/，翻译说明 README，更新日志 CHANGELOG，工程文件 pipeline/
shared-pipeline/    共用的脚本、提示词、术语表、字体和检查
docs/               版权说明、维护与发版
versions.json       每份卡的版本、日期、原版信息和文件校验和
```

英文原版 PDF 不收录，请从 Anthropic 官网获取，每份译文开头有链接。怎么改译文、发新版本、加新卡，见[维护与发版](docs/维护与发版.md)。

## 许可

系统卡的文字、图片、图表和商标归 Anthropic, PBC 所有。维护者自己的工具、文档和翻译工作按 [MIT](LICENSE) 许可，范围和权利人联系方式见[版权说明](docs/版权说明.md)。
