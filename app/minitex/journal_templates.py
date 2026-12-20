"""Complete publisher / journal template library with offline fallback and online refresh.

Design goals
------------
* Every supported publisher ships a *complete* local template package inside
  ``assets/publisher_templates/<id>`` (classes, styles, BST files, ORCID
  support, logos, official samples and a compilable ``main.tex``).
* New projects are materialised instantly from the local package, then an
  optional background refresh pulls the latest official archive when online.
* Existing projects can declare their publisher template. Missing required
  files are repaired automatically from the same online-first / local-fallback
  pipeline. Existing project files are never overwritten during *repair*.
* If the user has not declared a template and a build fails because of a
  missing class/style/BST, the caller can infer a candidate, ask the user for
  confirmation, and only then repair.  This module itself never modifies a
  project implicitly.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .paths import assets_dir, find_tinytex

ROOT_DIR_NAME = "publisher_templates"
USER_AGENT = "ChthollyTeX/1.4.3 (+https://github.com/ErrorChtholly/ChthollyTex)"
NETWORK_TIMEOUT = 18

# Ordered for presentation: publisher groups stay adjacent in template grids.
PUBLISHER_ORDER = [
    "ieee_journal",
    "ieee_conference",
    "elsevier_elsarticle",
    "elsevier_cas_dc",
    "elsevier_cas_sc",
    "nature_sn",
    "mdpi",
    "frontiers",
    "science",
]

_MANIFESTS: dict[str, dict] = {}


def templates_root() -> Path:
    return assets_dir() / ROOT_DIR_NAME


def _load_manifests(force: bool = False) -> dict[str, dict]:
    global _MANIFESTS
    if _MANIFESTS and not force:
        return _MANIFESTS
    found: dict[str, dict] = {}
    base = templates_root()
    if base.is_dir():
        for d in sorted(base.iterdir()):
            if not d.is_dir():
                continue
            mf = d / "manifest.json"
            if not mf.is_file():
                continue
            try:
                data = json.loads(mf.read_text(encoding="utf-8"))
                tid = str(data.get("id") or d.name)
                data.setdefault("id", tid)
                found[tid] = data
            except Exception:
                continue
    # deterministic presentation order, unknown additions appended by id
    ordered: dict[str, dict] = {}
    for tid in PUBLISHER_ORDER:
        if tid in found:
            ordered[tid] = found[tid]
    for tid in sorted(found):
        if tid not in ordered:
            ordered[tid] = found[tid]
    _MANIFESTS = ordered
    return _MANIFESTS


def list_templates() -> list[dict]:
    return list(_load_manifests().values())


def template_ids() -> list[str]:
    return list(_load_manifests().keys())


def get_template(tid: str) -> dict | None:
    if not tid:
        return None
    m = _load_manifests()
    if tid in m:
        return m[tid]
    # tolerate friendly aliases / config values such as "ieee" or "elsevier"
    alias = (tid or "").strip().lower()
    aliases = {
        "ieee": "ieee_journal",
        "ieee_journal": "ieee_journal",
        "ieee_conference": "ieee_conference",
        "elsevier": "elsevier_elsarticle",
        "elsarticle": "elsevier_elsarticle",
        "cas-dc": "elsevier_cas_dc",
        "cas-sc": "elsevier_cas_sc",
        "nature": "nature_sn",
        "sn-jnl": "nature_sn",
        "mdpi": "mdpi",
        "frontiers": "frontiers",
        "science": "science",
    }
    resolved = aliases.get(alias)
    return m.get(resolved) if resolved else None


def asset_dir(tid: str) -> Path:
    return templates_root() / tid


def template_entries() -> dict[str, dict]:
    """Return entries compatible with ``project.TEMPLATES``.

    Each entry carries bilingual titles/descriptions so the UI can localise
    without maintaining a second catalogue. ``files`` is empty because the
    complete file set lives in assets and is copied by ``materialize_project``.
    """
    out: dict[str, dict] = {}
    for tid, meta in _load_manifests().items():
        out[tid] = {
            "title": meta.get("title") or tid,
            "title_en": meta.get("title_en") or meta.get("title") or tid,
            "badge": meta.get("badge") or "JOURNAL",
            "desc": meta.get("desc") or "",
            "desc_en": meta.get("desc_en") or "",
            "engine": meta.get("engine") or "pdflatex",
            "files": {},
            "journal_id": tid,
            "publisher": meta.get("publisher") or "",
            "publisher_en": meta.get("publisher_en") or meta.get("publisher") or "",
            "category": "journal",
            "is_journal": True,
        }
    return out


def required_files(tid: str) -> list[str]:
    meta = get_template(tid)
    if not meta:
        return []
    return [str(x).replace("\\", "/") for x in meta.get("required_files", [])]


def starter_files(tid: str) -> set[str]:
    meta = get_template(tid) or {}
    return {str(x).replace("\\", "/") for x in meta.get("starter_files", ["main.tex", "references.bib"])}


def materialize_project(project_root: str | Path, tid: str, overwrite: bool = False) -> list[str]:
    """Copy the complete local publisher package into ``project_root``.

    Returns the list of files written. When ``overwrite`` is false, existing
    files (especially a user's ``main.tex``) are preserved untouched.
    """
    src = asset_dir(tid)
    if not src.is_dir():
        raise FileNotFoundError(f"找不到期刊模板资源：{tid}")
    dst = Path(project_root)
    dst.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for p in sorted(src.rglob("*")):
        if not p.is_file() or p.name == "manifest.json":
            continue
        rel = p.relative_to(src).as_posix()
        target = dst / rel
        if target.exists() and not overwrite:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        written.append(rel)
    return written


def missing_required(project_root: str | Path, tid: str) -> list[str]:
    root = Path(project_root)
    missing: list[str] = []
    for rel in required_files(tid):
        p = root / rel
        try:
            ok = p.is_file() and p.stat().st_size > 0
        except OSError:
            ok = False
        if not ok:
            missing.append(rel)
    return missing


def verify_project(project_root: str | Path, tid: str) -> dict:
    missing = missing_required(project_root, tid)
    return {"id": tid, "ok": not missing, "missing": missing, "total": len(required_files(tid))}


def ensure_local_template(project_root: str | Path, tid: str) -> list[str]:
    """Repair every missing required file from the shipped local package."""
    return materialize_project(project_root, tid, overwrite=False)


# ---------------------------------------------------------------------------
# Template inference (used only to *suggest* a repair, never to mutate silently)
# ---------------------------------------------------------------------------
_FILENAME_RULES: list[tuple[re.Pattern, tuple[str, ...]]] = [
    (re.compile(r"IEEEtran(?:\.cls|\.bst|SN|S|N|SA|\.sty)?", re.I), ("ieee_journal", "ieee_conference")),
    (re.compile(r"elsarticle", re.I), ("elsevier_elsarticle",)),
    (re.compile(r"cas-dc|cas-common", re.I), ("elsevier_cas_dc",)),
    (re.compile(r"cas-sc", re.I), ("elsevier_cas_sc",)),
    (re.compile(r"sn-jnl|sn-[a-z]+\.bst", re.I), ("nature_sn",)),
    (re.compile(r"mdpi\.cls|mdpi\.bst|journalnames\.tex", re.I), ("mdpi",)),
    (re.compile(r"Frontiersin|Frontiers-[A-Za-z]+\.bst|frontiers.*\.cls", re.I), ("frontiers",)),
    (re.compile(r"Science\.bst|scicite\.sty|scifile\.tex", re.I), ("science",)),
]


def infer_from_missing_files(filenames: list[str]) -> str | None:
    text = " ".join(str(x) for x in filenames)
    for pat, candidates in _FILENAME_RULES:
        if pat.search(text):
            return candidates[0]
    return None


def infer_template(main_text: str = "", issue_text: str = "", missing_files: list[str] | None = None) -> str | None:
    """Infer the most likely publisher template from source/log evidence."""
    if missing_files:
        hit = infer_from_missing_files(missing_files)
        if hit:
            # distinguish IEEE conference vs journal from documentclass
            if hit == "ieee_journal" and re.search(r"\\documentclass\s*\[[^\]]*conference", main_text or ""):
                return "ieee_conference"
            return hit
    probe = f"{main_text or ''}\n{issue_text or ''}"
    if re.search(r"\\documentclass\s*\[[^\]]*conference[^\]]*\]\s*\{IEEEtran\}|IEEEtran\.bst", probe) and not re.search(r"\\documentclass\s*\[(?:journal|final)", probe):
        return "ieee_conference"
    if re.search(r"IEEEtran|IEEEtrantools|IEEEtran\.bst", probe, re.I):
        return "ieee_journal"
    if re.search(r"cas-dc|cas-common", probe, re.I):
        # cas-common is shared by both; prefer cas-dc unless main says cas-sc
        return "elsevier_cas_sc" if re.search(r"\\documentclass[^\n]*\{cas-sc\}", probe) else "elsevier_cas_dc"
    if re.search(r"cas-sc", probe, re.I):
        return "elsevier_cas_sc"
    if re.search(r"elsarticle", probe, re.I):
        return "elsevier_elsarticle"
    if re.search(r"sn-jnl|sn-basic|sn-mathphys|sn-nature|sn-vancouver", probe, re.I):
        return "nature_sn"
    if re.search(r"mdpi\.cls|Definitions/mdpi|journalnames\.tex|mdpi\.bst", probe, re.I):
        return "mdpi"
    if re.search(r"Frontiersin|frontiers_|Frontiers-", probe, re.I):
        return "frontiers"
    if re.search(r"scicite|Science\.bst|scifile", probe, re.I):
        return "science"
    return None


def extract_missing_template_files(text: str) -> list[str]:
    """Extract .cls/.sty/.bst filenames that TeX/BibTeX reported as missing."""
    if not text:
        return []
    found: list[str] = []
    patterns = [
        r"File [`']([^'`]+\.(?:cls|sty|bst))['`] not found",
        r"I couldn't open style file\s+([^\s]+\.bst)",
        r"I couldn't open database file\s+([^\s]+\.bib)",
        r"Bst file not found[^:\n]*:\s*([^\s]+\.bst)",
        r"not found[^\n]{0,60}?([A-Za-z0-9_.-]+\.(?:cls|sty|bst))",
    ]
    for pat in patterns:
        for m in re.finditer(pat, text, flags=re.I):
            name = m.group(1).strip().strip("'\"`.,)")
            if name and name not in found:
                found.append(name)
    return found


# ---------------------------------------------------------------------------
# Online refresh (latest official archive -> overlay -> atomic file copy)
# ---------------------------------------------------------------------------
def _download(url: str, timeout: int = NETWORK_TIMEOUT) -> bytes:
    # Hard wall-clock budget even if a mirror trickles bytes slowly.
    budget = max(5, int(timeout))
    deadline = time.monotonic() + budget
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    chunks: list[bytes] = []
    with urllib.request.urlopen(req, timeout=min(budget, 12)) as resp:
        status = getattr(resp, "status", 200)
        if status and status >= 400:
            raise urllib.error.HTTPError(url, status, f"HTTP {status}", resp.headers, None)
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError(f"download exceeded {budget}s budget")
            chunk = resp.read(65536)
            if not chunk:
                break
            chunks.append(chunk)
    data = b"".join(chunks)
    if not data:
        raise ValueError("empty response")
    return data


def _extract_zip_bytes(data: bytes, dest: Path) -> int:
    if data[:4] in (b"<!DO", b"<htm", b"<HTM"):
        raise ValueError("server returned HTML instead of archive")
    import io

    count = 0
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            name = info.filename.replace("\\", "/")
            if name.startswith("/") or ".." in Path(name).parts:
                continue
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)
            count += 1
    return count


def _find_source_for_rel(extracted_root: Path, rel: str) -> Path | None:
    """Locate the newest matching file inside an extracted archive.

    We prefer an exact relative suffix match, then a unique basename match.
    This lets official archives keep their original folder naming while the
    project keeps ChthollyTeX's flat, ready-to-compile layout.
    """
    rel = rel.replace("\\", "/")
    direct = extracted_root / rel
    if direct.is_file():
        return direct
    # exact suffix match (archive may wrap everything in one top folder)
    candidates: list[Path] = []
    for p in extracted_root.rglob("*"):
        if p.is_file() and p.as_posix().endswith("/" + rel):
            candidates.append(p)
    if candidates:
        candidates.sort(key=lambda p: (len(p.as_posix()), p.name.lower()))
        return candidates[0]
    base = Path(rel).name
    by_name = [p for p in extracted_root.rglob("*") if p.is_file() and p.name.lower() == base.lower()]
    if by_name:
        by_name.sort(key=lambda p: (p.as_posix().count("/"), len(p.as_posix())))
        return by_name[0]
    return None


def _tinytex_bin() -> Path | None:
    tt = find_tinytex()
    if not tt:
        return None
    candidates = [
        tt / "bin" / "windows",
        tt / "bin" / "x86_64-linux",
        tt / "bin" / "universal-darwin",
    ]
    for c in candidates:
        if c.is_dir():
            return c
    return None


def _generate_from_ins(ins_path: Path) -> bool:
    bin_dir = _tinytex_bin()
    latex = (bin_dir / "latex.exe") if bin_dir else None
    if latex is None and bin_dir is not None:
        latex = bin_dir / "latex"
    if not latex or not latex.exists():
        return False
    env = dict(os.environ)
    if bin_dir:
        env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    try:
        subprocess.run(
            [str(latex), "-interaction=nonstopmode", "-halt-on-error", ins_path.name],
            cwd=str(ins_path.parent), env=env, capture_output=True, timeout=90,
        )
    except Exception:
        return False
    return any(p.is_file() for p in ins_path.parent.glob("*.cls")) or any(p.is_file() for p in ins_path.parent.glob("*.sty"))


def _cleanup_temp_artifacts(folder: Path):
    for p in folder.iterdir() if folder.is_dir() else []:
        if p.is_file() and p.suffix.lower() in {".log", ".aux", ".toc", ".out", ".fls"}:
            try:
                p.unlink()
            except OSError:
                pass


def _download_sources(meta: dict, staging: Path, project_root: Path, managed_files: list[str],
                      timeout: int = NETWORK_TIMEOUT) -> tuple[list[str], str]:
    """Download all sources into staging and return (copied_rel_list, source_url)."""
    copied: set[str] = set()
    source_urls: list[str] = []
    managed_set = set(managed_files)
    for source in meta.get("online", []) or []:
        kind = source.get("type", "zip")
        got_any = False
        if kind == "zip":
            for url in source.get("urls", []):
                try:
                    data = _download(url, timeout=timeout)
                    extract_dir = staging / "_extract"
                    if extract_dir.exists():
                        shutil.rmtree(extract_dir)
                    extract_dir.mkdir(parents=True, exist_ok=True)
                    _extract_zip_bytes(data, extract_dir)
                    source_urls.append(url)
                    for rel in managed_files:
                        if Path(rel).name in ("main.tex", "references.bib") and rel in managed_set:
                            continue
                        src = _find_source_for_rel(extract_dir, rel)
                        if src is None:
                            continue
                        # Never overwrite the user's editable entry documents.
                        if rel in starter_files(meta["id"]):
                            continue
                        target = staging / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src, target)
                        copied.add(rel)
                    got_any = True
                    break
                except Exception:
                    continue
        elif kind == "files":
            # First try the official bundle URL if reachable.
            official_ok = False
            for url in source.get("urls", []):
                try:
                    data = _download(url, timeout=timeout)
                    extract_dir = staging / "_extract"
                    if extract_dir.exists():
                        shutil.rmtree(extract_dir)
                    extract_dir.mkdir(parents=True, exist_ok=True)
                    _extract_zip_bytes(data, extract_dir)
                    source_urls.append(url)
                    for rel in managed_files:
                        src = _find_source_for_rel(extract_dir, rel)
                        if src and rel not in starter_files(meta["id"]):
                            target = staging / rel
                            target.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src, target)
                            copied.add(rel)
                    official_ok = True
                    break
                except Exception:
                    continue
            if not official_ok:
                for base in source.get("mirror_base", []):
                    got = 0
                    for fname in source.get("mirror_files", []):
                        try:
                            data = _download(base.rstrip("/") + "/" + fname, timeout=timeout)
                            if data[:4] in (b"<!DO", b"<htm", b"<HTM"):
                                continue
                            # Map mirror name to matching managed files.
                            for rel in managed_files:
                                if Path(rel).name.lower() != fname.lower() or rel in starter_files(meta["id"]):
                                    continue
                                target = staging / rel
                                target.parent.mkdir(parents=True, exist_ok=True)
                                target.write_bytes(data)
                                copied.add(rel)
                            got += 1
                        except Exception:
                            continue
                    if got >= 3:
                        source_urls.append(base)
                        got_any = True
                        break
        # Generate .cls/.sty from .ins when the official package ships DTX sources.
        if got_any and source.get("generate_from"):
            ins_name = source["generate_from"]
            ins_src = _find_source_for_rel(staging, ins_name) or _find_source_for_rel(staging / "_extract", ins_name)
            if ins_src is not None:
                gen_dir = staging / "_gen"
                gen_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ins_src, gen_dir / ins_name)
                for aux in ins_src.parent.glob("*.dtx"):
                    shutil.copy2(aux, gen_dir / aux.name)
                _generate_from_ins(gen_dir / ins_name)
                for gen in list(gen_dir.glob("*.cls")) + list(gen_dir.glob("*.sty")):
                    for rel in managed_files:
                        if Path(rel).name.lower() == gen.name.lower() and rel not in starter_files(meta["id"]):
                            target = staging / rel
                            target.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(gen, target)
                            copied.add(rel)
                _cleanup_temp_artifacts(gen_dir)
    # De-duplicate while preserving order so the recorded provenance lists every
    # upstream archive that actually contributed files.
    seen: list[str] = []
    for u in source_urls:
        if u not in seen:
            seen.append(u)
    return sorted(copied), "; ".join(seen)


def sync_project_template(project_root: str | Path, tid: str, timeout: int = NETWORK_TIMEOUT) -> dict:
    """Try to refresh managed template files from the latest official sources.

    The function is network-first with local fallback. It never raises for
    network failures. Existing starter files (main.tex/references.bib) are
    preserved. If anything fails, missing files are still repaired from the
    shipped local package.
    """
    meta = get_template(tid)
    root = Path(project_root)
    if not meta or not root.is_dir():
        return {"ok": False, "online": False, "updated": [], "changed": [], "repaired": [],
                "bundled_supplemented": [], "error": "未知模板或工程不存在", "source": "", "fallback": True}
    # Ensure the project at least has the complete local package first.
    local_repaired = ensure_local_template(root, tid)
    managed = required_files(tid)
    staging = Path(tempfile.mkdtemp(prefix=f"chtholly_tpl_{tid}_"))
    try:
        copied, source_url = _download_sources(meta, staging, root, managed, timeout=timeout)
        updated: list[str] = []
        changed: list[str] = []
        if copied:
            for rel in copied:
                src = staging / rel
                if not src.is_file():
                    continue
                dst = root / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                # Track whether the online copy really differs, while still
                # syncing every managed file byte-for-byte with the upstream.
                try:
                    if not dst.is_file() or dst.read_bytes() != src.read_bytes():
                        changed.append(rel)
                except OSError:
                    changed.append(rel)
                tmp = dst.with_name(dst.name + ".chtholly_tmp")
                shutil.copy2(src, tmp)
                os.replace(tmp, dst)
                updated.append(rel)
        # Ensure still complete after refresh (online archive may not contain ORCID etc.)
        repaired_after = ensure_local_template(root, tid)
        repaired = sorted(set(local_repaired) | set(repaired_after))
        online = bool(copied and source_url)
        if online:
            # Files that the upstream archive does not ship (ORCID helper, some
            # sample/guide assets) stay complete via the bundled package; record
            # them explicitly so the sync state is auditable.
            covered = set(updated)
            starters = set(starter_files(tid))
            bundled_supplemented = sorted(
                r for r in managed if r not in covered and r not in starters and (root / r).is_file()
            )
            state_dir = root / ".chtholly"
            state_dir.mkdir(parents=True, exist_ok=True)
            state = {
                "template": tid,
                "source": source_url,
                "sources": [x for x in str(source_url).split("; ") if x],
                "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "files_updated": updated,
                "files_changed": changed,
                "files_verified": len(updated),
                "bundled_supplemented": bundled_supplemented,
                "local_fallback_files": sorted(set(repaired) | set(bundled_supplemented)),
            }
            (state_dir / "template_sync.json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return {"ok": True, "online": True, "updated": updated, "changed": changed, "repaired": repaired,
                    "bundled_supplemented": bundled_supplemented,
                    "error": "", "source": source_url, "fallback": False}
        return {"ok": bool(not missing_required(root, tid)), "online": False, "updated": [], "changed": [], "repaired": repaired,
                "bundled_supplemented": [], "error": "", "source": "", "fallback": True}
    except Exception as exc:
        repaired_after = ensure_local_template(root, tid)
        repaired = sorted(set(local_repaired) | set(repaired_after))
        return {"ok": bool(not missing_required(root, tid)), "online": False, "updated": [], "changed": [], "repaired": repaired,
                "bundled_supplemented": [], "error": str(exc), "source": "", "fallback": True}
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def template_state(project_root: str | Path) -> dict:
    try:
        p = Path(project_root) / ".chtholly" / "template_sync.json"
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}