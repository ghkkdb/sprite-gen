# SPDX-License-Identifier: Apache-2.0
"""Cross-platform native OS file/folder picker dialogs and Explorer/Finder reveal helpers."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

KIND_FOLDER = "folder"
KIND_IMAGE = "image"
KIND_VIDEO = "video"
PICK_KINDS = (KIND_FOLDER, KIND_IMAGE, KIND_VIDEO)

_DEFAULT_TITLES = {
    KIND_FOLDER: "选择文件夹",
    KIND_IMAGE: "选择图片文件",
    KIND_VIDEO: "选择视频文件",
}

_WIN_SCRIPT = r"""
import ctypes, json, pathlib, sys
import tkinter as tk
from tkinter import filedialog

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

kind, title, multi_flag, initial = sys.argv[1:5]
multiple = multi_flag == "1"

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

root = tk.Tk()
root.withdraw()
try:
    root.attributes("-topmost", True)
except Exception:
    pass

kw = {"title": title}
if initial:
    p = pathlib.Path(initial)
    if p.is_dir():
        kw["initialdir"] = str(p)

try:
    if kind == "folder":
        picked = filedialog.askdirectory(**kw)
        out = {"dir": str(pathlib.Path(picked))} if picked else {"cancelled": True}
    else:
        if kind == "image":
            kw["filetypes"] = [("图片文件", "*.png *.jpg *.jpeg *.webp *.gif *.bmp"), ("所有文件", "*.*")]
        else:
            kw["filetypes"] = [("视频文件", "*.mp4 *.webm *.mov *.mkv"), ("所有文件", "*.*")]
        if multiple:
            raw = filedialog.askopenfilenames(**kw)
            files = [str(pathlib.Path(f)) for f in root.tk.splitlist(raw)] if raw else []
        else:
            single = filedialog.askopenfilename(**kw)
            files = [str(pathlib.Path(single))] if single else []
        out = {"dir": str(pathlib.Path(files[0]).parent), "files": files} if files else {"cancelled": True}
    print(json.dumps(out, ensure_ascii=False))
finally:
    root.destroy()
