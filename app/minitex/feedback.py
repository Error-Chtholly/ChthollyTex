"""Local bug-report capture and direct e-mail hand-off helpers (stdlib only).

Reports are generated locally and never uploaded automatically.  When the user
explicitly clicks "Send directly", the previewed report is submitted over HTTPS
to a relay (FormSubmit) addressed to ``chthollytex@163.com``; the user's local
mail client is not launched.  If the relay is unavailable, the UI offers a
mailto fallback.  Reports contain error details and environment metadata; they
do not include full source files.
"""
from __future__ import annotations

import json
import platform
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import i18n
from .branding import APP_BUILD, APP_CHANNEL, APP_CODENAME, APP_NAME, APP_VERSION, AUTHOR
from .paths import user_data_dir

OFFICIAL_EMAIL = "chthollytex@163.com"
MAX_MAILTO_BODY = 1800
RELAY_ENDPOINT = "https://formsubmit.co/ajax/" + OFFICIAL_EMAIL
RELAY_ORIGIN = "https://errorchtholly.github.io"
RELAY_TIMEOUT = 25
MAX_DIRECT_BODY = 11000


def reports_dir() -> Path:
    d = user_data_dir() / "bug_reports"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _settings_snapshot(settings) -> dict:
    if settings is None:
        return {}
    out = {}
    try:
        for key in ("theme", "language", "editor_font_family", "editor_font_size"):
            out[key] = settings.get(key, "")
    except Exception:
        return {}
    return out


def _system_info() -> str:
    return (f"OS: {platform.platform()}\nArchitecture: {platform.machine()}\n"
            f"Python: {platform.python_version()}")


def build_report(kind: str, summary: str, detail: str = "", log: str = "",
                 settings=None, extra: dict | None = None) -> dict:
    now = time.time()
    extra = extra if isinstance(extra, dict) else {}
    lines = [
        f"{APP_NAME} {APP_VERSION} ({APP_CODENAME} · {APP_CHANNEL}) build {APP_BUILD}",
        f"Author: {AUTHOR}",
        f"Time: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(now))}",
        _system_info(),
    ]
    snap = _settings_snapshot(settings)
    if snap:
        lines.append("Settings: " + ", ".join(f"{k}={v}" for k, v in snap.items()))
    for key in ("engine", "project_name", "file_name"):
        if extra.get(key):
            lines.append(f"{key}: {extra[key]}")
    lines += ["", "---- SUMMARY ----", str(summary or kind)]
    if detail:
        lines += ["", "---- DETAIL ----", str(detail)[:4000]]
    issues = extra.get("issues")
    if isinstance(issues, list) and issues:
        lines += ["", "---- ISSUES ----"]
        for issue in issues[:10]:
            if not isinstance(issue, dict):
                continue
            lines.append(f"[{issue.get('severity', 'error')}] line {issue.get('line', 0)}: "
                         f"{issue.get('title', '')} | {issue.get('message', '')}")
            if issue.get("hint"):
                lines.append(f"  hint: {issue.get('hint')}")
    if log:
        text = str(log)
        tail = text[-3500:] if len(text) > 3500 else text
        lines += ["", "---- LOG TAIL ----", tail]
    lines += ["", "---- NOTE ----",
              i18n.tr("由用户在 ChthollyTeX 内确认后发送；仅包含上方错误与运行环境信息，不包含完整源文件。")]
    body = "\n".join(lines)
    return {"kind": str(kind or "bug"), "summary": str(summary or kind or "Bug report")[:160],
            "created": now, "body": body[:12000], "email": OFFICIAL_EMAIL,
            "app_version": APP_VERSION}


def format_report(report) -> str:
    if isinstance(report, dict):
        return str(report.get("body") or "")
    return str(report or "")


