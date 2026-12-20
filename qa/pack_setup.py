"""Assemble the final Setup exe = modern wrapper + NSIS core payload + 24-byte footer."""
import struct
import sys
from pathlib import Path

ROOT = Path(r"D:\minitexlive\_chtholly_work")
WRAPPER = ROOT / "_out" / "wrapper.exe"
CORE = ROOT / "installer" / "ChthollyTeX-Setup-core-v1.4.3.exe"
DIST = ROOT / "_out" / "dist" / "ChthollyTeX"
FINAL = Path(r"D:\minitexlive\ChthollyTeX-Setup-v1.4.3.exe")
MAGIC = b"CTPAY143"


def main():
    if not WRAPPER.exists() or not CORE.exists():
        print("missing wrapper or core")
        return 1
    core_len = CORE.stat().st_size
    dist_total = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
    footer = struct.pack("<QQ8s", core_len, dist_total, MAGIC)
    tmp = FINAL.with_suffix(".exe.tmp")
    with open(tmp, "wb") as out:
        for p in (WRAPPER, CORE):
            with open(p, "rb") as f:
                while True:
                    b = f.read(4 * 1024 * 1024)
                    if not b:
                        break
                    out.write(b)
        out.write(footer)
    tmp.replace(FINAL)
    total = FINAL.stat().st_size
    print(f"SETUP_OK wrapper={WRAPPER.stat().st_size} core={core_len} dist_total={dist_total} final={total}")
    with open(FINAL, "rb") as f:
        f.seek(-24, 2)
        tail = f.read(24)
    l, exp, mag = struct.unpack("<QQ8s", tail)
    print(f"FOOTER len={l} expected={exp} magic={mag!r} match_core={l == core_len} match_dist={exp == dist_total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())