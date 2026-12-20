"""Build the ChthollyTeX modern installer wrapper (C# / WinForms).

The wrapper embeds its logo and both license documents as managed resources.
Recompiling without every /res entry silently drops the full license text and
falls back to a two-line placeholder, so this script is the single supported
way to rebuild `_out/wrapper.exe` and verifies the resource list afterwards.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WRAPPER_DIR = ROOT / "installer" / "wrapper"
OUT_DIR = ROOT / "_out"
OUT_FILE = OUT_DIR / "wrapper.exe"
CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
RESOURCES = ("logo.png", "license_zh.rtf", "license_en.rtf")


def main() -> int:
    if not CSC.exists():
        print(f"csc.exe not found: {CSC}")
        return 1
    source = WRAPPER_DIR / "ChthollyInstaller.cs"
    manifest = WRAPPER_DIR / "wrapper.manifest"
    icon = WRAPPER_DIR / "logo.ico"
    for path in (source, manifest, icon):
        if not path.exists():
            print(f"missing wrapper input: {path}")
            return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    args = [
        str(CSC), "/nologo", "/optimize+", "/target:winexe",
        f"/out:{OUT_FILE}",
        f"/win32icon:{icon}",
        f"/win32manifest:{manifest}",
    ]
    for name in RESOURCES:
        path = WRAPPER_DIR / name
        if not path.exists():
            print(f"missing embedded resource: {path}")
            return 1
        args.append(f"/res:{path},{name}")
    args += [
        "/r:System.dll", "/r:System.Drawing.dll", "/r:System.Windows.Forms.dll",
        str(source),
    ]
    built = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if built.returncode != 0:
        print(built.stdout)
        print(built.stderr)
        print(f"CSC_EXIT={built.returncode}")
        return built.returncode

    # Confirm every required resource really landed inside the PE assembly.
    probe = (
        f"$a=[System.Reflection.Assembly]::LoadFile('{OUT_FILE}');"
        "$a.GetManifestResourceNames() -join ','"
    )
    checked = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", probe],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    names = {n.strip() for n in checked.stdout.strip().split(",") if n.strip()}
    missing = [n for n in RESOURCES if n not in names]
    if missing:
        print(f"wrapper resource check failed: missing={missing} found={sorted(names)}")
        return 2
    print(f"WRAPPER_OK size={OUT_FILE.stat().st_size} resources={','.join(RESOURCES)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())