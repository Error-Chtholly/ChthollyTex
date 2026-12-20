"""GitHub Release update checker and installer downloader (stdlib only).

The application only reports an available update and never downloads or runs
anything until the user explicitly chooses to update.  Preferences and the
learned profile live in ``userdata`` and are preserved by the silent installer.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from .branding import APP_VERSION

REPO = "Error-Chtholly/ChthollyTex"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{REPO}/releases"
USER_AGENT = f"ChthollyTeX/{APP_VERSION}"


class UpdateError(Exception):
    pass


def api_url() -> str:
    return os.environ.get("CHTHOLLY_UPDATE_API", API_URL) or API_URL


def parse_version(text: object) -> tuple[int, int, int, int]:
    s = str(text or "").strip().lstrip("vV")
    m = re.match(r"^(\d+(?:\.\d+){0,3})", s)
    if not m:
        return (0, 0, 0, 0)
    parts = [int(x) for x in m.group(1).split(".")]
    while len(parts) < 4:
        parts.append(0)
    return tuple(parts[:4])  # type: ignore[return-value]


def normalize_version(text: object) -> str:
    parts = list(parse_version(text))
    while len(parts) > 3 and parts[-1] == 0:
        parts.pop()
    return ".".join(str(x) for x in parts)


def is_newer(latest: object, current: object = APP_VERSION) -> bool:
    return parse_version(latest) > parse_version(current)


def select_installer_asset(assets: object) -> dict | None:
    if not isinstance(assets, list):
        return None
    candidates: list[tuple[int, dict]] = []
    for item in assets:
        if not isinstance(item, dict):
            continue
        url = str(item.get("browser_download_url") or "").strip()
        name = str(item.get("name") or "").strip()
        if not url.startswith("https://") or not name.lower().endswith(".exe"):
            continue
        low = name.lower()
        score = 0
        if "setup" in low:
            score += 5
        if "chthollytex" in low:
            score += 4
        if "installer" in low:
            score += 2
        if not re.search(r"v?\d+\.\d+\.\d+", low):
            score += 1
        candidates.append((score, item))
    if not candidates:
        return None
    candidates.sort(key=lambda pair: (-pair[0], str(pair[1].get("name", "")).lower()))
    best = candidates[0][1]
    try:
        size = int(best.get("size") or 0)
    except (TypeError, ValueError):
        size = 0
    return {"name": str(best.get("name") or "ChthollyTeX-Setup.exe"),
            "url": str(best.get("browser_download_url") or ""), "size": size}


def _request_json(url: str, timeout: float) -> tuple[object, int]:
    """Return (decoded JSON, HTTP status); status 0 means a transport failure."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(2_000_000)
            return json.loads(raw.decode("utf-8", errors="replace")), int(getattr(resp, "status", 200) or 200)
    except urllib.error.HTTPError as exc:
        return None, int(getattr(exc, "code", 0) or 0)
    except urllib.error.URLError as exc:
        raise UpdateError(f"无法连接 GitHub：{exc.reason}。请检查网络，或稍后在可访问 GitHub 的环境重试。") from exc
    except (TimeoutError, OSError) as exc:
        raise UpdateError(f"连接 GitHub 超时或中断：{exc}。请检查网络后重试。") from exc


def repo_state(timeout: float = 8.0) -> str:
    """Return ``"ok"``, ``"missing"`` or ``"blocked"`` for the official repository."""
    try:
        data, status = _request_json(f"https://api.github.com/repos/{REPO}", timeout)
    except UpdateError:
        return "blocked"
    if status == 200 and isinstance(data, dict) and not data.get("message"):
        return "ok"
    if status in (404, 451):
        return "missing"
    return "blocked"


