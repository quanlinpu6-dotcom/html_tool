# 文档转换工具

在 Windows 双击 **启动转换工具.cmd**，选择转换方式、源文件和保存位置。

- **HTML → PDF / 长图**：保留网页颜色，展开常见的滚动区域、行数限制和省略文字。PDF 为单页长版，长图为 PNG。支持内嵌和同目录的本地资源。依赖网页脚本或在线资源生成的内容需先保存为静态 HTML。
- **Markdown → Word**：经 Pandoc 转成可编辑的 DOCX，支持标题、列表、代码块、表格和本地图片。
- **PDF → Word（保留版式）**：每页作为图片放入 Word，适用于扫描件和图文文档。
- **PDF → Word（可编辑文字）**：提取 PDF 文字层。图表、版式和扫描文字需使用保留版式模式查看。
- **PDF → 长图**：按页序纵向拼接成一张 PNG。

在当前机器使用系统 Python 显示界面，使用 Codex 自带 Python 和 Poppler 执行转换。其他 Windows 电脑可安装 Python 3.10 或更新版本（含 Tkinter）、Chrome 或 Edge、Pandoc、Poppler，并将 Pandoc、Poppler 加入 PATH，然后运行：

```powershell
python -m pip install pillow pypdf python-docx
python app.py
```

超出单页 PDF 或图片尺寸限制时，工具会提示拆分源文件。
