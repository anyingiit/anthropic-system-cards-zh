# 排版字体

各卡 PDF 排版（`scripts/pipeline/render_pdf.py`）用的字体，按全部卡（PDF、HTML、Markdown）用到的字取子集。博客网页版的原版版式（PDF 每页一张去掉文字的底图，加一层浏览器按 PDF 坐标画的文字）用这套字体画文字层，所以要和 PDF 里的字形完全相同。

| 文件 | 来源 |
|---|---|
| `NotoSerifCJKSC.otf`、`NotoSerifCJKSCBold.otf` | Noto Serif CJK SC 2.002（Debian `fonts-noto-cjk` 1:20230817 的 SC 字面） |
| `NotoSansCJKSC.otf`、`NotoSansCJKSCBold.otf`、`NotoSansCJKSCMedium.otf`、`NotoSansMonoCJKSC.otf` | Noto Sans CJK SC、Noto Sans Mono CJK SC 2.004（同上） |
| `Lora-*.ttf`、`Poppins-*.ttf`、`RobotoMono-Regular.ttf` | 原样复制自 `opus-5.5/pipeline/fonts/`（本来就是完整字体） |

`opus-5.5/pipeline/fonts/` 里的中文字体只取了 Opus 5.5 用到的字，其余卡里有上百个字它没有（如「妨」「山」「艺」「雇」），这套字体取代它供网页版使用；Opus 5.5 自己的流水线文件不动。每个文件的大小、校验和、字数见 `fonts.json`。

- `make_fonts.py`：重新生成（加了新卡、出现新字时运行）。需要 `fonts-noto-cjk`。
- `check_fonts.py`：核对。把每份 PDF 里流水线排入的每一段文字用这套字体按 PDF 的排法重排一遍，排出的字形要和 PDF 里画的一一对应、轮廓逐点相同、字宽相同；PDF 的 ToUnicode 里没写文字的字形（「——」、fi/fl 连字，按上下文换的冒号等）按 PDF 嵌入字体自己的 cmap 和 GSUB 反查出文字。2026-10-31：10 份卡全部相同。

字体按 SIL Open Font License 1.1 许可：Lora、Poppins、Roboto Mono 见 `OFL.txt`，Noto CJK 见 `COPYRIGHT.noto-cjk.debian`。