def fetch_latest_release(current: str = APP_VERSION, timeout: float = 8.0, api: str | None = None) -> dict:
    """Return normalised release metadata (does not decide whether to install)."""
    url = api or api_url()
    data, status = _request_json(url, timeout)
    if status in (404, 451) and not api:
        # Distinguish "repository does not exist yet" from "no release published".
        if repo_state(timeout) == "missing":
            raise UpdateError(f"GitHub 上暂未找到官方仓库 {REPO}，自动更新功能尚未启用。\n\n"
                              "您可以继续正常使用当前版本；待作者发布仓库与 Release 后，此功能会自动生效。")
        raise UpdateError(f"官方仓库 {REPO} 目前还没有发布任何 Release，因此暂无可更新版本。\n\n"
                          "这属于正常状态，不影响软件使用。")
    if status in (401, 403, 429):
        raise UpdateError(f"GitHub 拒绝了本次请求（HTTP {status}），可能是访问受限或频率限制。\n\n请稍后重试，或手动访问 {RELEASES_URL} 查看。")
    if status and status >= 500:
        raise UpdateError(f"GitHub 服务暂时不可用（HTTP {status}），请稍后重试。")
    if status not in (0, 200):
        raise UpdateError(f"检查更新失败：GitHub 返回 HTTP {status}。请稍后重试，或手动访问 {RELEASES_URL}。")
    if not isinstance(data, dict):
        raise UpdateError("更新服务返回了无法识别的响应，请稍后重试。")
    if data.get("message"):
        raise UpdateError(f"GitHub 返回提示：{data.get('message')}")
    tag = str(data.get("tag_name") or data.get("name") or "").strip()
    if parse_version(tag) == (0, 0, 0, 0):
        raise UpdateError("该 Release 缺少可识别的版本号（形如 v1.4.2），暂时无法比较版本。")
    info = {
        "version": normalize_version(tag),
        "tag": tag,
        "name": str(data.get("name") or tag),
        "notes": str(data.get("body") or ""),
        "html_url": str(data.get("html_url") or RELEASES_URL),
        "published_at": str(data.get("published_at") or ""),
        "asset": select_installer_asset(data.get("assets")),
        "available": is_newer(tag, current),
        "current": current,
    }
    return info


def download_file(url: str, dest: str | Path, progress=None, cancel=None, timeout: float = 20.0) -> Path:
    """Download an installer over HTTPS to ``dest`` atomically."""
    if not str(url or "").startswith("https://"):
        raise UpdateError("更新下载地址必须为 HTTPS")
    target = Path(dest)
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    req = urllib.request.Request(str(url), headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp, open(part, "wb") as fh:
            total = int(resp.headers.get("Content-Length") or 0)
            got = 0
            while True:
                if cancel and cancel():
                    raise UpdateError("已取消更新下载")
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                fh.write(chunk)
                got += len(chunk)
                if progress:
                    try:
                        progress(got, total)
                    except Exception:
                        pass
        if total and got != total:
            raise UpdateError("更新安装包下载不完整，请稍后重试")
        part.replace(target)
        return target
    except UpdateError:
        part.unlink(missing_ok=True)
        raise
    except Exception as exc:
        part.unlink(missing_ok=True)
        raise UpdateError(f"下载更新失败：{exc}") from exc


try:  # Qt workers are available inside the desktop application.
    import threading
    from PySide6.QtCore import QObject, QThread, Signal

    class UpdateCheckWorker(QObject):
        """Non-blocking release check that never keeps the app alive on exit.

        A daemon Python thread is used instead of QThread so a slow or blocked
        DNS lookup can never stall window shutdown or crash on process exit.
        """
        checked = Signal(object)
        failed = Signal(str)
        finished = Signal()

        def __init__(self, current: str = APP_VERSION, api: str | None = None, parent=None):
            super().__init__(parent)
            self._current = current
            self._api = api
            self._thread: threading.Thread | None = None

        def isRunning(self) -> bool:
            t = self._thread
            return bool(t is not None and t.is_alive())

        def start(self):
            if self.isRunning():
                return
            self._thread = threading.Thread(target=self._run, name="ChthollyUpdateCheck", daemon=True)
            self._thread.start()

        def wait(self, ms: int | None = None) -> bool:
            t = self._thread
            if t is None:
                return True
            try:
                t.join(None if not ms else max(0.0, ms / 1000.0))
            except Exception:
                pass
            return not t.is_alive()

        def _run(self):
            try:
                info = fetch_latest_release(self._current, api=self._api)
                try:
                    self.checked.emit(info)
                except RuntimeError:
                    pass
            except Exception as exc:
                try:
                    self.failed.emit(str(exc))
                except RuntimeError:
                    pass
            finally:
                try:
                    self.finished.emit()
                except RuntimeError:
                    pass

    class UpdateDownloadWorker(QThread):
        progress = Signal(int, int)
        downloaded = Signal(str)
        failed = Signal(str)

        def __init__(self, asset: dict, dest_dir: str | Path, parent=None):
            super().__init__(parent)
            self._asset = dict(asset or {})
            self._dest_dir = Path(dest_dir)
            self._cancelled = False

        def cancel(self):
            self._cancelled = True

        def run(self):
            try:
                name = Path(str(self._asset.get("name") or "ChthollyTeX-Setup.exe")).name
                path = download_file(str(self._asset.get("url") or ""), self._dest_dir / name,
                                     progress=lambda g, t: self.progress.emit(int(g), int(t)),
                                     cancel=lambda: self._cancelled)
                self.downloaded.emit(str(path))
            except Exception as exc:
                self.failed.emit(str(exc))
except Exception:  # pragma: no cover - headless test environments without PySide6
    pass