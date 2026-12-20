"""TinyTeX build orchestration, log diagnostics, and PDF quality export."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import pymupdf
from PySide6.QtCore import QThread, Signal

from .paths import find_tinytex
from . import journal_templates

ENGINE_FLAGS = {"pdflatex": "-pdf", "xelatex": "-xelatex", "lualatex": "-lualatex"}
ENGINE_LABELS = {"pdflatex": "pdfLaTeX", "xelatex": "XeLaTeX", "lualatex": "LuaLaTeX"}

QUALITY_OPTIONS = [
    {
        "key": "lossless",
        "title": "无损原稿",
        "badge": "LOSSLESS",
        "desc": "原始字节级复制，不重新编码任何图像、字体或矢量对象",
        "detail": "100% 原始画质 · 零损失",
        "dpi": None, "jpeg": None,
    },
    {
        "key": "print",
        "title": "高清印刷",
        "badge": "300 DPI",
        "desc": "按 300 DPI 整理高分辨率位图，JPEG 质量 92，保留全部矢量与字体",
        "detail": "投稿 / 打印 / 归档",
        "dpi": 300, "jpeg": 92,
    },
    {
        "key": "balanced",
        "title": "均衡分享",
        "badge": "200 DPI",
        "desc": "按 200 DPI 优化位图，JPEG 质量 84，屏幕阅读清晰且体积适中",
        "detail": "邮件 / 组会 / 预印本",
        "dpi": 200, "jpeg": 84,
    },
    {
        "key": "compact",
        "title": "轻巧归档",
        "badge": "150 DPI",
        "desc": "按 150 DPI 优化位图，JPEG 质量 72，优先减小文件体积",
        "detail": "快速传输 / 移动端阅读",
        "dpi": 150, "jpeg": 70,
    },
]


def _creationflags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _decode(data: bytes) -> str:
    for enc in ("utf-8", "gb18030", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _kill_tree(proc: subprocess.Popen | None):
    if proc is None:
        return
    try:
        if proc.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=_creationflags(), timeout=8)
            else:
                proc.kill()
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


ISSUE_HINTS: list[tuple[str, str, str, str]] = [
    # (regex, code, short Chinese title, Chinese repair suggestion)
    (r"file [`'\"]([^`'\"]+)[`'\"] not found|i can't find file", "missing_file",
     "找不到文件 / 宏包",
     "检查文件名与相对路径（图片、.tex、.sty/.cls）是否正确，必要时把文件放到工程目录或对应子目录；若是宏包，确认 TinyTeX 中已安装。"),
    (r"undefined control sequence", "undefined_cmd",
     "未定义命令",
     "检查命令拼写，并确认导言区已加载对应宏包，例如 booktabs（\\toprule）、amsmath（\\text、\\eqref）、amssymb（\\mathbb）。"),
    (r"missing \$ inserted|extra \}|missing \\right|double superscript|double subscript", "math",
     "数学模式不匹配",
     "检查上下标 _{ }、^{ }、\\alpha 等数学符号是否误写在正文模式；补全 $ ... $ 或使用 equation / align 环境。"),
    (r"\\begin\{([^}]+)\} (?:on input line \d+ )?ended by \\end\{([^}]+)\}|environment ([^ ]+) undefined|missing \\begin\{document\}|extra \\end\{document\}|\\begin\{document\} ended by", "env",
     "环境不匹配或未定义",
     "检查 \\begin{...} 与 \\end{...} 是否成对且名称完全一致；确认环境名拼写，或加载对应的宏包（如 amsmath / amsthm）。"),
    (r"unicode character .* not set up|invalid utf-8|inputenc error", "unicode",
     "字符编码 / 字体问题",
     "含中文或 Unicode 字符的文档请切换为 XeLaTeX 引擎，并在导言区加入 \\usepackage{ctex}（或 xeCJK + fontspec）。"),
    (r"citation [`'\"]([^`'\"]+)[`'\"] .*undefined|there were undefined citations", "citation",
     "文献引用未解析",
     "检查 \\cite{key} 的键名是否与 .bib 文件中的条目一致（区分大小写），并确认已设置 bibliography / addbibresource；清理辅助文件后重新编译。"),
    (r"reference [`'\"]([^`'\"]+)[`'\"] .*undefined|there were undefined references|label [`'\"]([^`'\"]+)[`'\"] multiply defined", "reference",
     "交叉引用未解析",
     "检查 \\ref / \\eqref 使用的标签是否与 \\label{...} 完全一致；清理辅助文件后重新编译一到两轮即可消除 Rerun 提示。"),
    (r"option clash|package .* error:.*option|conflict.*package", "package_option",
     "宏包选项冲突",
     "同一宏包被多次以不同选项加载。用 \\PassOptionsToPackage{...}{包名} 在 \\documentclass 之前统一选项，或删除重复的 \\usepackage。"),
    (r"overfull \\[hv]box|underfull \\[hv]box", "overfull",
     "排版溢出 / 松散提示",
     "属于排版质量提示而非致命错误。可调整图片宽度（width=\\linewidth）、改写长公式或长 URL、使用 \\sloppy 或 \\raggedright 缓解。"),
    (r"missing character: there is no|font shape .* undefined|font .* not found|fontspec error", "font",
     "字体缺失或替代",
     "确认已安装所需字体（中文模板使用 Fandol）；XeLaTeX 下可用 \\setCJKmainfont 显式指定已安装字体。"),
    (r"emergency stop|fatal error|no pages of output|job aborted", "fatal",
     "编译被中断",
     "查看原始日志中第一条错误；通常是宏包缺失、文件路径错误或环境严重不匹配。修复首个错误后再重新编译。"),
    (r"package .* error|class .* error|laTeX error", "latex_error",
     "LaTeX 错误",
     "查看错误信息指出的宏包或环境，检查对应命令的参数与宏包是否已加载。"),
]


_TEMPLATE_EXTS = (".cls", ".bst", ".sty", ".bib", ".clo", ".def", ".cfg")
_LATEXMK_NOISE = re.compile(
    r"^(?:perl(?:\.exe)?\b.*latexmk|.*latexmk(?:\.pl)?\b.*(?:-interaction=|-pdf\b|-xelatex\b|-lualatex\b)|Running\s+'|Latexmk:|Run number\s+\d+\s+of\s+rule\b|Rule\s+'[^']+'\s*:|This is (?:pdfTeX|XeTeX|LuaTeX|BibTeX|Biber)|entering extended mode)",
    re.IGNORECASE,
)


def is_latexmk_noise(line: str) -> bool:
    """True for command-line echoes / driver status lines that are not diagnostics."""
    line = (line or "").strip()
    if not line:
        return True
    if "latexmk.pl" in line.lower() and ("-interaction" in line or "-outdir" in line or "perl" in line.lower()):
        return True
    return bool(_LATEXMK_NOISE.match(line))


def template_repair_hint(name: str) -> str:
    low = name.lower()
    if low.endswith(".bst"):
        alt = "ieeetr" if "ieee" in low else "plain"
        return (f"未找到参考文献样式文件 {name}。请导入 {name}，或在「期刊模板」中为工程定义模板并自动补全；"
                f"如需临时编译，可在主文档把 \\bibliographystyle{{...}} 改为 \\bibliographystyle{{{alt}}} 后重新编译。")
    if low.endswith(".cls"):
        return f"未找到文档类文件 {name}。请在「期刊模板」中为工程定义所属期刊/出版社模板并自动补全，或把 {name} 放到工程目录。"
    if low.endswith(".sty"):
        return f"未找到宏包/样式文件 {name}。请补全期刊模板文件，或在 TinyTeX 中安装提供该文件的宏包。"
    if low.endswith(".bib"):
        return f"未找到参考文献数据库 {name}。请确认 .bib 文件位于工程目录且文件名拼写一致。"
    return f"未找到模板文件 {name}。请补全工程模板或检查文件名与路径。"


def classify_issue(message: str, code: str | None = None) -> tuple[str, str, str]:
    """Return (code, short Chinese title, repair suggestion) for an error/warning."""
    msg = message or ""
    missing = journal_templates.extract_missing_template_files(msg)
    if missing:
        name = missing[0]
        return "missing_template", f"缺少模板文件 {name}", template_repair_hint(name)
    if code == "missing_template":
        m = re.search(r"([A-Za-z0-9_./-]+\.(?:cls|bst|sty|bib|clo|def|cfg))", msg, re.IGNORECASE)
        name = m.group(1) if m else "模板文件"
        return "missing_template", f"缺少模板文件 {name}", template_repair_hint(name)
    for pattern, c, title, hint in ISSUE_HINTS:
        if c == "missing_file" and re.search(r"not found|can't find file", msg, re.IGNORECASE):
            # File-not-found that carries a .cls/.bst/.sty was classified above.
            pass
        if re.search(pattern, msg, re.IGNORECASE):
            return c, title, hint
    if code:
        for _p, c, title, hint in ISSUE_HINTS:
            if c == code:
                return c, title, hint
    return "other", "编译问题", "查看原始日志上下文；修正该行或该命令后重新编译。"


def _log_level(issues: list[dict]) -> str:
    if any(i.get("severity") == "error" and i.get("code") != "missing_template" for i in issues):
        return "error"
    if issues:
        return "warning"
    return "ok"


def diagnose_build(issues: list[dict], log_text: str = "", engine: str = "pdflatex",
                   pdf_generated: bool = False, missing_template_files: list[str] | None = None) -> list[dict]:
    """Aggregate issues into actionable auto-debug steps for the diagnostics panel."""
    codes: dict[str, int] = {}
    for i in issues:
        c = i.get("code") or classify_issue(i.get("message", ""), i.get("code"))[0]
        codes[c] = codes.get(c, 0) + 1
    missing_names = list(missing_template_files or [])
    for i in issues:
        if i.get("code") == "missing_template":
            for name in journal_templates.extract_missing_template_files(i.get("message", "")):
                if name not in missing_names:
                    missing_names.append(name)
        elif i.get("severity") == "error":
            for name in journal_templates.extract_missing_template_files(i.get("message", "")):
                if name not in missing_names:
                    missing_names.append(name)
    steps: list[dict] = []

    def add(code: str, title: str, detail: str, action: str = "none"):
        steps.append({"code": code, "title": title, "detail": detail, "action": action})

    errors = [i for i in issues if i.get("severity") == "error"]
    first_line = next((f"第 {i.get('line')} 行" for i in errors if i.get("line")), "")
    if missing_names:
        names = "、".join(missing_names[:4])
        for name in missing_names[:3]:
            add("missing_template", f"缺少模板文件 {name}", template_repair_hint(name), "repair_template")
        if pdf_generated:
            add("pdf_warning", f"正文 PDF 已生成，但模板 / 参考文献未完成（缺少 {names}）",
                "当前预览的是正文已排出的 PDF；参考文献或模板样式仍缺失。请补全模板文件后重新编译，不要在未补齐前作为最终投稿稿。",
                "repair_template")
        else:
            add("missing_template", f"缺少模板文件：{names}",
                "请通过「期刊模板 → 为工程定义模板并补全」导入缺失文件；若无法联网，软件会自动使用本地内置完整模板。",
                "repair_template")
    if codes.get("math"):
        add("math", "数学模式符号不成对",
            f"优先检查 {first_line or '报错行'} 附近的 $、下标、上标与 \\alpha 等数学符号，补全公式定界符。", "locate")
    if codes.get("env"):
        add("env", "环境或括号不匹配",
            "检查出错的 \\begin{...} 与 \\end{...} 是否成对且名称一致；编辑器会自动高亮匹配括号。", "locate")
    if codes.get("undefined_cmd"):
        add("undefined_cmd", "存在未定义命令",
            "核对命令拼写，并确认已加载对应宏包（如 booktabs、amsmath、amssymb、graphicx）。", "locate")
    if codes.get("unicode") or (engine != "xelatex" and re.search(r"[\u4e00-\u9fff]", "".join(i.get("message", "") for i in issues))):
        add("unicode", "Unicode / 中文排版",
            "含中文或特殊 Unicode 字符时建议切换到 XeLaTeX 引擎并加载 ctex 宏包。", "switch_xelatex")
    if (codes.get("citation") or codes.get("reference")) and not missing_names:
        add("reference", "引用或交叉引用未解析",
            "核对 \\cite 与 .bib 键名、\\ref 与 \\label 是否一致；然后清理辅助文件并重新编译完整多轮。", "clean_rebuild")
    if codes.get("overfull") and not errors:
        add("overfull", "存在排版质量提示",
            "Overfull / Underfull 不是致命错误。可调整图片宽度、改写长公式或换行以提升版面质量。", "none")
    if codes.get("font"):
        add("font", "字体缺失或使用替代字体",
            "确认所需字体已安装；中文请使用 XeLaTeX 与 ctex / Fandol 字体。", "switch_xelatex")
    if not steps:
        if errors:
            add("general", "通用排查步骤",
                "问题面板已定位到首个错误。可先清理辅助文件后重新编译；若仍失败，查看原始日志中第一条以 ! 开头的错误。", "clean_rebuild")
        elif codes:
            add("warnings", "仅存在警告提示",
                "编译已成功，警告不影响 PDF 生成；可根据问题列表逐条优化。", "none")
    return steps


def parse_issues(log_text: str, project_root: Path, main_file: Path, blg_text: str = "", latexmk_text: str = "") -> list[dict]:
    """Parse a LaTeX log into precise, de-duplicated issues with hints.

    Besides the TeX ``.log`` it reads BibTeX ``.blg`` and latexmk output so a
    missing ``.bst``/``.cls``/``.sty`` is reported as the root cause instead of
    surfacing driver command lines or a flood of cascading citation warnings.
    """
    root = project_root.resolve()
    main_dir = main_file.parent.resolve()
    issues: list[dict] = []
    seen = set()
    diagnostic_blob = "\n".join(x for x in (log_text or "", blg_text or "", latexmk_text or "") if x)
    missing_files = journal_templates.extract_missing_template_files(diagnostic_blob)

    def resolve_target(raw_file: str) -> str:
        if not raw_file:
            return ""
        raw = raw_file.strip().strip('"').strip("'")
        if raw.startswith("<") or raw.startswith("("):
            return ""
        raw = raw.replace("\\", "/")
        candidates = []
        p = Path(raw)
        if p.is_absolute():
            candidates.append(p)
        else:
            candidates.append(main_dir / p)
            candidates.append(root / p)
            candidates.append(main_dir / raw.lstrip("./"))
        for c in candidates:
            try:
                cr = c.resolve()
                if cr.exists() and (cr == root or root in cr.parents):
                    return cr.as_posix()
            except Exception:
                continue
        if raw.lower().endswith((".tex", ".sty", ".cls", ".bib", ".ltx")):
            try:
                return str((main_dir / raw).resolve()).replace("\\", "/")
            except Exception:
                return ""
        return ""

    def read_source_line(target: str, line: int) -> str:
        if not target or line <= 0:
            return ""
        try:
            p = Path(target)
            if not p.exists():
                return ""
            with p.open("r", encoding="utf-8", errors="replace") as fh:
                for idx, text in enumerate(fh, start=1):
                    if idx == line:
                        return text.rstrip("\r\n")[:240]
                    if idx > line:
                        break
        except OSError:
            return ""
        return ""

    def add(file: str, line: int, message: str, severity: str, col: int = 0, raw_context: str = "", force_code: str | None = None):
        file = resolve_target(file) if file else ""
        message = re.sub(r"\s+", " ", message or "").strip().rstrip(".")
        if not message or is_latexmk_noise(message):
            return
        line = int(line or 0)
        col = int(col or 0)
        # eliminate classic log nesting ("… \foo ...") from message end
        message = re.sub(r"\s+\.\.\..*$", "", message).strip() or message
        msg_key = re.sub(r"[`'\"]([^`'\"]+)[`'\"]", "X", message)
        key = (file, line, msg_key, severity, force_code or "")
        if key in seen:
            return
        # avoid duplicate generic error if a file-line entry with same line exists
        if severity == "error" and line and any(i["severity"] == "error" and i["line"] == line and i["file"] == file for i in issues[-4:]):
            if file and "main" not in Path(file).name.lower():
                return
        seen.add(key)
        code, title, hint = classify_issue(message, force_code)
        if code in ("overfull", "font") and severity == "error":
            severity = "warning"
        src_line = raw_context.strip() or read_source_line(file, line)
        issues.append({
            "file": file, "line": line, "col": col, "severity": severity,
            "message": message, "title": title, "hint": hint, "code": code,
            "context": src_line,
            "raw": f"{file}:{line}: {message}" if file else message,
        })

    file_line = re.compile(r"^(.*?\.(?:tex|sty|cls|bib|ltx|def|cfg|clo|bbl|aux|toc|out)):(\d+):(?:(\d+):)?\s*(.+)$")
    warn_file = re.compile(r"^(.*?\.(?:tex|sty|cls|bib|ltx)):(\d+):\s*(.*Warning:.*)$")
    generic_warn = re.compile(r"^(?:LaTeX|Package\s+(\w+)|Class\s+(\w+)|LaTeX Font)\s+Warning:\s*(.+)$")
    box_warn = re.compile(r"^(Overfull|Underfull)\s+\\[hv]box\s*(\([^)]*\))?\s*(?:in paragraph|in alignment|detected)?.*?at lines?\s+(\d+)(?:--(\d+))?")
    missing_char = re.compile(r"^Missing character: There is no (.+?) in font (.+?)!")

    pending_error: str | None = None
    pending_file = ""
    pending_col = 0
    pending_context = ""
    pending_had_file_line = False

    def flush_pending():
        nonlocal pending_error, pending_file, pending_col, pending_context, pending_had_file_line
        if pending_error:
            if not pending_had_file_line and not is_latexmk_noise(pending_error):
                line_no = 0
                lm_line = re.search(r"on input line (\d+)", pending_error)
                if lm_line:
                    line_no = int(lm_line.group(1))
                if line_no == 0:
                    # Missing package/file errors carry no line number: search the source for the name.
                    mf = re.search(r"File [`'\"]([^`'\"]+)[`'\"] not found", pending_error)
                    if mf:
                        wanted = Path(mf.group(1).replace("\\", "/")).stem
                        cands: list[Path] = []
                        target = Path(pending_file) if pending_file else Path(main_file)
                        if not target.is_absolute():
                            target = main_dir / target
                        cands.append(target)
                        try:
                            cands.extend(sorted(root.glob("*.tex"))[:80])
                        except OSError:
                            pass
                        for cand in cands:
                            try:
                                if not cand.exists() or cand.stat().st_size > 1024 * 1024:
                                    continue
                                for idx, txt in enumerate(cand.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
                                    if wanted and wanted in txt:
                                        line_no = idx
                                        pending_file = str(cand)
                                        break
                            except OSError:
                                continue
                            if line_no:
                                break
                add(pending_file or str(main_file), line_no, pending_error, "error", col=pending_col, raw_context=pending_context)
        pending_error = None
        pending_file = ""
        pending_col = 0
        pending_context = ""
        pending_had_file_line = False

    for raw_line in (log_text or "").splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped or is_latexmk_noise(stripped):
            continue

        # classic TeX error banner
        if stripped.startswith("! "):
            flush_pending()
            pending_error = stripped[2:].strip()
            continue

        if pending_error:
            lm = re.match(r"^l\.(\d+)\s*(.*)$", stripped)
            if lm:
                lineno = int(lm.group(1))
                ctx = lm.group(2)
                if ctx:
                    pending_context = ctx
                if not any(i["severity"] == "error" and i["line"] == lineno and i["message"].lower()[:24] == pending_error.lower()[:24] for i in issues):
                    add(pending_file or str(main_file), lineno, pending_error, "error", col=pending_col, raw_context=pending_context)
                pending_error = None
                pending_file = ""
                pending_col = 0
                pending_context = ""
                pending_had_file_line = False
                continue
            if stripped.startswith("See the ") or stripped.startswith("Type  H") or stripped.startswith("For immediate help") or (stripped.startswith("(") and stripped.endswith(")")):
                continue
            if stripped.startswith("<") or (stripped.startswith("\\") and lm is None and len(stripped) < 3):
                continue
            if file_line.match(stripped):
                flush_pending()

        m = file_line.match(stripped)
        if m:
            raw_file, lineno_s, col_s, msg = m.group(1), m.group(2), m.group(3), m.group(4).strip()
            low = msg.lower()
            sev = "warning" if ("warning" in low[:48] or (low.startswith("package ") and "warning" in low[:70])) else "error"
            if "label(s) may have changed" in low or "rerun to get cross-references right" in low:
                flush_pending()
                continue
            if missing_files and ("undefined" in low and ("citation" in low or "reference" in low)):
                continue
            pending_file = raw_file
            pending_col = int(col_s or 0)
            if msg.startswith("!"):
                msg = msg.lstrip("!").strip()
            add(raw_file, int(lineno_s), msg, sev, col=int(col_s or 0))
            if sev == "error":
                pending_error = None
                pending_file = ""
                pending_col = 0
                pending_context = ""
                pending_had_file_line = True
            continue

        wm = warn_file.match(stripped)
        if wm:
            msg = wm.group(3).replace("Warning:", "").strip()
            low = msg.lower()
            if "label(s) may have changed" not in msg and "Rerun to get" not in msg:
                if not (missing_files and "undefined" in low and ("citation" in low or "reference" in low)):
                    add(wm.group(1), int(wm.group(2)), msg, "warning")
            continue

        bw = box_warn.match(stripped)
        if bw:
            kind = bw.group(1)
            detail = bw.group(2) or ""
            lineno = int(bw.group(3))
            msg = f"{kind} \\hbox {detail}".strip() + f" at lines {lineno}"
            add(str(main_file), lineno, msg, "warning", force_code="overfull")
            continue

        mc = missing_char.match(stripped)
        if mc:
            add(str(main_file), 0, f"Missing character '{mc.group(1)}' in font {mc.group(2)}", "warning", force_code="font")
            continue

        gw = generic_warn.match(stripped)
        if gw:
            pkg = gw.group(1) or gw.group(2)
            msg = gw.group(3).strip()
            low = msg.lower()
            if "label(s) may have changed" in low or "rerun to get" in low or "rerun to get cross-references" in low:
                continue
            if missing_files and "undefined" in low and ("citation" in low or "reference" in low):
                continue
            lm = re.search(r"on input line (\d+)", msg)
            lineno = int(lm.group(1)) if lm else 0
            full = f"{pkg}: {msg}" if pkg else msg
            if "undefined" in low and ("reference" in low or "citation" in low):
                add(str(main_file), lineno, full, "warning", force_code="reference" if "reference" in low else "citation")
            else:
                add(str(main_file), lineno, full, "warning")

        if stripped.startswith("LaTeX Warning: There were undefined references"):
            if not missing_files:
                add(str(main_file), 0, "There were undefined references", "warning", force_code="reference")

    flush_pending()

    # Insert missing-template root causes at the top (from .blg / latexmk / .log).
    root_issues: list[dict] = []
    for name in missing_files:
        low = name.lower()
        if low.endswith(".bst"):
            msg = f"I couldn't open style file {name}"
        elif low.endswith(".bib"):
            msg = f"I couldn't open database file {name}"
        else:
            msg = f"File `{name}' not found"
        code, title, hint = classify_issue(msg)
        root_issues.append({
            "file": str(main_file).replace("\\", "/"), "line": 0, "col": 0, "severity": "error",
            "message": msg, "title": title, "hint": hint, "code": "missing_template",
            "context": "", "raw": msg,
        })
    if root_issues:
        # If the same root cause was found while scanning the .log, drop the duplicate generic entry.
        issues = [i for i in issues if not (i.get("code") == "missing_template" and any(
            name.lower() in (i.get("message", "") + " " + i.get("title", "")).lower() for name in missing_files))]
        issues = root_issues + issues
        # When a template file is missing, cascading undefined citation/reference warnings are noise.
        issues = [i for i in issues if not (i.get("code") in ("citation", "reference") and i.get("severity") == "warning")]

    raw_errs = [i for i in issues if i["severity"] == "error"]
    cascade_tokens = ("emergency stop", "fatal error occurred", "no output pdf file produced")
    non_cascade = [i for i in raw_errs if not any(tok in i["message"].lower() for tok in cascade_tokens)]
    errs = (non_cascade or raw_errs[:1])[:100]
    warns = [i for i in issues if i["severity"] != "error" and "rerun" not in i["message"].lower() and "may have changed" not in i["message"].lower()]
    if any(w["code"] in ("reference", "citation") and w["line"] > 0 for w in warns):
        warns = [w for w in warns if not (w["line"] == 0 and w["message"].startswith("There were undefined references"))]
    warns = warns[:100]
    if not errs and not warns:
        return []
    return errs + warns


class BuildWorker(QThread):
    outputLine = Signal(str)
    progressChanged = Signal(int, str, float)
    buildFinished = Signal(object)

    def __init__(self, tinytex: Path, project_root: Path, main_file: Path, engine: str, build_dir: Path, timeout: int = 300, parent=None):
        super().__init__(parent)
        self.tinytex = Path(tinytex)
        self.project_root = Path(project_root)
        self.main_file = Path(main_file)
        self.engine = engine if engine in ENGINE_FLAGS else "pdflatex"
        self.build_dir = Path(build_dir)
        self.timeout = timeout
        self._cancelled = False
        self._proc: subprocess.Popen | None = None

    def cancel(self):
        self._cancelled = True
        _kill_tree(self._proc)

    def run(self):
        start = time.time()
        result = {
            "success": False, "pdf": "", "log": "", "tex_log": "", "blg": "", "issues": [],
            "returncode": -1, "duration": 0.0, "engine": self.engine, "cancelled": False, "error": "",
            "warning_status": False, "status": "error", "pdf_generated": False,
            "missing_template_files": [], "root_cause": {},
        }
        last_progress = {"t": 0.0, "pct": 2}

        def emit_progress(pct: int, stage: str):
            pct = max(0, min(100, int(pct)))
            last_progress["pct"] = max(last_progress["pct"], pct)
            last_progress["t"] = time.time()
            self.progressChanged.emit(last_progress["pct"], stage, time.time() - start)

        try:
            bin_dir = self.tinytex / "bin" / "windows"
            latexmk = bin_dir / "latexmk.exe"
            if not latexmk.exists():
                raise RuntimeError(f"未找到排版引擎：{latexmk}")
            emit_progress(3, "准备编译环境…")
            self.build_dir.mkdir(parents=True, exist_ok=True)
            stem = self.main_file.stem
            cmd = [
                str(latexmk), ENGINE_FLAGS[self.engine],
                "-interaction=nonstopmode", "-file-line-error", "-halt-on-error",
                "-synctex=1", f"-outdir={self.build_dir.as_posix()}", self.main_file.name,
            ]
            env = os.environ.copy()
            env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
            env.setdefault("max_print_line", "10000")
            captured: list[str] = []
            emit_progress(6, "启动排版引擎…")
            self._proc = subprocess.Popen(
                cmd, cwd=str(self.main_file.parent), env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                creationflags=_creationflags(), bufsize=0,
            )
            deadline = start + self.timeout
            timed_out = False
            assert self._proc.stdout is not None
            run_re = re.compile(r"Running '([^']+)'")
            run_num_re = re.compile(r"Run number (\d+) of rule '([^']+)'")
            runs = 0
            pass_no = 0
            stage = "正在排版正文…"
            last_run_sig = ""
            for raw in iter(self._proc.stdout.readline, b""):
                text = _decode(raw).rstrip("\r\n")
                captured.append(text)
                if len(captured) > 6000:
                    captured = captured[-4000:]
                self.outputLine.emit(text)
                if self._cancelled:
                    _kill_tree(self._proc)
                    break
                now = time.time()
                if now > deadline:
                    timed_out = True
                    _kill_tree(self._proc)
                    break
                low = text.lower()
                sig = ""
                tool = ""
                rm = run_re.search(text)
                if rm:
                    sig = rm.group(0); tool = rm.group(1).lower()
                else:
                    rn = run_num_re.search(text)
                    if rn:
                        sig = rn.group(0); tool = rn.group(2).lower()
                if sig and sig != last_run_sig:
                    last_run_sig = sig
                    runs += 1
                    if "bibtex" in tool or "biber" in tool:
                        stage = "处理参考文献（BibTeX）…"
                        emit_progress(min(90, 16 + runs * 15), stage)
                    elif "makeindex" in tool or "xindy" in tool:
                        stage = "生成索引…"
                        emit_progress(min(88, 16 + runs * 12), stage)
                    elif "xelatex" in tool or "pdflatex" in tool or "lualatex" in tool or "latex" in tool:
                        pass_no += 1
                        stage = f"排版正文（第 {pass_no} 遍）…"
                        emit_progress(min(88, 10 + runs * 13), stage)
                    else:
                        stage = "编译中…"
                        emit_progress(min(86, 12 + runs * 10), stage)
                elif now - last_progress["t"] > 1.5 and last_progress["pct"] < 86:
                    emit_progress(last_progress["pct"] + 1, stage)
            emit_progress(93, "整理诊断与生成预览…")
            try:
                returncode = self._proc.wait(timeout=12)
            except Exception:
                _kill_tree(self._proc)
                returncode = -9
            self._proc = None
            pdf_path = self.build_dir / f"{stem}.pdf"
            log_path = self.build_dir / f"{stem}.log"
            blg_path = self.build_dir / f"{stem}.blg"
            raw_log = "\n".join(captured)
            tex_log = ""
            blg_text = ""
            if log_path.exists():
                try:
                    tex_log = _decode(log_path.read_bytes())
                except Exception:
                    tex_log = ""
            if blg_path.exists():
                try:
                    blg_text = _decode(blg_path.read_bytes())
                except Exception:
                    blg_text = ""
            combined_for_parse = tex_log if tex_log else raw_log
            issues = parse_issues(combined_for_parse, self.project_root, self.main_file, blg_text=blg_text, latexmk_text=raw_log)
            missing_files = journal_templates.extract_missing_template_files("\n".join((combined_for_parse, blg_text, raw_log)))
            result["blg"] = blg_text
            result["missing_template_files"] = missing_files
            pdf_ok = pdf_path.exists() and pdf_path.stat().st_size > 0
            result["pdf_generated"] = bool(pdf_ok)
            blocking_errors = [
                i for i in issues if i.get("severity") == "error" and i.get("code") not in ("missing_template", "citation", "reference")
            ]
            if self._cancelled:
                result["cancelled"] = True
                result["error"] = "编译已取消。"
                result["status"] = "cancelled"
            elif timed_out:
                result["error"] = f"编译超过 {self.timeout} 秒，已终止。"
                result["status"] = "error"
                if not any(i.get("severity") == "error" for i in issues):
                    issues.insert(0, {"file": str(self.main_file).replace("\\", "/"), "line": 0, "message": result["error"], "severity": "error", "raw": result["error"]})
            elif pdf_ok and (returncode == 0 or (missing_files or (not blocking_errors and issues))):
                # PDF exists and there is no fatal document error: a failed BibTeX / missing
                # template is a warning state, never a generic failure.
                result["success"] = True
                result["pdf"] = pdf_path.as_posix()
                if returncode != 0 or missing_files:
                    result["warning_status"] = True
                    result["status"] = "warning"
                else:
                    result["status"] = "ok"
            else:
                result["success"] = False
                result["status"] = "error"
                if not any(i.get("severity") == "error" for i in issues):
                    last_lines = []
                    for ln in reversed(raw_log.splitlines()):
                        st = ln.strip()
                        if not st or is_latexmk_noise(st):
                            continue
                        if st.lower().startswith("latexmk:"):
                            continue
                        last_lines.append(st)
                        if len(last_lines) >= 3:
                            break
                    msg = last_lines[-1] if last_lines else f"latexmk 退出码 {returncode}"
                    issues.insert(0, {"file": str(self.main_file).replace("\\", "/"), "line": 0, "message": msg, "severity": "error", "raw": msg})
            result["log"] = raw_log
            result["tex_log"] = tex_log
            result["issues"] = issues
            result["returncode"] = returncode
            if missing_files:
                first = missing_files[0]
                result["root_cause"] = {
                    "code": "missing_template", "missing_files": missing_files,
                    "title": f"缺少模板文件 {first}", "detail": template_repair_hint(first),
                    "file": first,
                }
        except Exception as exc:
            result["error"] = str(exc)
            result["status"] = "error"
            result["issues"] = [{"file": str(self.main_file).replace("\\", "/"), "line": 0, "message": str(exc), "severity": "error", "raw": str(exc), "code": "other"}]
        result["duration"] = time.time() - start
        emit_progress(100, "编译完成" if result.get("status") == "ok" else ("编译完成（有警告）" if result.get("status") == "warning" else "编译结束"))
        self.buildFinished.emit(result)


def clean_auxiliary(build_dir: Path) -> int:
    """Remove generated build intermediates while retaining the PDF for preview."""
    removed = 0
    if not build_dir.exists():
        return 0
    keep = {".pdf"}
    for p in build_dir.rglob("*"):
        if p.is_file() and p.suffix.lower() not in keep:
            try:
                p.unlink()
                removed += 1
            except OSError:
                pass
    return removed


def export_pdf(source_pdf: str | Path, out_path: str | Path, quality_key: str) -> dict:
    src = Path(source_pdf)
    dst = Path(out_path)
    opt = next((q for q in QUALITY_OPTIONS if q["key"] == quality_key), QUALITY_OPTIONS[0])
    result = {"ok": False, "path": str(dst), "size": 0, "pages": 0, "quality": quality_key, "error": "", "lossless": quality_key == "lossless", "saved_pct": 0.0}
    if not src.exists():
        result["error"] = "尚未生成可导出的 PDF，请先编译。"
        return result
    tmp_name: str | None = None
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".chtholly_export_", suffix=".pdf", dir=str(dst.parent))
        os.close(fd)
        tmp = Path(tmp_name)
        if quality_key == "lossless":
            shutil.copyfile(src, tmp)
            pages = 0
            try:
                with pymupdf.open(src) as d:
                    pages = d.page_count
            except Exception:
                pass
            result["pages"] = pages
        else:
            with pymupdf.open(src) as doc:
                pages = doc.page_count
                if pages == 0:
                    raise RuntimeError("PDF 中没有页面")
                doc.rewrite_images(
                    dpi_threshold=opt["dpi"] + 1, dpi_target=opt["dpi"], quality=opt["jpeg"],
                    lossy=True, lossless=False, bitonal=False, color=True, gray=True, set_to_gray=False,
                )
                try:
                    doc.subset_fonts()
                except Exception:
                    pass
                doc.save(tmp, garbage=4, deflate=True, deflate_images=True, deflate_fonts=True, clean=True)
                result["pages"] = pages
        src_size = src.stat().st_size
        new_size = tmp.stat().st_size
        if quality_key != "lossless" and new_size > src_size:
            # never inflate: fall back to an optimised lossless container, or the original
            tmp.unlink(missing_ok=True)
            with pymupdf.open(src) as doc:
                doc.save(tmp, garbage=4, deflate=True, deflate_images=True, deflate_fonts=True, clean=True)
            if tmp.stat().st_size >= src_size:
                tmp.unlink(missing_ok=True)
                shutil.copyfile(src, tmp)
            new_size = tmp.stat().st_size
        os.replace(tmp, dst)
        result["ok"] = True
        result["size"] = dst.stat().st_size
        if src_size > 0:
            result["saved_pct"] = max(0.0, (1.0 - new_size / src_size) * 100.0)
    except Exception as exc:
        try:
            if tmp_name:
                Path(tmp_name).unlink(missing_ok=True)
        except Exception:
            pass
        result["error"] = str(exc)
    return result