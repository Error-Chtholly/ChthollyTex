"""Build the portable zip from the staged dist directory (no userdata included)."""
import os
import sys
import time
import zipfile
from pathlib import Path

root = Path(r"D:\minitexlive\_chtholly_work")
dist = root / "_out" / "dist" / "ChthollyTeX"
out_tmp = Path(r"D:\minitexlive\ChthollyTeX-Portable-v1.4.3.zip.tmp")
out_final = Path(r"D:\minitexlive\ChthollyTeX-Portable-v1.4.3.zip")


def main():
    files = []
    for p in sorted(dist.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(dist)
        if rel.parts[0].lower() == "userdata":
            continue
        files.append((p, rel))
    total = sum(p.stat().st_size for p, _ in files)
    print(f"files={len(files)} bytes={total}", flush=True)
    t0 = time.time()
    with zipfile.ZipFile(out_tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=4, allowZip64=True) as zf:
        done = 0
        for i, (p, rel) in enumerate(files, 1):
            arc = Path("ChthollyTeX") / rel
            zf.write(p, arc.as_posix())
            done += p.stat().st_size
            if i % 5000 == 0:
                print(f"  {i}/{len(files)} files, {done/1e9:.2f} GB, {time.time()-t0:.0f}s", flush=True)
    os.replace(out_tmp, out_final)
    print(f"ZIP_OK size={out_final.stat().st_size} elapsed={time.time()-t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())