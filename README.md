# academic-document-workflow

**用 Codex 修改 Word，保留原稿格式。**

![Codex Skill · DOCX 编辑 · 本地处理](assets/badges.svg)

[安装](#安装) · [材料清单](#使用前需要提供什么) · [调用示例](#调用示例) · [详细指南](references/word-and-pdf.md)

改论文的一段文字、补写报告的一节，或修正表格排版时，可以直接提供原来的 Word 文件。Codex 在副本里按原样式修改，检查改动处及相邻页，再交回可编辑的 DOCX。

## 工作流程

![四步流程：读取 Word 样式、局部编辑 DOCX、验证版面、交付 Word](assets/workflow.svg)

1. 核对模板和原稿，查看要改的位置用了哪些字体、段落样式和编号。
2. 只修改指定段落或表格。页眉页脚、公式、批注和引用域保留在原文档结构里。
3. 对比修改前后的文档结构，再用 Word 或 WPS 检查断行、表格和分页。无法复看版面时，在交付说明里列出未核验的项目。

## 安装

将仓库放入 Codex 的用户 Skills 目录：

```bash
git clone https://github.com/mu174/academic-document-workflow.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/academic-document-workflow"
```

Windows 上也可以下载仓库 ZIP，将解压后的目录放入自己的 Codex Skills 目录，重命名为 `academic-document-workflow`，确保目录内直接包含 `SKILL.md`。

## 使用前需要提供什么

在 Codex 中调用 `$academic-document-workflow`，告诉它要改的章节和必须保留的格式。

| 任务 | 需要提供 | 有的话可以补充 |
| --- | --- | --- |
| 修改或续写 Word | 最新 `.docx`；要修改的章节、文字或格式问题。 | 原始模板、格式通知、问题页截图，以及最终使用 Word 还是 WPS。 |
| 按模板新建 Word | 原始 `.docx` 模板（如有正式要求）；题目、提纲或已有内容。 | 脱敏范例、图表原件、允许写入的参考文献与研究材料。 |
| 额外检查 PDF | 只看版面时提供 PDF 和重点页码；验证引用跳转时提供同一版 DOCX 及其导出的文字型 PDF。 | 特定版式要求、参考文献标题或原有引文系统。 |

已有稿件没有另行指定模板时，沿用源稿样式。新建稿件没有模板时，先确认样张。

## 调用示例

```text
使用 $academic-document-workflow 修改稿件.docx，只替换第 2.2 节正文。
沿用原段落样式，保留标题编号、文末引用和页眉页脚。
请检查修改段及相邻页，另存一份可编辑的 Word 文件，不覆盖原稿。
```

> [!TIP]
> 模板、稿件、数据、字体和范例留在本地，提供 Codex 能访问的文件或路径即可，无需上传到 GitHub。

## 可选：引用和 PDF 工具

这两段脚本分别用于生成数字上标交叉引用、检查 PDF 里的文献跳转。只编辑 Word 时可以跳过。在仓库根目录使用 Python 3.11+，建议先创建独立虚拟环境：

```bash
python -m pip install -r requirements.txt
python scripts/prepare_word_crossrefs.py draft.docx --out linked.docx
# 在 Word 或 WPS 中打开 linked.docx，将它导出为 exported.pdf。
python scripts/check_pdf_crossrefs.py linked.docx exported.pdf
# 如果导出只保留编号、没有内部链接：
python scripts/check_pdf_crossrefs.py linked.docx exported.pdf --out review.pdf
```

**脚本适用范围**

- 脚本支持 `[1]` 型数字上标、单级自动编号文献列表，以及按本工具格式生成的 REF 域；不处理其他引文系统、脚注或扫描型 PDF。
- 默认查找「参考文献」标题。若标题为 `References`，请在两个脚本中都加上 `--bibliography-heading "References"`。
- 链接修复不改动 PDF 页面内容。跨设备重新导出时，字体和软件版本仍可能影响断行，最终以检查过的 PDF 为准。

更多细节见 [Word 与 PDF 实操](references/word-and-pdf.md)。
