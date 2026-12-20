"""Compile every starter template with the bundled TinyTeX and report warnings."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(r"D:\minitexlive\_chtholly_work")
APP = ROOT / "app"
DEPS = ROOT / "pydeps"
TINYTEX = Path(r"D:\minitexlive\ChthollyTeX\TinyTeX")
BIN = TINYTEX / "bin" / "windows"
sys.path.insert(0, str(DEPS))
sys.path.insert(0, str(APP))

from minitex.project import TEMPLATES  # noqa: E402


def compile_one(key: str, base: Path) -> tuple[bool, str, float]:
    tpl = TEMPLATES[key]
    folder = base / key
    folder.mkdir(parents=True, exist_ok=True)
    for rel, content in tpl["files"].items():
        p = folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8", newline="\n")
    engine_flag = "-xelatex" if tpl["engine"] == "xelatex" else "-pdf"
    env = os.environ.copy()
    env["PATH"] = str(BIN) + os.pathsep + env.get("PATH", "")
    env["max_print_line"] = "1000"
    t0 = time.time()
    try:
        proc = subprocess.run(
            [str(BIN / "latexmk.exe"), engine_flag, "-interaction=nonstopmode", "-halt-on-error",
             "-file-line-error", "main.tex"],
            cwd=str(folder), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=180,
        )
        stdout = proc.stdout.decode("utf-8", errors="replace")
        ok = proc.returncode == 0 and (folder / "main.pdf").exists()
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT", time.time() - t0
    dur = time.time() - t0
    log = folder / "main.log"
    warns: list[str] = []
    if log.exists():
        text = log.read_text(encoding="utf-8", errors="replace")
        for line in text.splitlines():
            s = line.strip()
            if (s.startswith("!") or "LaTeX Warning:" in s or "Package natbib Warning:" in s
                    or "Missing character" in s or "Undefined control sequence" in s
                    or "Citation" in s and "undefined" in s or "Reference" in s and "undefined" in s):
                if "Font shape" in s:
                    continue
                warns.append(s)
    # de-duplicate
    seen = set()
    uniq = []
    for w in warns:
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    summary = "; ".join(uniq[:4])
    if not ok:
        errs = [l.strip() for l in stdout.splitlines() if l.startswith("!") or "Error" in l or l.startswith("./main.tex:")]
        if errs:
            summary = " || ".join(errs[:4]) + ((" || " + summary) if summary else "")
        elif not summary:
            summary = "exit=%d, no pdf" % proc.returncode
    return ok, summary, dur


def main():
    keys = sys.argv[1:] or list(TEMPLATES.keys())
    only_extra = "--extra" in keys
    if only_extra:
        keys = [k for k in keys if k != "--extra"]
        keys = keys or ["achemso_en", "revtex_en", "mnras_en", "amsart_en", "twocol_conference_en",
                        "mcm_zh", "ee_report_zh", "med_report_zh", "law_paper_zh", "econ_report_zh",
                        "se_doc_zh", "eng_design_zh"]
    base = Path(tempfile.mkdtemp(prefix="ct_tpl_"))
    fails = 0
    for k in keys:
        ok, msg, dur = compile_one(k, base)
        print(("PASS" if ok and not msg else ("WARN" if ok else "FAIL")) + f" {k:24s} {dur:5.1f}s {msg[:220]}")
        if not ok:
            fails += 1
    print(f"TOTAL {len(keys)} FAIL {fails} at {base}")
    shutil.rmtree(base, ignore_errors=True)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())