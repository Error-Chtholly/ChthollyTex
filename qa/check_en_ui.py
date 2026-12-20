"""Runtime English-mode audit: every visible widget text in key screens must be English."""
import os
import re
import sys
import tempfile
import traceback
from pathlib import Path

HF = Path(__file__).resolve().parents[1]
tmp_root = Path(tempfile.mkdtemp(prefix="ct_en_ui_"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["CHTHOLLY_USER_DATA"] = str(tmp_root / "userdata")
os.environ["CHTHOLLY_TINYTEX"] = r"D:\minitexlive\_chtholly_work\_out\dist\ChthollyTeX\TinyTeX"
os.environ["CHTHOLLY_UPDATE_API"] = "http://127.0.0.1:9/none"
sys.path.insert(0, str(HF / "app"))
sys.path.insert(0, str(HF / "pydeps"))

from PySide6.QtWidgets import (  # noqa: E402
    QApplication, QLabel, QAbstractButton, QLineEdit, QComboBox, QGroupBox,
    QTabWidget, QListWidget, QTableWidget, QWidget, QToolBar, QStatusBar,
)
from PySide6.QtGui import QAction  # noqa: E402

from minitex import i18n, settings as settings_mod  # noqa: E402
from minitex.project import create_project  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv[:1])
i18n.install(app)
i18n.set_language("en")
CJK = re.compile(r"[\u3400-\u9fff]")
FAIL = []
ALLOW = {"简体中文", "中文", "中"}  # native language label is intentionally shown in its own script


def check(cond, msg):
    if not cond:
        FAIL.append(msg)
        print("FAIL:", msg)


def scan(root, label, skip_inputs=True):
    if root is None:
        return
    root.show()
    app.processEvents()
    seen = set()
    for w in [root] + root.findChildren(QWidget):
        if not w.isVisible():
            continue
        texts = []
        if isinstance(w, QLabel):
            t = w.text()
            if not t.startswith("<"):
                texts.append(("label", t))
        elif isinstance(w, QAbstractButton):
            texts.append(("button", w.text()))
        elif isinstance(w, QLineEdit) and not skip_inputs:
            texts.append(("input", w.text()))
        elif isinstance(w, QLineEdit):
            texts.append(("placeholder", w.placeholderText()))
        elif isinstance(w, QComboBox):
            for i in range(w.count()):
                texts.append(("combo", w.itemText(i)))
        elif isinstance(w, QGroupBox):
            texts.append(("group", w.title()))
        elif isinstance(w, QTabWidget):
            for i in range(w.count()):
                texts.append(("tab", w.tabText(i)))
        if not isinstance(w, (QListWidget, QTableWidget)):
            texts.append(("tooltip", w.toolTip()))
            texts.append(("windowTitle", w.windowTitle()))
        for kind, t in texts:
            if not t or t.strip() in ALLOW or t.strip() == "ChthollyTeX":
                continue
            if CJK.search(t):
                key = (kind, t.strip())
                if key not in seen:
                    seen.add(key)
                    FAIL.append(f"[{label}] {kind}: {t.strip()[:120]!r}")
    # actions on root
    for act in root.findChildren(QAction):
        for kind, t in (("action", act.text()), ("action.tip", act.toolTip()), ("action.status", act.statusTip())):
            if t and t.strip() not in ALLOW and CJK.search(t):
                FAIL.append(f"[{label}] {kind}: {t.strip()[:120]!r}")


def make_window():
    from minitex.window import MainWindow
    s = settings_mod.Settings()
    s.set("language", "en", save=False)
    s.set("auto_update_check", False, save=False)
    i18n.set_language("en")
    win = MainWindow(settings=s)
    win.resize(1280, 820)
    win.show()
    app.processEvents()
    return win


def main():
    try:
        win = make_window()
        scan(win, "main/welcome")
        # title bar update pill three states in English
        tb = win.titlebar
        i18n.set_language("en")
        tb.set_update_available({"version": "1.4.3", "available": True})
        check(tb.update_state == "available" and tb.update_btn.isVisible(), "available pill not shown")
        check("Update available" in tb.update_btn.text(), f"available pill text: {tb.update_btn.text()}")
        tb.set_update_status("latest")
        check(tb.update_state == "latest" and "Up to date" in tb.update_btn.text(), f"latest pill: {tb.update_state} {tb.update_btn.text()}")
        tb.set_update_status("offline", "Could not reach GitHub: DNS failed. Check your network.")
        check(tb.update_state == "offline" and "GitHub offline" in tb.update_btn.text(), f"offline pill: {tb.update_state} {tb.update_btn.text()}")
        check("GitHub offline" in tb.update_btn.toolTip(), f"offline tooltip: {tb.update_btn.toolTip()}")
        # _on_update_failed must translate Chinese updater message in EN
        win._on_update_failed("无法连接 GitHub：dns failure。请检查网络，或稍后在可访问 GitHub 的环境重试。", False)
        check(tb.update_state == "offline", "offline state after failure")
        check(not CJK.search(win._update_detail), f"_on_update_failed left Chinese: {win._update_detail[:80]}")
        check(not CJK.search(tb.update_btn.toolTip()), f"offline tooltip has Chinese: {tb.update_btn.toolTip()[:120]}")
        # open project -> editor + welcome pages
        proj = create_project(tmp_root / "proj", "demo_en", "article_en")
        win._load_project(proj, str(proj.main_file))
        app.processEvents()
        scan(win, "main/project")
        ed = win._current_editor()
        if ed:
            scan(ed, "editor")
            check(not CJK.search(ed.placeholderText() or ""), f"editor placeholder: {ed.placeholderText()}")
            menu = win._build_editor_context_menu(ed)
            menu.show()
            app.processEvents()
            for a in menu.actions():
                if a.text() and CJK.search(a.text()):
                    FAIL.append(f"[editor-context] action: {a.text()!r}")
            menu.close()
        main_menu = win._build_main_menu()
        main_menu.show()
        app.processEvents()
        for a in main_menu.findChildren(QAction):
            if a.text() and CJK.search(a.text()):
                FAIL.append(f"[main-menu] action: {a.text()!r}")
        main_menu.close()
        # command palette + quick open
        from minitex.dialogs import (
            CommandPalette, QuickOpenDialog, ExportDialog, NewProjectDialog, SettingsDialog,
            ProjectSearchDialog, ShortcutsDialog, HelpCenterDialog, FeedbackDialog,
            UpdateDialog, UpdateDownloadDialog, AboutDialog, BuildErrorDialog,
            JournalTemplateDialog, UpdateNotesDialog,
        )
        cmds = win._command_commands()
        dlg = CommandPalette(win, cmds)
        app.processEvents()
        for i in range(dlg.list.count()):
            it = dlg.list.item(i)
            title = it.data(257)
            sub = it.data(258)
            if title and CJK.search(i18n.tr(title)):
                FAIL.append(f"[palette] title: {title!r} -> {i18n.tr(title)!r}")
            if sub and CJK.search(i18n.tr(sub)):
                FAIL.append(f"[palette] sub: {sub!r}")
        dlg.search.setText("toggle word wrap")
        app.processEvents()
        check(dlg.list.count() >= 1, "EN palette search for 'toggle word wrap' returned nothing")
        dlg.close()
        d = QuickOpenDialog(win, proj); scan(d, "quick-open"); d.close()
        d = NewProjectDialog(win, win.settings); scan(d, "new-project"); d.close()
        d = SettingsDialog(win, win.settings); scan(d, "settings"); d.close()
        d = ProjectSearchDialog(win, proj); scan(d, "project-search"); d.close()
        d = ShortcutsDialog(win); scan(d, "shortcuts"); d.close()
        d = HelpCenterDialog(win); scan(d, "help"); d.close()
        d = FeedbackDialog(win, None, False); scan(d, "feedback"); d.close()
        d = AboutDialog(win); scan(d, "about"); d.close()
        d = ErrorLogDialogStub = None
        d = BuildErrorDialog(win, [{"severity": "error", "line": 3, "title": "Undefined control sequence", "message": "x", "hint": "check"}], []); scan(d, "build-error"); d.close()
        d = JournalTemplateDialog(win, current="ieee_journal", project_name="demo_en"); scan(d, "journal-template")
        # verify English metadata in list items
        for i in range(d._list.count()):
            t = d._list.item(i).text()
            if t and CJK.search(t):
                FAIL.append(f"[journal-template] item: {t[:100]!r}")
        d.close()
        d = UpdateNotesDialog(win, {"version": "1.4.3", "tag": "v1.4.3", "name": "ChthollyTeX v1.4.3 · Volta", "notes": "### Highlights\n- Journal templates\n- Build progress", "html_url": "https://example.com/release", "published_at": "2026-12-20T00:00:00Z", "installed_from": "1.4.2"}); scan(d, "update-notes"); d.close()
        # welcome recents grid/list + template categories in English
        win._show_welcome(); app.processEvents()
        for label in ("全部模板", "期刊 / 出版社模板", "中文写作", "英文学术", "演示与海报", "其他"):
            win.welcome._set_template_category(None, label); app.processEvents()
        win.welcome.set_recent_view_mode("list"); app.processEvents(); scan(win, "main/welcome-list")
        win.welcome.set_recent_view_mode("grid"); app.processEvents(); scan(win, "main/welcome-grid")
        d = UpdateDialog(win, {"version": "1.4.3", "tag": "v1.4.3", "name": "v1.4.3 Polka", "notes": "Fixes", "html_url": "https://example.com", "published_at": "2026-12-19T00:00:00Z", "asset": {"name": "ChthollyTeX-Setup-v1.4.3.exe", "url": "https://example.com/a.exe", "size": 1000}}); scan(d, "update"); d.close()
        d = UpdateDownloadDialog(win, {"version": "1.4.3", "asset": {"name": "a.exe", "url": "https://example.com/a.exe", "size": 1000}}, tmp_root); scan(d, "update-download"); d.close()
        scan(win, "main/project-after")
        win._save_all(False)
        win.close()
        app.processEvents()
    except Exception:
        FAIL.append("audit raised")
        traceback.print_exc()

    # collapse duplicates
    uniq = []
    for f in FAIL:
        if f not in uniq:
            uniq.append(f)
    print(f"EN_UI_FAILS={len(uniq)}")
    for f in uniq[:80]:
        print(" -", f)
    return 1 if uniq else 0


if __name__ == "__main__":
    raise SystemExit(main())
