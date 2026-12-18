import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from converter import MODES, convert


def convert_file(source, destination, mode):
    worker = os.environ.get("DOCUMENT_CONVERTER_WORKER")
    if not worker or not Path(worker).is_file():
        convert(source, destination, mode)
        return
    result = subprocess.run(
        [worker, str(Path(__file__).with_name("converter.py")), str(source), destination, mode],
        capture_output=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or "转换程序未能完成。")


def main():
    root = tk.Tk()
    root.title("文档转换工具")
    root.geometry("650x340")
    root.minsize(550, 320)
    root.configure(bg="#f0f4f8")
    root.option_add("*Font", ("Microsoft YaHei UI", 10))
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background="#f0f4f8")
    style.configure("TLabel", background="#f0f4f8", foreground="#253449")
    style.configure("Title.TLabel", font=("Microsoft YaHei UI", 23, "bold"))
    style.configure("Convert.TButton", background="#234da0", foreground="white", padding=(16, 8))
    style.map("Convert.TButton", background=[("active", "#315dba"), ("disabled", "#8194ba")])

    mode = tk.StringVar(value=next(iter(MODES)))
    path = tk.StringVar()
    status = tk.StringVar()
    selected_output = None
    executor = ThreadPoolExecutor(max_workers=1)

    frame = ttk.Frame(root, padding=(28, 23))
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(0, weight=1)
    ttk.Label(frame, text="文档转换", style="Title.TLabel").grid(row=0, columnspan=2, sticky="w")
    ttk.Label(frame, text="转换方式").grid(row=1, sticky="w", pady=(15, 4))
    selector = ttk.Combobox(frame, textvariable=mode, values=list(MODES), state="readonly")
    selector.grid(row=2, columnspan=2, sticky="ew")
    ttk.Label(frame, text="源文件").grid(row=3, sticky="w", pady=(13, 4))
    entry = ttk.Entry(frame, textvariable=path)
    entry.grid(row=4, sticky="ew", padx=(0, 8))

    def browse():
        extensions, _ = MODES[mode.get()]
        chosen = filedialog.askopenfilename(filetypes=[("支持的文件", " ".join("*" + ext for ext in extensions))])
        if chosen:
            path.set(chosen)

    def open_output():
        if selected_output:
            os.startfile(selected_output)

    def finish(future, destination):
        nonlocal selected_output
        if not future.done():
            root.after(120, finish, future, destination)
            return
        for widget in (entry, choose, launch):
            widget.state(["!disabled"])
        selector.configure(state="readonly")
        try:
            future.result()
        except Exception as exc:
            status.set("转换失败")
            messagebox.showerror("转换失败", str(exc), parent=root)
            return
        selected_output = destination
        status.set("已保存 " + Path(destination).name)
        open_button.state(["!disabled"])

    def start():
        source = Path(path.get().strip().strip('"'))
        extensions, suffix = MODES[mode.get()]
        if not source.is_file() or source.suffix.lower() not in extensions:
            messagebox.showinfo("选择源文件", "请选择与转换方式匹配的文件。", parent=root)
            return
        destination = filedialog.asksaveasfilename(
            initialdir=source.parent, initialfile=source.stem + suffix,
            defaultextension=suffix, filetypes=[(suffix[1:].upper(), "*" + suffix)],
        )
        if not destination:
            return
        for widget in (entry, choose, launch, open_button):
            widget.state(["disabled"])
        selector.configure(state="disabled")
        status.set("正在转换…")
        finish(executor.submit(convert_file, source, destination, mode.get()), destination)

    choose = ttk.Button(frame, text="浏览…", command=browse)
    choose.grid(row=4, column=1, sticky="e")
    launch = ttk.Button(frame, text="转换并保存", command=start, style="Convert.TButton")
    launch.grid(row=5, sticky="w", pady=16)
    open_button = ttk.Button(frame, text="打开结果", command=open_output, state="disabled")
    open_button.grid(row=5, column=1, sticky="e")
    ttk.Label(frame, textvariable=status, wraplength=540).grid(row=6, columnspan=2, sticky="w")
    root.mainloop()
    executor.shutdown(wait=False)


if __name__ == "__main__":
    main()
