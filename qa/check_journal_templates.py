"""Journal / publisher template verification: completeness, online refresh, offline fallback, and compile."""
import json, os, shutil, sys, tempfile, time, traceback
from pathlib import Path
HF = Path(__file__).resolve().parents[1]
tmp_root = Path(tempfile.mkdtemp(prefix="ct_journal_qa_"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["CHTHOLLY_USER_DATA"] = str(tmp_root / "userdata")
os.environ["CHTHOLLY_TINYTEX"] = r"D:\minitexlive\_chtholly_work\_out\dist\ChthollyTeX\TinyTeX"
os.environ["CHTHOLLY_UPDATE_API"] = "http://127.0.0.1:9/none"
os.environ["CHTHOLLY_SELF_TEST"] = "1"
sys.path.insert(0, str(HF / "app")); sys.path.insert(0, str(HF / "pydeps"))
from minitex import journal_templates as jt

FAIL = []
def check(cond, msg):
    if not cond:
        FAIL.append(msg); print("FAIL:", msg, flush=True)

EXPECTED = ["ieee_journal","ieee_conference","elsevier_elsarticle","elsevier_cas_dc","elsevier_cas_sc","nature_sn","mdpi","frontiers","science"]
check(jt.template_ids() == EXPECTED, f"template ids mismatch: {jt.template_ids()}")

def snapshot(p: Path) -> dict:
    return {x.relative_to(p).as_posix(): x.read_bytes() for x in p.rglob("*") if x.is_file()}

online_only = "--offline-only" not in sys.argv
for tid in EXPECTED:
    meta = jt.get_template(tid) or {}
    local = jt.asset_dir(tid)
    req = jt.required_files(tid)
    starters = jt.starter_files(tid)
    check(bool(meta), f"{tid}: missing manifest")
    check("orcidlink.sty" in req, f"{tid}: orcidlink.sty not required")
    check((local / "orcidlink.sty").is_file(), f"{tid}: local orcidlink.sty missing")
    check((local / "main.tex").is_file() and (local / "references.bib").is_file(), f"{tid}: starter files missing")
    for rel in req:
        check((local / rel).is_file(), f"{tid}: local required missing {rel}")
    check(meta.get("verified_at") == "2026-12-20", f"{tid}: verified_at missing")
    check(bool(meta.get("version")), f"{tid}: version metadata missing")
    if tid == "frontiers":
        check(bool(meta.get("orcid")) is True, "frontiers: orcid flag should be true")
    # A. local materialise
    p_new = tmp_root / f"new_{tid}"
    jt.materialize_project(p_new, tid)
    check(not jt.missing_required(p_new, tid), f"{tid}: new project missing {jt.missing_required(p_new, tid)}")
    for s in starters:
        check((p_new / s).is_file(), f"{tid}: starter {s} not materialised")
    # B. online refresh (official/mirror latest) with user edits preserved
    if online_only:
        p_on = tmp_root / f"online_{tid}"
        jt.materialize_project(p_on, tid)
        marker = "% USER EDIT KEEP\n"
        (p_on / "main.tex").write_text(marker + (p_on / "main.tex").read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
        (p_on / "references.bib").write_text("% USER BIB KEEP\n" + (p_on / "references.bib").read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
        t0 = time.time()
        res = jt.sync_project_template(p_on, tid, timeout=18)
        sec = round(time.time() - t0, 1)
        state = jt.template_state(p_on)
        check(res.get("ok") and res.get("online") and not res.get("fallback"), f"{tid}: online sync failed {res}")
        check(not jt.missing_required(p_on, tid), f"{tid}: missing after online sync {jt.missing_required(p_on, tid)}")
        check((p_on / "main.tex").read_text(encoding="utf-8").startswith(marker), f"{tid}: main.tex overwritten online")
        check((p_on / "references.bib").read_text(encoding="utf-8").startswith("% USER BIB KEEP"), f"{tid}: references.bib overwritten online")
        check(bool(state.get("source")) and state.get("template") == tid, f"{tid}: template_sync.json not written {state}")
        ver = int(state.get("files_verified") or 0)
        supp = len(state.get("bundled_supplemented") or [])
        check(ver + supp == len(req) - len(starters), f"{tid}: verified+supplemented {ver}+{supp} != managed {len(req)-len(starters)}")
        check(bool(state.get("bundled_supplemented")) == (ver < len(req) - len(starters)), f"{tid}: bundled_supplemented state mismatch")
        print(f"ONLINE {tid:22s} {sec:5.1f}s verified={ver} supplemental={supp} changed={len(state.get('files_changed') or [])} source={str(state.get('source'))[:70]}", flush=True)
    # C. offline fallback: remove managed required files, force network failure
    p_off = tmp_root / f"offline_{tid}"
    jt.materialize_project(p_off, tid)
    removable = [r for r in req if r not in starters]
    removed = removable[:2]
    for rel in removed:
        (p_off / rel).unlink()
    orig = jt._download
    def _fail(*a, **k):
        raise OSError("simulated offline")
    jt._download = _fail
    try:
        res = jt.sync_project_template(p_off, tid, timeout=3)
    finally:
        jt._download = orig
    check(res.get("ok") and not res.get("online") and res.get("fallback"), f"{tid}: offline fallback result wrong {res}")
    check(not jt.missing_required(p_off, tid), f"{tid}: offline fallback incomplete {jt.missing_required(p_off, tid)}")
    for rel in removed:
        check((p_off / rel).is_file(), f"{tid}: offline fallback did not restore {rel}")
        check(rel in (res.get("repaired") or []), f"{tid}: repaired list missing {rel}: {res.get('repaired')}")
    print(f"OFFLINE {tid:21s} repaired={len(res.get('repaired') or [])} fallback={res.get('fallback')} ok={res.get('ok')}", flush=True)

print(f"JOURNAL_QA_FAILS={len(FAIL)}")
for f in FAIL: print(" -", f)
shutil.rmtree(tmp_root, ignore_errors=True)
sys.exit(1 if FAIL else 0)
