"""Offline unit checks for GitHub update states, installer asset selection and messages."""
import os
import sys
import threading
import time
from pathlib import Path

HF = Path(__file__).resolve().parents[1]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(HF / "app"))
sys.path.insert(0, str(HF / "pydeps"))
from minitex import i18n, updater  # noqa: E402

FAIL = []


def check(cond, msg):
    if not cond:
        FAIL.append(msg)
        print("FAIL:", msg)


def expect_error(fn, needle_zh, needle_en):
    try:
        fn()
    except updater.UpdateError as exc:
        msg = str(exc)
        check(needle_zh in msg, f"zh error missing {needle_zh!r}: {msg[:80]}")
        i18n.set_language("en")
        en = i18n.tr(msg)
        i18n.set_language("zh")
        check(en != msg and needle_en in en and not any("\u4e00" <= c <= "\u9fff" for c in en),
              f"en error bad: {en[:120]}")
        return
    check(False, f"expected UpdateError for {needle_zh}")


def main():
    i18n.set_language("zh")
    # version helpers
    check(updater.is_newer("v1.4.3", "1.4.2"), "1.4.3 should be newer")
    check(not updater.is_newer("v1.4.2", "1.4.2"), "same version not newer")
    check(updater.normalize_version("v1.4.2.0") == "1.4.2", "normalize 1.4.2.0")
    check(updater.parse_version("garbage") == (0, 0, 0, 0), "garbage version")

    # asset selection
    a = updater.select_installer_asset([
        {"name": "notes.txt", "browser_download_url": "https://x/notes.txt"},
        {"name": "chthollytex-portable.zip", "browser_download_url": "https://x/p.zip"},
        {"name": "ChthollyTeX-Setup-v1.4.3.exe", "browser_download_url": "https://x/s.exe", "size": 123},
    ])
    check(a and a["name"] == "ChthollyTeX-Setup-v1.4.3.exe" and a["size"] == 123, f"asset select bad: {a}")
    check(updater.select_installer_asset([{"name": "x.exe", "browser_download_url": "http://x/x.exe"}]) is None,
          "http asset must be rejected")

    # 404 + repo missing
    orig_req, orig_repo = updater._request_json, updater.repo_state
    try:
        updater._request_json = lambda url, timeout: ({"message": "Not Found"}, 404)
        updater.repo_state = lambda timeout=8.0: "missing"
        expect_error(updater.fetch_latest_release, "暂未找到官方仓库", "not found on GitHub yet")
        # 404 + repo exists but no release
        updater.repo_state = lambda timeout=8.0: "ok"
        expect_error(updater.fetch_latest_release, "还没有发布任何 Release", "has not published any Release")
        # 403 rate limit
        updater._request_json = lambda url, timeout: ({"message": "rate limit"}, 403)
        expect_error(updater.fetch_latest_release, "拒绝了本次请求", "rejected this request")
        # 500
        updater._request_json = lambda url, timeout: (None, 503)
        expect_error(updater.fetch_latest_release, "服务暂时不可用", "temporarily unavailable")
        # 200 message
        updater._request_json = lambda url, timeout: ({"message": "API rate limit exceeded"}, 200)
        expect_error(updater.fetch_latest_release, "GitHub 返回提示", "returned a notice")
        # 200 missing tag
        updater._request_json = lambda url, timeout: ({"name": "draft"}, 200)
        expect_error(updater.fetch_latest_release, "缺少可识别的版本号", "no recognisable version number")
        # 200 valid newer
        payload = {"tag_name": "v1.4.3", "name": "v1.4.3 Polka", "body": "notes", "html_url": "https://github.com/x/y",
                   "assets": [{"name": "ChthollyTeX-Setup-v1.4.3.exe", "browser_download_url": "https://x/s.exe", "size": 9}]}
        updater._request_json = lambda url, timeout: (payload, 200)
        info = updater.fetch_latest_release("1.4.2")
        check(info["available"] is True and info["version"] == "1.4.3" and info["asset"], f"newer info bad: {info}")
        info2 = updater.fetch_latest_release("1.4.3")
        check(info2["available"] is False, "same version available should be False")

        # transport errors
        import urllib.error

        def raise_url(*_a, **_k):
            raise urllib.error.URLError("dns failure")

        updater._request_json = orig_req
        import urllib.request
        orig_open = urllib.request.urlopen
        try:
            urllib.request.urlopen = raise_url
            expect_error(lambda: updater.fetch_latest_release("1.4.2"), "无法连接 GitHub", "Could not reach GitHub")
        finally:
            urllib.request.urlopen = orig_open
    finally:
        updater._request_json, updater.repo_state = orig_req, orig_repo

    # download validation
    expect_error(lambda: updater.download_file("http://insecure/x.exe", Path(os.environ.get("TEMP", ".")) / "x.exe"),
                 "必须为 HTTPS", "must use HTTPS")

    # worker thread: result callback must arrive on the main thread via queued signal
    try:
        from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer
        app = QCoreApplication.instance() or QCoreApplication(sys.argv[:1])
        orig_fetch = updater.fetch_latest_release

        def slow_fetch(current="1.4.2", timeout=8.0, api=None):
            time.sleep(0.05)
            return {"version": "1.4.3", "available": True, "asset": None}

        updater.fetch_latest_release = slow_fetch
        worker = updater.UpdateCheckWorker("1.4.2")
        got = {}
        main_tid = threading.get_ident()

        def on_checked(info):
            got["info"] = info
            got["tid"] = threading.get_ident()

        worker.checked.connect(on_checked)
        loop = QEventLoop()
        worker.finished.connect(loop.quit)
        QTimer.singleShot(4000, loop.quit)
        worker.start()
        check(worker.isRunning(), "worker should be running after start")
        loop.exec()
        QCoreApplication.processEvents()
        check(got.get("info", {}).get("version") == "1.4.3", f"worker did not deliver info: {got}")
        check(got.get("tid") == main_tid, f"worker callback ran off main thread: {got.get('tid')} vs {main_tid}")
        check(worker.wait(1000), "worker should be joinable after finish")
        # close must not block on a stuck daemon check
        def stuck(*_a, **_k):
            time.sleep(30)
            return {}

        updater.fetch_latest_release = stuck
        w2 = updater.UpdateCheckWorker("1.4.2")
        w2.start()
        t0 = time.time()
        check(w2.wait(120) is False, "stuck worker wait should time out quickly")
        check(time.time() - t0 < 1.5, "wait(120) blocked too long")
        updater.fetch_latest_release = orig_fetch
    except Exception as exc:
        import traceback
        traceback.print_exc()
        check(False, f"worker test raised {exc}")

    print(f"UPDATER_FAILS={len(FAIL)}")
    for f in FAIL:
        print(" -", f)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())