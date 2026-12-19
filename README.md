# 文档转换工具

在 Windows 10 或 11 上使用。首次安装时复制两段命令，以后双击启动。无需安装 Codex 或 Git，也无需修改代码。

## 第一次安装

1. [下载工具 ZIP](https://github.com/quanlinpu6-dotcom/html_tool/archive/refs/heads/main.zip)。右键 ZIP，选择 **全部解压缩**，打开解压出的文件夹。
2. 从 Windows 开始菜单打开 **PowerShell**，复制下面三行，依次粘贴并按回车。首次运行可能会提示确认软件源协议，按屏幕提示操作。已安装 Edge 或 Chrome 即可转换 HTML。

   ```powershell
   winget install --id Python.Python.3.12 --exact --source winget
   winget install --id JohnMacFarlane.Pandoc --exact --source winget
   winget install --id oschwartz10612.Poppler --exact --source winget
   ```

3. 安装完成后，关闭所有 PowerShell 和 Windows 终端窗口。重新从开始菜单打开 PowerShell，粘贴下面一行并按回车，等待安装完成。

   ```powershell
   python -m pip install --user pillow pypdf python-docx
   ```

## 打开并转换文件

1. 双击解压文件夹里的 **启动转换工具.cmd**。
2. 在 **转换方式** 下拉菜单中选好格式，点击 **浏览** 选择源文件。
3. 点击 **转换并保存**，选择保存位置。完成后点击 **打开结果**。

| 转换方式 | 输出 |
| --- | --- |
| HTML → PDF | 单页长版 PDF，保留网页颜色，展开常见的滚动区域和省略文字 |
| HTML → 长图 | 一张 PNG 长图 |
| Markdown → Word | 可编辑的 DOCX，支持标题、列表、代码块、表格和本地图片 |
| PDF → Word（保留版式） | 将每页作为图片放入 Word，适用于扫描件和图文文档 |
| PDF → Word（可编辑文字） | 将 PDF 文字层提取为可编辑文字 |
| PDF → 长图 | 按页序向下拼接为一张 PNG |

HTML 支持内嵌资源和同目录的本地资源。依赖网页脚本或在线资源的内容，请先保存为包含完整内容的静态 HTML。超出单页 PDF 或图片尺寸限制时，请拆分源文件后转换。

## 遇到问题

- **找不到 winget**。在 Microsoft Store 安装或更新 [应用安装程序](https://apps.microsoft.com/detail/9nblggh4nns1)，再打开 PowerShell 重试。
- **输入 python 后打开 Microsoft Store**。在开始菜单搜索 **管理应用执行别名**，关闭指向 Microsoft Store 的 `python.exe` 和 `python3.exe` 别名，重新打开 PowerShell 后运行 `python --version`。如果仍找不到 Python，重新安装 Python 后再试。
- **提示找不到 Pandoc 或 pdftoppm**。重新安装对应组件，关闭工具后重新打开。仍有问题时，注销 Windows 后重新登录，让程序读取更新后的 PATH。
- **扫描版 PDF 无法提取文字**。选择 **PDF → Word（保留版式）**，将扫描页完整放入 Word。
