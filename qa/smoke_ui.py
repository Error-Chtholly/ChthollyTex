"""Offscreen smoke & regression checks for Volta Stable delivery."""
import os
import re
import sys
import tempfile
import traceback
from pathlib import Path

HF = Path(__file__).resolve().parents[1]
tmp_root = Path(tempfile.mkdtemp(prefix="ct_ui_"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["CHTHOLLY_USER_DATA"] = str(tmp_root / "userdata")
os.environ["CHTHOLLY_TINYTEX"] = r"D:\minitexlive\ChthollyTeX\TinyTeX"
sys.path.insert(0, str(HF / "app"))
sys.path.insert(0, str(HF / "pydeps"))

from PySide6.QtWidgets import QApplication, QDialog  # noqa: E402
from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtGui import QTextCursor  # noqa: E402

import pymupdf  # noqa: E402
from minitex import i18n, feedback, template_pack_std, template_pack_zh, settings as settings_mod  # noqa: E402
from minitex.i18n_en import EN, PATTERNS  # noqa: E402
from minitex.editor import LatexEditor, COMPLETIONS  # noqa: E402
from minitex.preview import PreviewPane, PdfView  # noqa: E402
from minitex.project import TEMPLATES, create_project  # noqa: E402
from minitex import pdf_ops  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv[:1])
i18n.install(app)
CJK = re.compile(r"[\u3400-\u9fff]")
FAIL = []


def check(cond, msg):
    if not cond:
        FAIL.append(msg)
        print("FAIL:", msg)
    return cond


def make_pdf(path: Path, text="Hello PDF annotation sample 中文标注测试"):
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((72, 90), text, fontsize=16, fontname="china-s")
    page.insert_text((72, 140), "Second line for selection and search.", fontsize=12)
    page.insert_text((72, 180), "Third line search keyword alpha alpha.", fontsize=12)
    doc.save(str(path))
    doc.close()


def test_editor_zh_en():
    i18n.set_language("zh")
    ed = LatexEditor("\\begin{document}\n    \\section{测试}\n\\end{document}\n")
    check(ed.wrap_enabled, "editor default wrap should be enabled")
    check(bool(ed.placeholderText()), "editor placeholder missing")
    ed.resize(600, 400)
    ed.show()
    app.processEvents()
    ed.viewport().grab()
    # completion catalogue: Chinese mode every detail must be Chinese
    missing_zh = [c.name for c in COMPLETIONS if not CJK.search(i18n.tr(c.detail))]
    check(not missing_zh, f"zh completion details missing Chinese: {missing_zh[:8]} ({len(missing_zh)})")
    # env highlight helper should run without error and find partners
    ed.setPlainText("\\begin{itemize}\n    \\item one\n\\end{itemize}\n")
    cur = ed.textCursor(); cur.setPosition(4); ed.setTextCursor(cur)
    ranges = ed._matching_environment_ranges()
    check(len(ranges) == 2, f"env pair highlight expected 2 ranges got {ranges}")
    # completion popup with backslash
    ed.setPlainText("")
    ed.show(); ed.setFocus()
    cur = ed.textCursor(); cur.insertText("\\")
    ed.setTextCursor(cur)
    ed._refresh_completion(force=True)
    app.processEvents()
    check(ed._popup is not None and ed._popup.isVisible(), "backslash should open completion popup")
    check(len(ed._popup_items) > 0, "completion popup empty")
    zh_ok = all(CJK.search(c.detail or "") for c in ed._popup_items)
    check(zh_ok, "popup items contain non-Chinese explanation in zh mode: " + str([c.detail for c in ed._popup_items if not CJK.search(c.detail or '')][:5]))
    ed._hide_completion()
    # English mode: no CJK in completion details/names, placeholder English, env label
    i18n.set_language("en")
    ed.clear(); ed.setPlainText("")
    ed.setPlaceholderText(i18n.tr("在这里输入 LaTeX 源码 · 输入 \\ 可唤出补全列表，Ctrl+Space 手动补全，Ctrl+Enter 编译"))
    check(not CJK.search(ed.placeholderText()), f"placeholder still Chinese in EN: {ed.placeholderText()}")
    bad = [c.name for c in COMPLETIONS if CJK.search(i18n.tr(c.detail)) or CJK.search(i18n.tr(c.name))]
    check(not bad, f"EN completion still Chinese: {bad[:8]}")
    check(i18n.tr("常用环境 · 本地学习") == "Frequent environment · learned locally", "EN env dynamic detail")
    check(i18n.tr("LaTeX 环境") == "LaTeX environment", "EN LaTeX env label")
    i18n.set_language("zh")


def test_pdf_preview():
    i18n.set_language("zh")
    pdf = tmp_root / "sample.pdf"
    make_pdf(pdf)
    pane = PreviewPane()
    pane.resize(640, 720)
    pane.show()
    pane.load_pdf(str(pdf))
    app.processEvents()
    view = pane.view
    check(pane.annot_bar.isVisible(), "annot bar hidden after load")
    check(pane.search_btn.isEnabled(), "search button disabled after load")
    # select all text on page
    view.select_all_page_text()
    check(bool(view.selected_text().strip()), "selected_text empty")
    check(view.apply_markup_to_selection("highlight"), "highlight apply failed")
    check(view.pending_annotation_count() == 1, "pending count != 1")
    check(view.undo_annotation(), "undo failed")
    check(view.pending_annotation_count() == 0, "undo did not clear")
    check(view.redo_annotation(), "redo failed")
    check(view.pending_annotation_count() == 1, "redo count != 1")
    # search
    view.set_search_query("alpha")
    app.processEvents()
    total = getattr(view, "_search_total", getattr(view, "_search_count", None))
    check(bool(view._search_hits), f"search hits empty ({total})")
    view.search_next(); view.search_prev()
    # add shape & note ops like the UI would
    view._ops.append({"kind": "rect", "page": 0, "color": "#FFC83D", "width": 2.0, "opacity": 1.0,
                      "rect": [80, 200, 200, 240]})
    view._ops.append({"kind": "note", "page": 0, "color": "#FFC83D", "x": 120, "y": 260,
                      "text": "中文便签 note"})
    view.viewport().grab()
    saved = view.save_annotations()
    check(saved, "save_annotations failed")
    check(view.pending_annotation_count() == 0, "pending after save not cleared")
    doc = pymupdf.open(str(pdf))
    check(len(list(doc[0].annots())) >= 2, "saved annots missing")
    doc.close()
    # flattened copy
    flat = tmp_root / "flat.pdf"
    pane.load_pdf(str(pdf))
    view._ops.append({"kind": "highlight", "page": 0, "color": "#FFC83D", "width": 1.0, "opacity": 0.35,
                      "rects": [[70, 75, 200, 100]]})
    ok = view.save_annotations(flat, flatten=True)
    check(ok and flat.exists() and flat.stat().st_size > 1000, "flatten export failed")
    # search bar interactions & pending confirmation dialog construct (no exec)
    pane.open_search()
    pane.search_edit.setText("sample")
    app.processEvents()
    check(pane.search_bar.isVisible(), "search bar should be visible")
    pane.close_search()
    # dialogs construct sanity (avoid nested event loop)
    from minitex.preview import _TextPromptDialog, _ConfirmDialog
    d1 = _TextPromptDialog(pane, "添加文本框", "输入要写入 PDF 的文字", "hello")
    d1.show(); app.processEvents(); d1.close()
    d2 = _ConfirmDialog(pane, "清空全部标注", "确定清空全部未保存的标注吗？", "全部清空")
    d2.show(); app.processEvents(); d2.close()
    pane.close()


def insert_path(*args, **kwargs):
    return None


def test_templates():
    i18n.set_language("zh")
    expected = {"achemso_en", "revtex_en", "mnras_en", "amsart_en", "twocol_conference_en",
                "mcm_zh", "ee_report_zh", "med_report_zh", "law_paper_zh", "econ_report_zh",
                "se_doc_zh", "eng_design_zh"}
    check(expected.issubset(TEMPLATES.keys()), f"templates missing: {expected - set(TEMPLATES.keys())}")
    check(len(TEMPLATES) == 31, f"TEMPLATES count {len(TEMPLATES)} != 31")
    for k in sorted(expected):
        t = TEMPLATES[k]
        files = t.get("files") or {}
        total = sum(len(v) for v in files.values() if isinstance(v, str))
        check(bool(files) and total > 300, f"template content too small: {k} ({total})")
        for lang in ("zh", "en"):
            i18n.set_language(lang)
            for field in ("title", "desc"):
                s = i18n.tr(t.get(field, ""))
                if not s:
                    check(False, f"template {k} missing {field}")
    i18n.set_language("zh")


def test_i18n_strings():
    i18n.set_language("en")
    checks = [
        ("保存标注失败", "Could not save annotations"),
        ("撤销标注", "Undo annotation"),
        ("PDF 标注尚未保存", "Unsaved PDF annotations"),
        ("自动换行显示", "Word wrap"),
        ("PDF 有未保存的标注，自动编译已暂停 · 保存或撤销标注后继续", "PDF has unsaved annotations — auto build paused · save or undo annotations to continue"),
        ("安装包文件不完整", "The installer file is incomplete"),
        ("偏好设置已从备份恢复", "Preferences restored from backup"),
        ("探索未定义", "探索未定义"),
        ("常用环境 · 本地学习", "Frequent environment · learned locally"),
    ]
    for src, dst in checks:
        got = i18n.tr(src)
        check(got == dst, f"i18n mismatch {src!r}: got {got!r} want {dst!r}")
    # no Chinese left in new preview static strings
    for s in ("选择文字（拖动复制）", "高亮所选文字", "添加便签批注", "另存为带标注的 PDF…", "导出扁平化副本…"):
        check(not CJK.search(i18n.tr(s)), f"EN preview label still Chinese: {s} -> {i18n.tr(s)}")
    for k in ("achemso_en", "mcm_zh", "law_paper_zh", "eng_design_zh"):
        t = TEMPLATES[k]
        check(not CJK.search(i18n.tr(t["title"])) and not CJK.search(i18n.tr(t["desc"])), f"EN template text Chinese: {k}")
    # feedback report English
    rep = feedback.build_build_report({"issues": [{"severity": "error", "line": 3, "title": "Undefined control sequence", "message": "x", "hint": "check"}], "log": "err", "engine": "xelatex"}, None, "proj", "main.tex")
    check("Build error:" in rep["summary"], f"EN build report summary Chinese: {rep['summary']}")
    check("Sent only after the user confirms" in rep["body"], "EN feedback note missing")
    i18n.set_language("zh")


def test_main_window():
    from minitex.window import MainWindow
    i18n.set_language("zh")
    s = settings_mod.Settings()
    check(s.get("editor_wrap", False) is True, "settings default wrap not true")
    win = MainWindow(settings=s)
    win.resize(1280, 800)
    win.show(); app.processEvents()
    proj_dir = tmp_root / "proj"
    proj = create_project(proj_dir, "demo_proj", "article_en")
    win._load_project(proj, str(proj.main_file))
    app.processEvents()
    check(win.sidebar.isVisible(), "sidebar should be visible after open project")
    check(win.preview.isVisible(), "preview should be visible after open project")
    ed = win._current_editor()
    check(ed is not None, "no current editor")
    if ed:
        check(ed.wrap_enabled, "new project editor wrap should be on")
        check(win.tb_wrap.isChecked(), "tb_wrap not checked")
        win._toggle_word_wrap(False)
        check(not ed.wrap_enabled and not win.tb_wrap.isChecked(), "toggle wrap off failed")
        win._toggle_word_wrap(True)
        check(ed.wrap_enabled and win.tb_wrap.isChecked(), "toggle wrap on failed")
        # context menu construction
        menu = win._build_editor_context_menu(ed)
        texts = [a.text() for a in menu.actions()]
        check(any("规则化" in t for t in texts), f"context menu missing format: {texts[:10]}")
        check(any("自动换行" in t for t in texts), "context menu missing wrap")
        # formatting still works
        ed.setPlainText("\\section{A}\n\\begin{itemize}\n\\item x\n\\end{itemize}\n")
        win._format_structure("document")
        txt = ed.toPlainText()
        check("    \\item x" in txt, f"format structure failed: {txt!r}")
    # command list includes new wrap and callbacks callable
    cmds = win._command_commands()
    titles = [c["title"] for c in cmds]
    check("切换自动换行" in titles, "command palette missing toggle wrap")
    check(all(callable(c.get("command", {}).get("callback")) for c in cmds), "command palette has non-callable callback")
    # simulate command palette: type a command, press Enter, and execute callback
    from PySide6.QtTest import QTest
    from minitex.dialogs import CommandPalette
    dlg = CommandPalette(win, cmds)
    dlg.show(); app.processEvents()
    dlg.search.setText("切换自动换行")
    app.processEvents()
    check(dlg.list.count() >= 1, "command palette filtered empty")
    before_wrap = win._current_editor().wrap_enabled if win._current_editor() else None
    QTest.keyClick(dlg.search, Qt.Key.Key_Return)
    app.processEvents()
    check(dlg.selected is not None, "command palette Enter produced no selection")
    check(dlg.result() == QDialog.DialogCode.Accepted, "command palette Enter did not accept")
    check(win._run_palette_selection(dlg.selected), "palette selection could not run")
    app.processEvents()
    after_wrap = win._current_editor().wrap_enabled if win._current_editor() else None
    check(before_wrap != after_wrap, "palette command did not take effect")
    if win._current_editor() and not win._current_editor().wrap_enabled:
        win._toggle_word_wrap(True)
    # context menu main build
    mm = win._build_main_menu()
    check(len(mm.actions()) > 4, "main menu too short")
    # save before closing so no modal prompt blocks the offscreen runner
    win._save_all(False)
    win.close()
    app.processEvents()


def test_installer_assets():
    src = Path(r"D:\minitexlive\_chtholly_work\installer\wrapper\ChthollyInstaller.cs").read_text(encoding="utf-8")
    check("十九套" not in src and "十九种" not in src, "installer still mentions 19 templates")
    check("31" in src, "installer should mention 31 templates")
    check("PDF" in src and "标注" in src, "installer should mention PDF annotations")


def main():
    for fn in (test_editor_zh_en, test_pdf_preview, test_templates, test_i18n_strings, test_main_window, test_installer_assets):
        try:
            print(">>", fn.__name__)
            fn()
        except Exception:
            FAIL.append(fn.__name__ + " raised")
            traceback.print_exc()
    print(f"SMOKE_FAILS={len(FAIL)}")
    for f in FAIL:
        print(" -", f)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())