def _prune(folder: Path, pattern: str, keep: int = 8) -> None:
    try:
        files = sorted(folder.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in files[keep:]:
            old.unlink(missing_ok=True)
    except OSError:
        pass


def save_report(report: dict, pending: bool = False) -> Path:
    folder = reports_dir()
    data = dict(report) if isinstance(report, dict) else {
        "kind": "bug", "summary": "Bug report", "created": time.time(), "body": format_report(report)}
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(float(data.get("created", time.time()) or time.time())))
    (folder / f"report-{stamp}.txt").write_text(format_report(data), encoding="utf-8")
    (folder / f"report-{stamp}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "last_report.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    _prune(folder, "report-*.txt")
    _prune(folder, "report-*.json")
    if pending:
        write_pending(data)
    return folder / "last_report.json"


def write_pending(data: dict) -> None:
    try:
        (user_data_dir() / "pending_feedback.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def load_pending() -> dict | None:
    try:
        p = user_data_dir() / "pending_feedback.json"
        if p.exists():
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and raw.get("body"):
                return raw
    except Exception:
        pass
    return None


def clear_pending() -> None:
    try:
        (user_data_dir() / "pending_feedback.json").unlink(missing_ok=True)
    except OSError:
        pass


def record_pending(kind: str, summary: str, detail: str = "", log: str = "",
                   settings=None, extra: dict | None = None, software_bug: bool = False) -> dict:
    report = build_report(kind, summary, detail, log, settings, extra)
    # Uncaught application exceptions are always ChthollyTeX software bugs.
    is_bug = bool(software_bug or str(kind).lower() in ("crash", "internal_error", "ui_bug", "software_bug"))
    report["software_bug"] = is_bug
    report["auto_feedback_allowed"] = is_bug
    report["classification"] = {
        "is_software_bug": is_bug,
        "category": "software_bug" if is_bug else "non_software",
        "reason": str(summary or kind)[:300],
    }
    if not is_bug:
        report["body"] = ("[LOCAL ONLY · NOT A CHTHOLLYTeX SOFTWARE BUG]\n" + report["body"])
    save_report(report, pending=True)
    return report


_SOFTWARE_BUG_CODES = {"app_bug", "internal_error", "ui_bug", "software_bug"}
_NON_SOFTWARE_CODES = {
    "missing_template", "missing_file", "math", "env", "undefined_cmd", "unicode",
    "reference", "citation", "overfull", "font", "other", "general", "warnings", "pdf_warning",
}
_NON_SOFTWARE_KEYWORDS = (
    "missing character", "undefined control sequence", "file `", "file '", "not found",
    "i couldn't open", "citation", "reference", "overfull", "underfull", "font",
    "package ", "class ", "missing number", "runaway argument", "emergency stop",
)


def classify_build_result(result: dict) -> dict:
    """Classify a failed build: ONLY genuine ChthollyTeX software bugs may trigger
    automatic feedback e-mail prompts.  User document errors, missing publisher
    templates/packages/styles, and external environment failures stay local.
    """
    result = result if isinstance(result, dict) else {}
    issues = [i for i in (result.get("issues") or []) if isinstance(i, dict)]
    if result.get("software_bug") is True:
        return {"is_software_bug": True, "category": "software_bug", "reason": "software flag"}
    for item in issues:
        if item.get("software_bug") is True or str(item.get("code") or "") in _SOFTWARE_BUG_CODES:
            return {"is_software_bug": True, "category": str(item.get("code") or "software_bug"), "reason": str(item.get("message") or "")}
    if result.get("missing_template_files") or (isinstance(result.get("root_cause"), dict) and result["root_cause"].get("code") == "missing_template"):
        return {"is_software_bug": False, "category": "missing_template", "reason": "missing publisher template / style files"}
    if issues:
        first = issues[0]
        c = str(first.get("code") or "")
        if c in _NON_SOFTWARE_CODES or c not in _SOFTWARE_BUG_CODES:
            return {"is_software_bug": False, "category": c or "user_or_environment", "reason": str(first.get("message") or "")[:300]}
    err = str(result.get("error") or "")
    if "Traceback (most recent call last)" in err and ("minitex" in err.lower() or "chtholly" in err.lower()):
        return {"is_software_bug": True, "category": "internal_error", "reason": err[:300]}
    return {"is_software_bug": False, "category": "environment_or_unknown", "reason": err[:300]}


def should_auto_capture(result: dict) -> bool:
    """Automatic bug-report draft/e-mail prompts are allowed ONLY for software bugs."""
    return bool(classify_build_result(result).get("is_software_bug"))


def build_build_report(result: dict, settings=None, project_name: str = "", file_name: str = "") -> dict:
    result = result if isinstance(result, dict) else {}
    issues = []
    errors = []
    for item in result.get("issues", []) or []:
        if not isinstance(item, dict):
            continue
        row = {"severity": item.get("severity", "error"), "line": item.get("line", 0),
               "title": item.get("title", ""), "message": item.get("message", ""),
               "hint": item.get("hint", "")}
        issues.append(row)
        if row["severity"] == "error":
            errors.append(row)
    first = (errors or issues or [{}])[0]
    summary = i18n.tr("编译错误：{title}").replace("{title}", str(first.get('title') or first.get('message') or 'LaTeX build failed'))
    log = result.get("log") or result.get("error") or ""
    report = build_report("build", summary, settings=settings, log=log,
                          extra={"engine": result.get("engine", ""), "project_name": project_name,
                                 "file_name": file_name, "issues": issues})
    cls = classify_build_result(result)
    report["software_bug"] = bool(cls.get("is_software_bug"))
    report["classification"] = cls
    if not report["software_bug"]:
        # Never present a non-software issue as a bug report for auto e-mail.
        report["auto_feedback_allowed"] = False
        report["summary"] = i18n.tr("非软件问题（仅本地提示）：{cat}").replace("{cat}", str(cls.get("category") or "user/environment"))
        report["body"] = ("[LOCAL ONLY · NOT A CHTHOLLYTeX SOFTWARE BUG]\n"
                          f"Category: {cls.get('category')}\nReason: {cls.get('reason')}\n\n" + report["body"])
    else:
        report["auto_feedback_allowed"] = True
    return report


def send_direct(subject: str, body, report: dict | None = None,
                timeout: int = RELAY_TIMEOUT, endpoint: str | None = None) -> dict:
    """Send a feedback report directly over HTTPS (no local mail client).

    Returns ``{"ok": bool, "needs_activation": bool, "message": str,
    "error": str, "status": int}``.  Only called after explicit user consent.
    """
    text = format_report(body) if isinstance(body, dict) else str(body or "")
    text = text[:MAX_DIRECT_BODY]
    subj = str(subject or f"[{APP_NAME} {APP_VERSION}] Feedback")[:160]
    payload = {
        "_subject": subj,
        "_captcha": "false",
        "_template": "box",
        "message": text,
        "app": f"{APP_NAME} {APP_VERSION} ({APP_CODENAME} · {APP_CHANNEL})",
        "kind": str((report or {}).get("kind") or "feedback"),
        "software_bug": "yes" if bool((report or {}).get("software_bug")) else "no",
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 ChthollyTeX/" + APP_VERSION,
        "Origin": RELAY_ORIGIN,
        "Referer": RELAY_ORIGIN + "/",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    url = endpoint or RELAY_ENDPOINT
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        ctx = ssl.create_default_context() if url.lower().startswith("https://") else None
        with urllib.request.urlopen(req, timeout=max(5, int(timeout)), context=ctx) as resp:
            status = int(getattr(resp, "status", 200))
            raw = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:400]
        except Exception:
            pass
        return {"ok": False, "needs_activation": False, "message": detail,
                "error": f"HTTP {exc.code}", "status": int(exc.code)}
    except Exception as exc:
        return {"ok": False, "needs_activation": False, "message": "",
                "error": f"{type(exc).__name__}: {exc}"[:240], "status": 0}
    message = raw
    success = False
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            message = str(parsed.get("message") or raw)
            success = str(parsed.get("success", "")).strip().lower() in ("true", "1", "ok", "yes")
    except Exception:
        success = status in (200, 201, 202) and "error" not in raw.lower()
    low = message.lower()
    needs_activation = "needs activation" in low or "activate form" in low or "activation" in low
    if success and not needs_activation:
        return {"ok": True, "needs_activation": False, "message": message, "error": "", "status": status}
    err = "relay needs one-time activation" if needs_activation else (message or f"HTTP {status}")
    return {"ok": False, "needs_activation": bool(needs_activation), "message": message,
            "error": str(err)[:300], "status": status}


def mailto_url(subject: str, body) -> str:
    text = format_report(body) if isinstance(body, dict) else str(body or "")
    if len(text) > MAX_MAILTO_BODY:
        text = text[:MAX_MAILTO_BODY] + "\n\n" + i18n.tr("[正文较长，完整内容已保存到本地 bug_reports 文件夹]")
    quote = urllib.parse.quote
    return f"mailto:{OFFICIAL_EMAIL}?subject={quote(str(subject or 'ChthollyTeX bug report')[:160])}&body={quote(text)}"