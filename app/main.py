"""ChthollyTeX entry point."""
from __future__ import annotations

import ctypes
import os
import sys
import time
import traceback
from pathlib import Path

# Ensure the application package is importable when frozen or run from source.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from minitex import i18n, theme
from minitex.branding import APP_CODENAME, APP_NAME, APP_VERSION, AUTHOR
from minitex.paths import assets_dir, find_tinytex, user_data_dir
from minitex.settings import Settings
from minitex.widgets import SplashScreen
from minitex.window import MainWindow


def _set_windows_app_id():
    if os.name != "nt":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ErrorChtholly.ChthollyTeX.1.4.3")
    except Exception:
        pass


def _install_excepthook():
    def hook(exc_type, exc_value, exc_tb):
        text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            log_path = user_data_dir() / "last_error.log"
            log_path.write_text(text, encoding="utf-8")
        except Exception:
            log_path = None
        try:
            from minitex import feedback
            feedback.record_pending("crash", f"未捕获异常：{exc_type.__name__}: {exc_value}", text, software_bug=True)
        except Exception:
            pass
        try:
            if QApplication.instance() is not None:
                where = f"\n\n错误记录已写入：{log_path}" if log_path else ""
                QMessageBox.critical(None, f"{APP_NAME} 遇到问题", f"发生未预期的错误：\n{exc_value}{where}\n\n已生成反馈草稿，下次启动时可选择发送到 chthollytex@163.com。")
        except Exception:
            pass
        try:
            sys.__excepthook__(exc_type, exc_value, exc_tb)
        except Exception:
            pass
    sys.excepthook = hook


