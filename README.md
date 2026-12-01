# academic-document-workflow

面向学术文档的 Codex Skill，支持 Word 模板排版、交叉引用，以及 PDF 导出与验收。

适用于使用 Word 模板的学位论文、综述、开题报告和其他研究报告。Word 是可编辑源稿，PDF 是给读者审阅的版本。这个工作流尤其适合解决一个容易漏掉的问题：**PDF 里的引用编号看起来正确，但点击后不跳转，或者跳错文献。**

## 安装

将仓库放入 Codex 的用户 Skills 目录：

```bash
git clone https://github.com/mu174/academic-document-workflow.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/academic-document-workflow"
```

Windows 上也可以下载仓库 ZIP，将解压后的目录放入自己的 Codex Skills 目录，重命名为 `academic-document-workflow`，确保目录内直接包含 `SKILL.md`。

## 使用前需要提供什么

在 Codex 中调用 `$academic-document-workflow`，说明文档类型、希望处理的章节或问题，以及需要交付 Word、PDF 还是两者。材料按任务提供，不必一次给齐。

| 任务 | 需要提供 | 有的话可以补充 |
| --- | --- | --- |
| 从头制作 | 原始 Word 模板（`.docx`，如有正式要求）；题目、提纲或已有内容。需要由 Skill 起草时，提供允许写入的参考文献、数据与结论。 | 单位、期刊或会议的格式通知；脱敏范例；需要插入的图表原件。 |
| 续写、修改或排版 | 最新 Word 源稿（`.docx`）；要改的章节、问题或交付要求。 | 原始模板、需要保留的格式、问题截图和对应页码、目标审阅软件。 |
| 只检查 PDF 版面 | 要检查的 PDF；重点页码或问题。 | 原始模板或格式要求，用于判断版式是否符合规定。 |
| 核对或补齐 PDF 引用跳转 | 同一版 Word 源稿和从它导出的**可选中文字**的 PDF。 | 文献标题不是「参考文献」时告知标题，例如 `References`。已使用其他引文系统时也请说明。 |

没有指定模板，可以说明字体、页边距、章节和引用样式等已知要求。没有完整要求时，先确认样张，不把默认设置当成学校或期刊规定。没有原始 Word 时，可以检查 PDF 版面和已有链接，但不能用本工具独立确认编号与源稿的对应关系。

例如：

```text
使用 $academic-document-workflow。请按模板.docx 排版稿件.docx，
只改第 2 节，保留正文措辞，并交付 Word 和可点击参考文献的 PDF。
```

模板、稿件、数据、字体和参考范例留在本地，提供 Codex 能访问的文件或路径即可，无需上传到 GitHub。

## 使用

1. **用原模板试排。** 另存 DOCX，在正式填写之前确认字体、中英文混排、跨页表格和图注。
2. **建立真正的 Word 引用。** 对于受支持的格式，把草稿中的方括号数字上标转换成 REF 域，指向文末自动编号条目。
3. **导出并检查 PDF。** 用本地 Word 或 WPS 导出文字型 PDF，逐页检查版面。运行脚本核对上标编号、条目内容及跳转；必要时补上缺失的内部链接，并确认版面不变。

不使用 Codex 时，也可以单独运行脚本。在仓库根目录使用 Python 3.11+，建议先创建独立虚拟环境：

```bash
python -m pip install -r requirements.txt
python scripts/prepare_word_crossrefs.py draft.docx --out linked.docx
# 在 Word 或 WPS 中打开 linked.docx，将它导出为 exported.pdf。
python scripts/check_pdf_crossrefs.py linked.docx exported.pdf
# 如果导出只保留编号、没有内部链接：
python scripts/check_pdf_crossrefs.py linked.docx exported.pdf --out review.pdf
```

**自动化范围：** 脚本面向 `[1]` 型数字上标、单级自动编号文献列表及按本工具格式生成的 REF 域；不处理其他引文系统、脚注或扫描型 PDF。默认查找「参考文献」标题；若标题为 `References`，请在两个脚本中都加上 `--bibliography-heading "References"`。详见 [Word 与 PDF 实操](references/word-and-pdf.md)。

此仓库不包含学校模板、字体或真实报告。跨设备重新渲染时，字体和软件版本可能改变断行；最终以通过检查的 PDF 为准。
