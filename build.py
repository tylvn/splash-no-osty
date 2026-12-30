#!/usr/bin/env python3
"""Build and install SplashNoOsty.

Usage:
    python build.py                      # build + install into the game's mods folder
    python build.py --no-install         # build only
    python build.py --out <directory>    # copy DLL + JSON into a staging directory
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

MOD_ID = "SplashNoOsty"
ROOT = Path(__file__).resolve().parent
GAME_DIR = Path(os.environ.get(
    "STS2_GAME_DIR",
    r"C:\Program Files (x86)\Steam\steamapps\common\Slay the Spire 2",
))
DATA_DIR = GAME_DIR / "data_sts2_windows_x86_64"
TOOL_CANDIDATES = [
    Path(r"C:\Users\xlium\WorkBuddy AI\2026-12-30-21-00-41\.tools"),
    ROOT / ".tools",
]


def find_dotnet() -> Path:
    for candidate in (os.environ.get("DOTNET_HOST_PATH"), r"C:\Program Files\dotnet\dotnet.exe", shutil.which("dotnet")):
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    raise FileNotFoundError("The .NET runtime ('dotnet') was not found.")


def find_toolchain() -> tuple[Path, Path]:
    for base in TOOL_CANDIDATES:
        csc = base / "roslyn" / "pkg" / "tasks" / "netcore" / "bincore" / "csc.dll"
        refs = base / "ref" / "pkg" / "ref" / "net10.0"
        if csc.is_file() and refs.is_dir() and any(refs.glob("*.dll")):
            return csc, refs
    raise FileNotFoundError("Cached Roslyn compiler / .NET 10 reference assemblies not found.")


def build_dll(dotnet: Path, compiler: Path, ref_dir: Path) -> Path:
    out_dir = ROOT / "bin" / "Release" / "net10.0"
    out_dir.mkdir(parents=True, exist_ok=True)
    dll = out_dir / f"{MOD_ID}.dll"
    cmd = [
        str(dotnet), str(compiler),
        "-nologo", "-target:library", "-nostdlib+", "-noconfig",
        "-nullable:enable", "-langversion:latest", "-optimize+", "-deterministic+", "-nowarn:1701",
        f"-out:{dll}",
    ]
    cmd.extend(f"-r:{p}" for p in sorted(ref_dir.glob("*.dll")))
    for name in ("sts2.dll", "0Harmony.dll", "GodotSharp.dll"):
        cmd.append(f"-r:{DATA_DIR / name}")
    cmd.append(str(ROOT / "Plugin.cs"))

    print(f"+ compiling {dll.name}", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.stdout.strip():
        print(result.stdout.strip(), flush=True)
    if result.stderr.strip():
        print(result.stderr.strip(), file=sys.stderr, flush=True)
    if result.returncode != 0:
        raise RuntimeError(f"Compiler failed with exit code {result.returncode}")
    return dll


def stage(dll: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dll, target / f"{MOD_ID}.dll")
    shutil.copy2(ROOT / f"{MOD_ID}.json", target / f"{MOD_ID}.json")
    print(f"+ staged to {target}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-install", action="store_true")
    parser.add_argument("--out", type=Path, help="copy built mod files to this directory")
    args = parser.parse_args()
    try:
        compiler, ref_dir = find_toolchain()
        dll = build_dll(find_dotnet(), compiler, ref_dir)
        if args.out:
            stage(dll, args.out)
        elif not args.no_install:
            stage(dll, GAME_DIR / "mods" / MOD_ID)
    except (FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as ex:
        print(f"Build failed: {ex}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