def _self_test() -> int:
    """Hidden integration check used to verify a frozen portable build."""
    import json
    import shutil
    import tempfile

    from PySide6.QtGui import QFontDatabase

    report = {"ok": False, "steps": {}}
    os.environ["CHTHOLLY_SELF_TEST"] = "1"
    work = Path(tempfile.mkdtemp(prefix="chtholly_selftest_"))
    if not os.environ.get("CHTHOLLY_USER_DATA"):
        os.environ["CHTHOLLY_USER_DATA"] = str(work / "userdata")
    app = QApplication(sys.argv)
    window = None
    holder: dict = {}
    try:
        from minitex.compiler import BuildWorker, diagnose_build, export_pdf
        from minitex.help_content import HELP_TOPICS
        from minitex.project import create_project

        app.setStyle("Fusion")
        theme.register_fonts()
        i18n.set_language("zh")
        theme.apply_theme("crimson")
        app.setFont(theme.ui_font(10))
        app.setStyleSheet(theme.qss())
        i18n.install(app)
        from minitex.branding import APP_CODENAME, APP_VERSION
        report["steps"]["version_ok"] = bool(APP_VERSION == "1.4.3" and APP_CODENAME == "Volta")
        report["steps"]["assets_ok"] = (assets_dir() / "logo.ico").exists() and (assets_dir() / "logo_256.png").exists()
        report["steps"]["fonts"] = len(QFontDatabase.families())
        report["steps"]["theme_count"] = len(theme.THEME_ORDER)
        report["steps"]["themes_ok"] = all(all(hasattr(theme, k.upper()) for k in theme.PALETTES[t]) for t in theme.THEME_ORDER)
        report["steps"]["help_topics"] = len(HELP_TOPICS)
        report["steps"]["help_ok"] = len(HELP_TOPICS) >= 10
        from minitex.project import TEMPLATES
        report["steps"]["template_count"] = len(TEMPLATES)
        report["steps"]["templates_ok"] = len(TEMPLATES) >= 40
        from minitex import journal_templates as jt
        pub_ids = list(jt.template_ids())
        pub_missing = {}
        for tid in pub_ids:
            meta = jt.get_template(tid) or {}
            req = meta.get("required_files") or []
            missing = [r for r in req if not (jt.asset_dir(tid) / r).is_file()]
            if missing or not req:
                pub_missing[tid] = missing or ["manifest"]
        report["steps"]["publisher_templates"] = len(pub_ids)
        report["steps"]["publisher_templates_ok"] = bool(len(pub_ids) >= 9 and not pub_missing)
        report["steps"]["publisher_missing"] = pub_missing
        from minitex import poetry
        q = poetry.pick_quote()
        report["steps"]["poetry_ok"] = bool(isinstance(q, dict) and q.get("zh") and q.get("en") and q.get("src_en"))
        report["steps"]["missing_bst_detect_ok"] = bool(
            jt.extract_missing_template_files("I couldn't open style file IEEEtran.bst") == ["IEEEtran.bst"]
            and jt.infer_template("", "", ["IEEEtran.bst"]) == "ieee_journal"
        )
        from minitex import feedback as _fb
        report["steps"]["feedback_classify_ok"] = bool(
            not _fb.should_auto_capture({"issues": [{"severity": "error", "code": "missing_template"}], "missing_template_files": ["IEEEtran.bst"]})
            and not _fb.should_auto_capture({"issues": [{"severity": "error", "code": "undefined_cmd"}]})
            and _fb.should_auto_capture({"issues": [{"severity": "error", "code": "app_bug"}]})
        )
        report["steps"]["diagnose_ok"] = bool(diagnose_build([
            {"severity": "error", "message": r"Undefined control sequence \foo", "code": "undefined_cmd", "line": 5}
        ], "", "pdflatex"))
        tinytex = find_tinytex()
        report["steps"]["tinytex_ok"] = bool(tinytex and (tinytex / "bin" / "windows" / "latexmk.exe").exists())
        if report["steps"]["tinytex_ok"]:
            project = create_project(work, "selftest", "article_en")
            result = {}
            progress_events: list[tuple[int, str, float]] = []
            worker = BuildWorker(tinytex, project.root, project.main_file, project.engine, project.build_dir, timeout=120)
            worker.progressChanged.connect(lambda pct, stage, elapsed: progress_events.append((int(pct), str(stage), float(elapsed))))
            worker.buildFinished.connect(lambda r: result.update(r))
            worker.run()
            report["steps"]["build_ok"] = bool(result.get("success"))
            report["steps"]["progress_events"] = len(progress_events)
            report["steps"]["progress_ok"] = bool(
                len(progress_events) >= 4 and progress_events[-1][0] == 100
                and progress_events[0][0] <= 5 and any(p >= 60 for p, _s, _t in progress_events)
            )
            report["steps"]["build_issues"] = [i.get("message") for i in result.get("issues", [])][:3]
            pdf = Path(result.get("pdf", ""))
            if pdf.exists():
                import pymupdf
                with pymupdf.open(pdf) as doc:
                    report["steps"]["pages"] = doc.page_count
                    report["steps"]["page1_text_len"] = len(doc[0].get_text())
                lossless = project.root / "out-lossless.pdf"
                compact = project.root / "out-compact.pdf"
                r1 = export_pdf(pdf, lossless, "lossless")
                r2 = export_pdf(pdf, compact, "compact")
                report["steps"]["export_lossless_ok"] = bool(r1.get("ok"))
                report["steps"]["export_compact_ok"] = bool(r2.get("ok"))
                report["steps"]["lossless_identical"] = bool(r1.get("ok") and lossless.read_bytes() == pdf.read_bytes())
                report["steps"]["compact_bytes"] = r2.get("size", 0)

                settings = Settings()
                report["steps"]["first_run_defaults_ok"] = bool(
                    settings.get("language") == "zh"
                    and settings.get("first_run_done") is False
                    and settings.get("adaptive_prompt_done") is False
                    and settings.get("adaptive_prefs") is False
                )
                settings.data["theme"] = "crimson"
                settings.data["restore_last_project"] = False
                settings.data["recent"] = []
                settings.data["open_tabs"] = []
                settings.data["window_geometry"] = ""

                def rebuild_window(old, state):
                    i18n.set_language(settings.get("language", "zh"))
                    theme.apply_theme(settings.get("theme", theme.DEFAULT_THEME))
                    app.setFont(theme.ui_font(10))
                    app.setStyleSheet(theme.qss())
                    new_win = MainWindow(settings, tinytex, rebuild_callback=rebuild_window)
                    holder["win"] = new_win
                    return new_win

                window = MainWindow(settings, tinytex, rebuild_callback=rebuild_window)
                holder["win"] = window
                window.resize(1280, 820)
                window.show()
                window._selftest_quiet = True
                window.open_path(project.root)
                for _ in range(16):
                    app.processEvents()
                report["steps"]["ui_tabs"] = window.tabs.count()
                try:
                    report["steps"]["welcome_templates"] = len(window.welcome.template_buttons)
                    report["steps"]["welcome_templates_ok"] = len(window.welcome.template_buttons) == len(TEMPLATES)
                except Exception:
                    report["steps"]["welcome_templates_ok"] = False
                try:
                    from minitex.dialogs import UpdateNotesDialog as _UND
                    _und = _UND(window, {"version": "1.4.3", "name": "ChthollyTeX v1.4.3", "installed_from": "1.4.2",
                                          "notes": "## Highlights\n- test", "html_url": "https://github.com/Error-Chtholly/ChthollyTex/releases"})
                    report["steps"]["update_notes_ok"] = bool("Highlights" in _und.notes.toPlainText() and "test" in _und.notes.toPlainText())
                    _und.close(); _und.deleteLater()
                except Exception:
                    report["steps"]["update_notes_ok"] = False
                report["steps"]["project_path_shown"] = str(project.root.resolve()) in window.titlebar.project_pill.toolTip()
                ed = window._current_editor()
                report["steps"]["editor_prefs_ok"] = bool(ed is not None and ed.line_spacing >= 1.3 and ed.font_family)
                if ed is not None:
                    ed.flash_line(1, 1, 1)
                    report["steps"]["flash_ok"] = ed._flash_span is not None
                    ed.clear_flash()
                else:
                    report["steps"]["flash_ok"] = False
                from minitex.dialogs import BuildErrorDialog
                err_dlg = BuildErrorDialog(window, [
                    {"severity": "error", "line": 3, "file": str(project.main_file), "title": "示例错误", "hint": "示例修正建议"}
                ], [{"title": "示例诊断", "detail": "示例详情"}])
                report["steps"]["error_popup_ok"] = bool(err_dlg._errors and err_dlg.ok_btn.isEnabled())
                err_dlg.close()
                err_dlg.deleteLater()
                settings.set("theme", "porcelain", save=False)
                window._recreate_for_theme("porcelain", "crimson")
                for _ in range(10):
                    app.processEvents()
                window = holder.get("win", window)
                report["steps"]["theme_switch_ok"] = bool(theme.CURRENT_THEME == "porcelain" and window.tabs.count() >= 1)
                window._set_theme("crimson")
                for _ in range(10):
                    app.processEvents()
                window = holder.get("win", window)
                report["steps"]["theme_restore_ok"] = bool(theme.CURRENT_THEME == "crimson" and window.tabs.count() >= 1)
                # Bilingual runtime switch: force a full rebuild in English, confirm
                # toolbar/help translate, then restore Chinese for the default run.
                settings.set("language", "en", save=False)
                window._recreate_for_theme("crimson", "crimson", force=True, old_lang="zh")
                for _ in range(10):
                    app.processEvents()
                window = holder.get("win", window)
                from minitex.help_content import get_help_topics
                report["steps"]["lang_switch_en_ok"] = bool(
                    i18n.is_en()
                    and "Compile" in window.titlebar.compile_btn.text()
                    and window.tabs.count() >= 1
                )
                report["steps"]["help_en_ok"] = bool(
                    len(get_help_topics()) >= 28 and get_help_topics()[0]["cat"] == "Quick Start"
                )
                settings.set("language", "zh", save=False)
                i18n.set_language("zh")
                window._recreate_for_theme("crimson", "crimson", force=True, old_lang="en")
                for _ in range(10):
                    app.processEvents()
                window = holder.get("win", window)
                report["steps"]["lang_restore_ok"] = bool(
                    not i18n.is_en() and "编译" in window.titlebar.compile_btn.text() and window.tabs.count() >= 1
                )
                from minitex.adaptive import AdaptiveProfile
                prof = AdaptiveProfile(settings)
                prof.clear()
                report["steps"]["adaptive_off_silent"] = prof.total_signals() == 0
                settings.set("adaptive_prefs", True, save=False)
                prof.record("theme", "porcelain")
                prof.record("theme", "porcelain")
                report["steps"]["adaptive_ok"] = bool(
                    prof.total_signals() == 2 and any(s.get("kind") == "theme" for s in prof.suggestions(settings))
                )
                prof.record_token("\\section")
                prof.record_token("\\section")
                prof.record_action("compile")
                report["steps"]["adaptive_tokens_ok"] = bool(
                    prof.token_counts().get("\\section") == 2 and prof.action_counts().get("compile") == 1
                )
                window.adaptive = prof
                from PySide6.QtWidgets import QMenu
                tm = QMenu()
                a_compile = tm.addAction("编译 PDF", lambda: None)
                a_export = tm.addAction("导出 PDF…", lambda: None)
                window._instrument_menu_action(a_compile)
                window._instrument_menu_action(a_export)
                window._prioritize_menu(tm)
                cmds = window._command_commands()
                report["steps"]["menu_adaptive_ok"] = bool(
                    tm.actions() and tm.actions()[0].text().startswith("★ ")
                    and a_compile.text().startswith("★ ")
                    and any(c.get("title") == "编译 PDF" and c.get("adaptive_count") == 1 for c in cmds)
                )
                # Command palette regression: Enter on a filtered command must run its callback.
                try:
                    from PySide6.QtCore import Qt as _Qt
                    from PySide6.QtTest import QTest as _QTest
                    import minitex.window as _win_mod
                    side_before = bool(window.sidebar.isVisible())
                    pdlg = _win_mod.CommandPalette(window, cmds)
                    pdlg.search.setText("切换侧栏")
                    app.processEvents()
                    _QTest.keyClick(pdlg.search, _Qt.Key.Key_Return)
                    app.processEvents()
                    ran = window._run_palette_selection(pdlg.selected) if pdlg.selected else False
                    for _ in range(4):
                        app.processEvents()
                    side_after = bool(window.sidebar.isVisible())
                    report["steps"]["palette_ok"] = bool(
                        ran and pdlg.selected and side_before and not side_after
                        and prof.action_counts().get("toggle_sidebar", 0) == 1
                    )
                    if side_after != side_before:
                        window._toggle_sidebar(side_before)
                except Exception:
                    report["steps"]["palette_ok"] = False
                prof.clear()
                report["steps"]["adaptive_clear_ok"] = prof.total_signals() == 0
                settings.set("adaptive_prefs", False, save=False)
                settings.save()
                from minitex import feedback, updater
                fake_assets = [{"name": "notes.txt", "browser_download_url": "https://example.com/notes.txt"},
                               {"name": "ChthollyTeX-Setup-v9.9.9.exe", "browser_download_url": "https://example.com/setup.exe", "size": 100}]
                picked = updater.select_installer_asset(fake_assets)
                report["steps"]["update_core_ok"] = bool(
                    updater.is_newer("v1.4.3", "1.4.2") and not updater.is_newer("v1.4.1", "1.4.2")
                    and updater.normalize_version("v1.5.0") == "1.5.0"
                    and picked and picked.get("name") == "ChthollyTeX-Setup-v9.9.9.exe"
                )
                fp_issue = {"issues": [{"severity": "error", "line": 3, "title": "Undefined control sequence", "hint": "检查命令拼写"}], "log": "! Undefined control sequence."}
                fp_report = feedback.build_build_report(fp_issue, settings, "demo", "main.tex")
                mail = feedback.mailto_url("test", fp_report)
                report["steps"]["feedback_ok"] = bool(
                    "chthollytex@163.com" in mail and "Undefined control sequence" in feedback.format_report(fp_report)
                )
                from minitex.editor import format_latex_structure as _fmt
                formatted = _fmt("\\begin{itemize}\n\\item A\n\\begin{enumerate}\n\\item B\n\\end{enumerate}\n\\end{itemize}")
                report["steps"]["format_ok"] = bool(
                    any(line.lstrip().startswith("\\item A") and line.startswith(("    ", "\t")) for line in formatted.splitlines())
                )
                prefs_zip = work / "prefs_test.zip"
                settings.backup_preferences(dest=prefs_zip, tag="selftest")
                settings.set("theme", "porcelain", save=False)
                settings.restore_preferences(prefs_zip)
                report["steps"]["prefs_backup_ok"] = bool(prefs_zip.exists() and settings.get("theme") == "crimson")
                report["steps"]["preview_loaded"] = window.preview.load_pdf(pdf)
                for _ in range(6):
                    app.processEvents()
                report["steps"]["preview_pages"] = window.preview.view.page_count()
                report["steps"]["ui_shot_ok"] = False
                shot = os.environ.get("CHTHOLLY_SELF_TEST_SHOT")
                if shot:
                    window.grab().save(shot)
                    report["steps"]["ui_shot_ok"] = Path(shot).exists() and Path(shot).stat().st_size > 10000
    except Exception:
        report["error"] = traceback.format_exc()
    finally:
        try:
            if window is not None:
                window.preview.clear_document()
                window.close()
        except Exception:
            pass
        try:
            app.processEvents()
        except Exception:
            pass
    steps = report["steps"]
    report["ok"] = bool(
        steps.get("version_ok")
        and steps.get("assets_ok") and steps.get("tinytex_ok") and steps.get("build_ok")
        and steps.get("export_lossless_ok") and steps.get("export_compact_ok")
        and steps.get("lossless_identical") and steps.get("themes_ok") and steps.get("help_ok")
        and steps.get("templates_ok") and steps.get("error_popup_ok")
        and steps.get("publisher_templates_ok") and steps.get("poetry_ok")
        and steps.get("missing_bst_detect_ok") and steps.get("feedback_classify_ok")
        and steps.get("progress_ok") and steps.get("welcome_templates_ok") and steps.get("update_notes_ok")
        and steps.get("diagnose_ok") and steps.get("flash_ok") and steps.get("project_path_shown")
        and steps.get("editor_prefs_ok") and steps.get("theme_switch_ok") and steps.get("theme_restore_ok")
        and steps.get("lang_switch_en_ok") and steps.get("lang_restore_ok") and steps.get("help_en_ok")
        and steps.get("adaptive_ok") and steps.get("adaptive_off_silent") and steps.get("first_run_defaults_ok")
        and steps.get("adaptive_tokens_ok") and steps.get("adaptive_clear_ok") and steps.get("menu_adaptive_ok")
        and steps.get("palette_ok")
        and steps.get("update_core_ok") and steps.get("feedback_ok") and steps.get("format_ok")
        and steps.get("prefs_backup_ok")
        and steps.get("ui_tabs") == 1
        and steps.get("preview_loaded") and (steps.get("preview_pages") or 0) >= 1
        and (not os.environ.get("CHTHOLLY_SELF_TEST_SHOT") or steps.get("ui_shot_ok"))
    )
    out = os.environ.get("CHTHOLLY_SELF_TEST_OUT") or str(Path(tempfile.gettempdir()) / "chtholly_selftest.json")
    try:
        Path(out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    shutil.rmtree(work, ignore_errors=True)
    return 0 if report["ok"] else 1


def main() -> int:
    if "--self-test" in sys.argv[1:]:
        return _self_test()
    _set_windows_app_id()
    _install_excepthook()

    args = sys.argv[1:]
    no_splash = "--no-splash" in args
    path_args = [a for a in args if not a.startswith("--")]
    open_path = path_args[0] if path_args else None

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(AUTHOR)
    app.setApplicationVersion(APP_VERSION)
    app.setStyle("Fusion")
    theme.register_fonts()
    settings = Settings()
    i18n.set_language(settings.get("language", "zh"))
    theme.apply_theme(settings.get("theme", theme.DEFAULT_THEME))
    app.setFont(theme.ui_font(10))
    app.setWindowIcon(QIcon(str(assets_dir() / "logo.ico")))
    app.setStyleSheet(theme.qss())
    i18n.install(app)

    # First launch: ask for interface language, then ask (default off) whether
    # local adaptive preference learning may be enabled. Both answers persist;
    # later changes live in Preferences.
    if not settings.get("first_run_done") or not settings.get("adaptive_prompt_done"):
        try:
            from minitex.dialogs import AdaptivePromptDialog, FirstRunLanguageDialog
            if not settings.get("first_run_done"):
                lang_dlg = FirstRunLanguageDialog()
                lang_dlg.exec()
                chosen = i18n.normalize(getattr(lang_dlg, "choice", "zh") or "zh")
                i18n.set_language(chosen)
                settings.set("language", chosen, save=False)
                settings.set("first_run_done", True, save=False)
                settings.save()
                app.setFont(theme.ui_font(10))
                app.setStyleSheet(theme.qss())
            if not settings.get("adaptive_prompt_done"):
                ad_dlg = AdaptivePromptDialog()
                ad_dlg.exec()
                settings.set("adaptive_prefs", bool(getattr(ad_dlg, "choice", False)), save=False)
                settings.set("adaptive_prompt_done", True, save=False)
                settings.save()
        except Exception:
            settings.set("first_run_done", True, save=False)
            settings.set("adaptive_prompt_done", True, save=False)
            settings.save()

    splash: SplashScreen | None = None
    if not no_splash:
        splash = SplashScreen()
        splash.show()
        app.processEvents()

    def step(value: float, text: str):
        if splash is not None:
            splash.set_progress(value, text)
            app.processEvents()
        time.sleep(0.05)

    step(0.16, i18n.tr("正在加载界面与字体…"))
    step(0.36, i18n.tr("正在定位 TinyTeX 排版引擎…"))
    tinytex = find_tinytex()
    step(0.58, i18n.tr("正在装配学术排版工作台…"))

    window: MainWindow | None = None

    def rebuild_window(old, state):
        nonlocal window
        i18n.set_language(settings.get("language", "zh"))
        theme.apply_theme(settings.get("theme", theme.DEFAULT_THEME))
        app.setFont(theme.ui_font(10))
        app.setStyleSheet(theme.qss())
        app.setWindowIcon(QIcon(str(assets_dir() / "logo.ico")))
        new_win = MainWindow(settings, tinytex, rebuild_callback=rebuild_window)
        window = new_win
        return new_win

    window = MainWindow(settings, tinytex, rebuild_callback=rebuild_window)
    step(0.80, i18n.tr("正在恢复编辑环境…"))
    window.show()
    app.processEvents()
    step(0.94, i18n.tr("即将就绪…"))

    def ready():
        nonlocal splash
        if splash is not None:
            splash.set_progress(1.0, i18n.tr("准备就绪"))
            splash.finish(window)
            splash.close()
            splash.deleteLater()
            splash = None
        if window is None:
            return
        window.raise_()
        window.activateWindow()
        if open_path:
            try:
                window.open_path(open_path)
            except Exception:
                window._show_welcome()
        else:
            window.restore_startup_project()

    if splash is not None:
        QTimer.singleShot(720, ready)
    else:
        QTimer.singleShot(0, ready)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())