""".strip()


def _pick_windows(kind: str, title: str, multiple: bool, initial_dir: Path | None) -> dict:
    init_str = str(initial_dir.expanduser().resolve()) if initial_dir else ""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.run(
        [sys.executable, "-c", _WIN_SCRIPT, kind, title, "1" if multiple else "0", init_str],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="strict",
        timeout=300,
        creationflags=flags,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"文件选择框返回退出码 {proc.returncode}")
    raw = (proc.stdout or "").strip()
    if not raw:
        return {"cancelled": True}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"无法解析文件选择结果: {raw}") from exc
    if payload.get("cancelled"):
        return {"cancelled": True}
    if kind == KIND_FOLDER:
        picked_dir = payload.get("dir")
        return {"dir": picked_dir} if picked_dir else {"cancelled": True}
    files = [str(Path(f)) for f in (payload.get("files") or []) if f]
    if not files:
        return {"cancelled": True}
    return {"dir": str(Path(files[0]).parent), "files": files}


def _pick_macos(kind: str, title: str, multiple: bool) -> dict:
    escaped = title.replace('"', '\\"')
    if kind == KIND_FOLDER:
        script = f'POSIX path of (choose folder with prompt "{escaped}")'
    else:
        uti = '{"public.image"}' if kind == KIND_IMAGE else '{"public.movie", "public.mpeg-4"}'
        multi_clause = " with multiple selections allowed" if multiple else ""
        script = (
            f'set picks to (choose file of type {uti} with prompt "{escaped}"{multi_clause})\n'
            'if class of picks is alias then\n'
            '  return POSIX path of picks & linefeed\n'
            'end if\n'
            'set out to ""\n'
            'repeat with f in picks\n'
            '  set out to out & POSIX path of f & linefeed\n'
            'end repeat\n'
            'return out'
        )
    proc = subprocess.run(
        ["osascript", "-e", script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="strict",
        timeout=300,
    )
    if proc.returncode != 0:
        if "-128" in (proc.stderr or ""):
            return {"cancelled": True}
        raise RuntimeError(proc.stderr.strip() or "osascript 执行失败")
    if kind == KIND_FOLDER:
        picked = proc.stdout.strip()
        return {"dir": picked} if picked else {"cancelled": True}
    files = [line for line in proc.stdout.splitlines() if line.strip()]
    if not files:
        return {"cancelled": True}
    return {"dir": str(Path(files[0]).parent), "files": files}


def _pick_linux(kind: str, title: str, multiple: bool, initial_dir: Path | None) -> dict:
    zenity = shutil.which("zenity")
    if zenity:
        cmd = [zenity, "--file-selection", "--title", title]
        if kind == KIND_FOLDER:
            cmd.append("--directory")
        else:
            if multiple:
                cmd.extend(["--multiple", "--separator", "\n"])
            if kind == KIND_IMAGE:
                cmd.extend(["--file-filter", "图片文件 | *.png *.jpg *.jpeg *.webp *.gif *.bmp"])
            else:
                cmd.extend(["--file-filter", "视频文件 | *.mp4 *.webm *.mov *.mkv"])
        if initial_dir and initial_dir.is_dir():
            cmd.extend(["--filename", str(initial_dir) + "/"])
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="strict", timeout=300)
        if proc.returncode in (1, 5):
            return {"cancelled": True}
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or "zenity 执行失败")
        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        if not lines:
            return {"cancelled": True}
        if kind == KIND_FOLDER:
            return {"dir": lines[0]}
        return {"dir": str(Path(lines[0]).parent), "files": lines}

    kdialog = shutil.which("kdialog")
    if kdialog:
        start = str(initial_dir) if initial_dir and initial_dir.is_dir() else str(Path.home())
        if kind == KIND_FOLDER:
            cmd = [kdialog, "--title", title, "--getexistingdirectory", start]
        else:
            filt = "*.png *.jpg *.jpeg *.webp *.gif *.bmp" if kind == KIND_IMAGE else "*.mp4 *.webm *.mov *.mkv"
            cmd = [kdialog, "--title", title, "--getopenfilename", start, filt]
            if multiple:
                cmd.extend(["--multiple", "--separate-output"])
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="strict", timeout=300)
        if proc.returncode == 1:
            return {"cancelled": True}
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or "kdialog 执行失败")
        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        if not lines:
            return {"cancelled": True}
        if kind == KIND_FOLDER:
            return {"dir": lines[0]}
        return {"dir": str(Path(lines[0]).parent), "files": lines}

    raise NotImplementedError("当前系统不支持原生文件选择框")


def pick(
    kind: str = KIND_FOLDER,
    *,
    title: str | None = None,
    multiple: bool = True,
    initial_dir: Path | None = None,
) -> dict:
    """Open the OS file/folder dialog and return ``{dir}``, ``{dir, files}``, or ``{cancelled: True}``."""
    if kind not in PICK_KINDS:
        raise ValueError(f"unknown pick kind: {kind}")
    dialog_title = title or _DEFAULT_TITLES[kind]
    if sys.platform == "win32":
        return _pick_windows(kind, dialog_title, multiple, initial_dir)
    if sys.platform == "darwin":
        return _pick_macos(kind, dialog_title, multiple)
    return _pick_linux(kind, dialog_title, multiple, initial_dir)


def reveal_in_explorer(path: Path) -> None:
    """Open the OS file manager focused on ``path`` (directory or file)."""
    target = path.expanduser().resolve()
    if not target.exists():
        raise FileNotFoundError(f"路径不存在：{target}")
    if sys.platform == "win32":
        if target.is_file():
            subprocess.Popen(["explorer", "/select,", str(target)])
        else:
            subprocess.Popen(["explorer", str(target)])
    elif sys.platform == "darwin":
        if target.is_file():
            subprocess.Popen(["open", "-R", str(target)])
        else:
            subprocess.Popen(["open", str(target)])
    else:
        opener = shutil.which("xdg-open")
        if not opener:
            raise NotImplementedError("未找到 xdg-open")
        subprocess.Popen([opener, str(target if target.is_dir() else target.parent)])
