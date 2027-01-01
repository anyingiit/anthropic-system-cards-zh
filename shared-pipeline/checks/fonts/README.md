# 检查用字体

`../check_overlap.js` 查文字重叠，结果取决于字宽，所以默认不用机器上装的字体，而是把译文 HTML 用到的字体名都换成这里的文件：
本机、CI、别人的电脑上查出来都一样。

| 译文里的字体 | 换成 | 来源（Ubuntu noble 软件包） | 许可 |
| --- | --- | --- | --- |
| 正文：Noto Serif CJK SC、Noto Serif SC、Lora、Georgia、Songti SC | `NotoSerifCJK-*-cards.woff2` | `fonts-noto-cjk` 1:20230817+repack1-3 | SIL OFL 1.1 |
| 标题、表格、目录：Noto Sans CJK SC、Noto Sans SC、Poppins | `NotoSansCJK-*-cards.woff2` | 同上 | SIL OFL 1.1 |
| 代码：Roboto Mono | `LiberationMono-*.woff2` | `fonts-liberation` 1:2.1.5-3 | SIL OFL 1.1 |

都按 `chars.txt`（全部译文里出现的字符）取子集。译文出现新字时 `npm test` 会提示，运行 `make_subset.sh` 重新生成。
