import codecs
import html
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from uuid import uuid4

CACHE = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies"
POPPLER = CACHE / "native/poppler/Library/bin"

MODES = {
    "HTML → PDF": ((".html", ".htm"), ".pdf"),
    "HTML → 长图": ((".html", ".htm"), ".png"),
    "Markdown → Word": ((".md", ".markdown"), ".docx"),
    "PDF → Word（保留版式）": ((".pdf",), ".docx"),
    "PDF → Word（可编辑文字）": ((".pdf",), ".docx"),
    "PDF → 长图": ((".pdf",), ".png"),
}


def executable(name, *fallbacks):
    for path in (shutil.which(name), *fallbacks):
        if path and Path(path).is_file():
            return str(path)
    raise ValueError(f"找不到 {name}，请安装后加入 PATH。")


def run(*args):
    result = subprocess.run(
        [str(arg) for arg in args], capture_output=True, timeout=180,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(detail[-1200:] or f"{Path(args[0]).name} 执行失败")
    return result.stdout


def read_html(source):
    data = source.read_bytes()
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        declared = re.search(rb'charset\s*=\s*["\']?([\w-]+)', data[:4096], re.I)
        return data.decode(declared[1].decode("ascii") if declared else "gb18030")


def html_to_pdf(source, output, work):
    roots = [Path(os.environ[key]) for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if key in os.environ]
    browser = executable("chrome", *(root / app for root in roots for app in (
        "Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"
    )))
    source_text = read_html(source)
    document = work / "page.html"
    nonce = uuid4().hex
    base = html.escape(source.parent.as_uri() + "/", quote=True)
    header = f"""<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'nonce-{nonce}'; style-src 'unsafe-inline' file: data:; img-src file: data:; font-src file: data:; base-uri file:">
<base href="{base}">"""
    head = re.search(r"<head(?:\s[^>]*)?>", source_text, re.I)
    if head:
        source_text = source_text[:head.end()] + header + source_text[head.end():]
    else:
        doctype = re.match(r"\s*<!doctype[^>]*>", source_text, re.I)
        start = doctype.end() if doctype else 0
        source_text = source_text[:start] + header + source_text[start:]
    layout = f"""<script nonce="{nonce}">
addEventListener("load", async () => {{
    await document.fonts.ready;
    const elements = [...document.body.querySelectorAll("*")].filter(el => el instanceof HTMLElement);
    for (const el of elements) {{
        const css = getComputedStyle(el);
        if (css.textOverflow === "ellipsis") {{
            el.style.setProperty("text-overflow", "clip", "important");
            el.style.setProperty("white-space", "normal", "important");
            el.style.setProperty("overflow-wrap", "anywhere", "important");
        }}
        if (css.webkitLineClamp !== "none") {{
            el.style.setProperty("-webkit-line-clamp", "unset", "important");
        }}
        if (["auto", "scroll", "hidden", "clip"].includes(css.overflowY) &&
            el.scrollHeight > el.clientHeight + 1) {{
            for (const [key, value] of Object.entries({{height:"auto", "max-height":"none", overflow:"visible"}}))
                el.style.setProperty(key, value, "important");
        }}
        if (["auto", "scroll", "hidden", "clip"].includes(css.overflowX) &&
            el.scrollWidth > el.clientWidth + 1) {{
            el.style.setProperty("overflow", "visible", "important");
        }}
    }}
    for (const el of elements) {{
        if (getComputedStyle(el).position === "fixed")
            el.style.setProperty("position", "static", "important");
    }}
    const root = document.documentElement;
    root.dataset.convertWidth = root.scrollWidth;
    root.dataset.convertHeight = root.scrollHeight;
}});
</script>"""
    args = (
        browser, "--headless", "--disable-gpu", "--disable-software-rasterizer",
        f"--user-data-dir={work / 'browser'}", "--virtual-time-budget=3000",
    )
    width = 980
    height = 600
    for _ in range(5):
        css = f"""<style>
@page {{ size: {width}px {height}px; margin: 0 }}
html {{ width: {width}px !important; height: auto !important; overflow: visible !important }}
body {{ height: auto !important; max-height: none !important; overflow: visible !important }}
* {{ -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important }}
</style>"""
        document.write_text(source_text + css + layout, encoding="utf-8")
        viewport = f"--window-size={width},600"
        dom = run(*args, viewport, "--dump-dom", document.as_uri())
        dimensions = [re.search(rb'data-convert-' + key + rb'="(\d+)"', dom) for key in (b"width", b"height")]
        if not all(dimensions):
            raise ValueError("浏览器未能测量 HTML 页面。")
        measured_width, measured_height = (int(match[1]) for match in dimensions)
        if measured_width <= width and measured_height + 2 == height:
            break
        width = max(width, measured_width)
        height = measured_height + 2
        if max(width, height) > 19000:
            raise ValueError("HTML 的尺寸超过单页 PDF 容量。请拆分源文件后转换。")
    else:
        raise ValueError("HTML 版面尺寸持续变化，无法生成完整长页。")
    run(*args, viewport, "--no-pdf-header-footer", f"--print-to-pdf={output}", document.as_uri())
    from pypdf import PdfReader

    if len(PdfReader(output).pages) != 1:
        raise ValueError("打印后的内容超出长页范围，转换已停止。")


def render_pdf(source, work, dpi=144):
    renderer = executable("pdftoppm", POPPLER / "pdftoppm.exe")
    run(renderer, "-cropbox", "-r", dpi, "-png", source, work / "page")
    pages = sorted(work.glob("page-*.png"), key=lambda path: int(path.stem.split("-")[-1]))
    if not pages:
        raise ValueError("PDF 中没有可转换的页面。")
    return pages


def long_image(pages, output):
    from PIL import Image

    sizes = []
    for page in pages:
        with Image.open(page) as image:
            sizes.append(image.size)
    width = max(w for w, _ in sizes)
    height = sum(h for _, h in sizes)
    if width * height > 120_000_000:
        raise ValueError("长图超过 1.2 亿像素，请拆分 PDF 后转换。")
    with Image.new("RGB", (width, height), "white") as result:
        y = 0
        for page, (w, h) in zip(pages, sizes):
            with Image.open(page) as image:
                result.paste(image, ((width - w) // 2, y))
            y += h
        result.save(output)


def pdf_to_word(source, output, work, editable):
    from docx import Document
    from docx.shared import Inches, Pt
    from PIL import Image

    document = Document()
    if editable:
        from pypdf import PdfReader

        texts = [page.extract_text() or "" for page in PdfReader(source).pages]
        if any(not text.strip() for text in texts):
            raise ValueError("部分 PDF 页面没有可提取的文字。扫描件或混合文档可使用保留版式模式。")
        for index, text in enumerate(texts):
            if index:
                document.add_page_break()
            for paragraph in re.split(r"\n\s*\n", text.strip()):
                document.add_paragraph(paragraph)
    else:
        section = document.sections[0]
        section.top_margin = section.bottom_margin = Inches(0.35)
        section.left_margin = section.right_margin = Inches(0.35)
        width = section.page_width - section.left_margin - section.right_margin
        height = section.page_height - section.top_margin - section.bottom_margin - Inches(0.25)
        for index, page in enumerate(render_pdf(source, work)):
            with Image.open(page) as image:
                picture_width = min(width, int(height * image.width / image.height))
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.page_break_before = bool(index)
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.alignment = 1
            paragraph.add_run().add_picture(str(page), width=picture_width)
    document.save(output)


def convert(source, destination, mode):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    types, extension = MODES[mode]
    if not source.is_file() or source.suffix.lower() not in types:
        raise ValueError("请选择与转换方式匹配的源文件。")
    if source == destination or destination.suffix.lower() != extension:
        raise ValueError(f"请使用 {extension} 作为输出扩展名。")
    with tempfile.TemporaryDirectory(prefix="file-converter-") as scratch:
        work = Path(scratch)
        output = work / f"result{extension}"
        if mode.startswith("HTML"):
            pdf = output if extension == ".pdf" else work / "html.pdf"
            html_to_pdf(source, pdf, work)
            if extension == ".png":
                long_image(render_pdf(pdf, work), output)
        elif mode.startswith("Markdown"):
            pandoc = executable("pandoc", Path(sys.executable).parent / "Library/bin/pandoc.exe")
            run(pandoc, "--from=gfm", "--resource-path", source.parent, "-o", output, source)
        elif extension == ".docx":
            pdf_to_word(source, output, work, "可编辑" in mode)
        else:
            long_image(render_pdf(source, work), output)
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as staging:
            pending = Path(staging.name)
        try:
            shutil.copyfile(output, pending)
            pending.replace(destination)
        finally:
            pending.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        convert(*sys.argv[1:])
    except Exception as error:
        sys.exit(str(error))
