# Anthropic 模型系统卡 · 简体中文译本

本仓库收录 Anthropic 发布的模型系统卡（System Card）的简体中文译本。每份系统卡放在单独的子目录里，一般都提供 PDF（尽量保留原版版式）、HTML 和 Markdown 三个版本，并附翻译说明和翻译工程文件。除 Opus 5.5 外，各卡共用的脚本、提示词、术语表和风格指南放在 [`shared-pipeline/`](shared-pipeline/)。

| 系统卡 | 原版发布日期 | 目录 | 译文版本 | 格式 | 说明 |
|---|---|---|---|---|---|
| Claude Opus 5.5 System Card | 2026 年 9 月 22 日 | [`opus-5.5/`](opus-5.5/) | [v1.0.0](opus-5.5/CHANGELOG.md) | PDF · HTML · MD | 2.2 节由项目发起人使用 GPT-6 Astra 翻译，其余部分由 Claude Opus 5.5 翻译，详见该目录的 README |
| Claude Haiku 5.5 System Card | 2026 年 10 月 7 日 | [`haiku-5.5/`](haiku-5.5/) | [v1.0.0](haiku-5.5/CHANGELOG.md) | PDF · HTML · MD | 由 Claude Opus 5.5 翻译；2.2 节由项目发起人另行翻译，详见该目录的 README |
| Claude Sonnet 5.5 System Card | 2026 年 9 月 28 日 | [`sonnet-5.5/`](sonnet-5.5/) | [v1.0.0](sonnet-5.5/CHANGELOG.md) | PDF · HTML · MD | 由 Claude Opus 5.5 翻译；2.2 节由项目发起人另行翻译，详见该目录的 README |
| Claude Fable 5.1 & Claude Mythos 5.1 System Card | 2026 年 9 月 1 日 | [`fable-5.1-mythos-5.1/`](fable-5.1-mythos-5.1/) | [v1.0.0](fable-5.1-mythos-5.1/CHANGELOG.md) | PDF · HTML · MD | 由 Claude Opus 5.5 翻译；2.2 节由项目发起人另行翻译，详见该目录的 README |
| Claude Opus 5 System Card | 2026 年 7 月 24 日 | [`opus-5/`](opus-5/) | [v1.0.0](opus-5/CHANGELOG.md) | PDF · HTML · MD | 由 Claude Opus 5.5 翻译；2.2 节由项目发起人另行翻译，另有 10 处零散段落同样由项目发起人翻译，详见该目录的 README |
| Claude Sonnet 5 System Card | 2026 年 6 月 30 日 | [`sonnet-5/`](sonnet-5/) | [v1.0.0](sonnet-5/CHANGELOG.md) | PDF · HTML · MD | 由 Claude Opus 5.5 翻译；2.2 节由项目发起人另行翻译，另有 5 处零散段落同样由项目发起人翻译，详见该目录的 README |
| Claude Fable 5 & Claude Mythos 5 System Card | 2026 年 6 月 9 日 | [`fable-5-mythos-5/`](fable-5-mythos-5/) | [v1.0.0](fable-5-mythos-5/CHANGELOG.md) | PDF · HTML · MD | 由 Claude Opus 5.5 翻译；2.2 节由项目发起人另行翻译，另有 12 处零散段落同样由项目发起人翻译，详见该目录的 README |
| Claude Opus 4.8 System Card | 2026 年 5 月 28 日 | [`opus-4.8/`](opus-4.8/) | [v1.0.0](opus-4.8/CHANGELOG.md) | PDF · HTML · MD | 由 Claude Opus 5.5 翻译；2.2 节由项目发起人另行翻译，另有 12 处零散段落同样由项目发起人翻译，详见该目录的 README |
| Claude Opus 4.7 System Card | 2026 年 4 月 16 日 | [`opus-4.7/`](opus-4.7/) | [v1.0.0](opus-4.7/CHANGELOG.md) | PDF · HTML · MD | 由 Claude Opus 5.5 翻译；2.2 节由项目发起人另行翻译，详见该目录的 README |
| Claude Mythos Preview System Card | 2026 年 4 月 7 日 | [`mythos-preview/`](mythos-preview/) | [v1.0.0](mythos-preview/CHANGELOG.md) | PDF · HTML · MD | 由 Claude Opus 5.5 翻译；2.2 节由项目发起人另行翻译，详见该目录的 README |

## 检查

`npm ci && npm test` 在 Chromium（≈Chrome）和 WebKit（≈Safari）里、电脑和手机宽度下渲染每份译文 HTML，检查文字有没有互相压住（`shared-pipeline/checks/`）。字体固定用仓库里的文件，结果不随机器变；改动译文时 CI（`.github/workflows/check.yml`）自动运行。

译文仅供参考，如与英文原版有出入，以英文原版为准。英文原版 PDF 不收录在本仓库中，请从 Anthropic 官方渠道获取。

## 版本与发布

每份系统卡单独编版本号，遵循[语义化版本](https://semver.org/lang/zh-CN/)：只改版式或排版问题递增修订号（1.0.x），修改译文递增次版本号（1.x.0）。各卡的版本变化写在该目录的 `CHANGELOG.md`，机器可读的版本、日期和文件校验和在 [`versions.json`](versions.json)。

发布新版本时：更新该卡的 `CHANGELOG.md`、README 的「版本信息」和 `versions.json`，合入 main 后打 tag `<目录>/vX.Y.Z`，并以同名创建 Release。
