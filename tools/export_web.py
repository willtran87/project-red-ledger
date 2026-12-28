#!/usr/bin/env python3
"""Build a WebGL 2 / single-threaded Godot 4.8 web export of Red Ledger HD.

By default, stages the project in a temporary directory so desktop `.import`
settings and `project.godot` remain untouched in the git working tree.
Use `--in-place` on ephemeral CI runners to avoid copying assets twice.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKIP_DIRS = {".git", ".godot", "art", "build", "dist", "shots"}
REQUIRED_OUTPUTS = ("index.html", "index.js", "index.wasm", "index.pck", "packs.json", "webgl-fast-swap.js")
MIB = 1024 * 1024
STARTUP_LIMIT = 160 * MIB
TOTAL_LIMIT = 210 * MIB


def copy_project(src: Path, dst: Path) -> None:
    def ignore(directory: str, names: list[str]) -> set[str]:
        rel = Path(directory).resolve().relative_to(src.resolve())
        ignored: set[str] = set()
        if rel == Path("."):
            for name in names:
                if name in SKIP_DIRS:
                    ignored.add(name)
        else:
            for name in names:
                if name == "__pycache__":
                    ignored.add(name)
        return ignored

    print(f"Staging project into {dst} ...")
    shutil.copytree(src, dst, ignore=ignore, dirs_exist_ok=True)


def patch_web_imports(work: Path) -> int:
    tex_dir = work / "assets" / "tex"
    patched = 0
    if tex_dir.is_dir():
        for imp in sorted(tex_dir.rglob("*.import")):
            text = imp.read_text(encoding="utf-8")
            updated = re.sub(
                r"^process/size_limit=0$",
                "process/size_limit=1024",
                text,
                flags=re.MULTILINE,
            )
            updated = re.sub(
                r"^compress/high_quality=true$",
                "compress/high_quality=false",
                updated,
                flags=re.MULTILINE,
            )
            if updated != text:
                imp.write_text(updated, encoding="utf-8")
                patched += 1

    icon_imp = work / "icon.svg.import"
    if icon_imp.is_file():
        itext = icon_imp.read_text(encoding="utf-8")
        iupdated = re.sub(
            r"^compress/high_quality=true$",
            "compress/high_quality=false",
            itext,
            flags=re.MULTILINE,
        )
        if iupdated != itext:
            icon_imp.write_text(iupdated, encoding="utf-8")
            patched += 1

    proj = work / "project.godot"
    ptext = proj.read_text(encoding="utf-8")
    pupdated = re.sub(
        r"^textures/vram_compression/import_etc2_astc=true$",
        "textures/vram_compression/import_etc2_astc=false",
        ptext,
        flags=re.MULTILINE,
    )
    if pupdated != ptext:
        proj.write_text(pupdated, encoding="utf-8")
        print("Disabled import_etc2_astc for Web build.")

    models_dir = work / "assets" / "models"
    models_patched = 0
    if models_dir.is_dir():
        for imp in sorted(models_dir.rglob("*.glb.import")):
            text = imp.read_text(encoding="utf-8")
            updated = re.sub(
                r"^meshes/generate_lods=true$",
                "meshes/generate_lods=false",
                text,
                flags=re.MULTILINE,
            )
            if updated != text:
                imp.write_text(updated, encoding="utf-8")
                models_patched += 1

    stale_imported = work / ".godot" / "imported"
    if stale_imported.exists():
        shutil.rmtree(stale_imported)

    print(f"Patched {patched} texture .import files (size_limit=1024, S3TC/BC3).")
    print(f"Patched {models_patched} model .glb.import files (generate_lods=false, kept create_shadow_meshes).")
    return patched


def run_step(cmd: list[str], label: str, *, success_marker: str = "") -> None:
    print(f"\n=== {label} ===")
    print(" ".join(cmd), flush=True)
    if success_marker:
        # Godot can exit successfully at --quit-after without finishing the audit.
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace", timeout=300)
        print(res.stdout, end="")
        if success_marker not in res.stdout.splitlines() or "SCRIPT ERROR:" in res.stdout:
            raise RuntimeError(f"{label} did not complete cleanly")
    else:
        res = subprocess.run(cmd)
    if res.returncode != 0:
        raise RuntimeError(f"{label} failed with exit code {res.returncode}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Red Ledger HD for Web.")
    parser.add_argument("--godot", required=True, help="Path to Godot 4.8 executable.")
    parser.add_argument("--out", default="dist", help="Output directory (default: dist).")
    parser.add_argument(
        "--audit",
        action="store_true",
        help="Check Compatibility scene budgets and Web export sizes.",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Modify the current repo directory directly (for ephemeral CI runners).",
    )
    args = parser.parse_args()

    repo = Path.cwd().resolve()
    godot = str(Path(args.godot).resolve())
    out_dir = Path(args.out).resolve()

    if not Path(godot).is_file():
        print(f"ERROR: Godot executable not found: {godot}", file=sys.stderr)
        return 1
    if not (repo / "project.godot").is_file():
        print(f"ERROR: project.godot not found in {repo}", file=sys.stderr)
        return 1

    def build_in(work: Path) -> None:
        patch_web_imports(work)
        run_step(
            [godot, "--headless", "--path", str(work), "--import"],
            "Godot import (Web texture settings)",
        )
        run_step(
            [godot, "--headless", "--path", str(work), "res://test/check.tscn"],
            "Script & shader check",
        )
        if args.audit:
            run_step(
                [godot, "--headless", "--rendering-method", "gl_compatibility", "--path", str(work), "--quit-after", "3600", "res://test/perf_audit.tscn", "--", "assert"],
                "Performance & regression audit (gl_compatibility)",
                success_marker="PERF_AUDIT OK (0 failures)",
            )
        out_dir.mkdir(parents=True, exist_ok=True)
        index_html = out_dir / "index.html"
        run_step(
            [godot, "--headless", "--path", str(work), "--export-release", "Web", str(index_html)],
            "Godot Web export",
        )
        stale_sw = out_dir / "coi-serviceworker.js"
        if stale_sw.is_file():
            stale_sw.unlink()
            print(f"Removed stale {stale_sw.name} from {out_dir}")
        for helper_name in ("webgl-fast-swap.js",):
            helper_src = repo / "tools" / helper_name
            if helper_src.is_file():
                shutil.copy2(helper_src, out_dir / helper_name)
                print(f"Copied {helper_src.name} to {out_dir}")
        deps_json = work / ".godot" / "chapter_deps.json"
        run_step(
            [
                godot,
                "--headless",
                "--path",
                str(work),
                "--script",
                "res://tools/chapter_deps.gd",
                "--",
                f"out={deps_json}",
            ],
            "Chapter asset dependency scan",
        )
        run_step(
            [
                sys.executable,
                str(repo / "tools" / "split_pck.py"),
                "--pck",
                str(out_dir / "index.pck"),
                "--deps",
                str(deps_json),
                "--out",
                str(out_dir),
                "--html",
                str(index_html),
            ],
            "Split PCK by chapter & patch index.html",
        )

    if args.in_place:
        build_in(repo)
    else:
        with tempfile.TemporaryDirectory(prefix="red-ledger-web-") as tmp:
            work = Path(tmp) / "project"
            copy_project(repo, work)
            build_in(work)

    print(f"\n=== Output summary ({out_dir}) ===")
    missing: list[str] = []
    startup_bytes = 0
    for name in REQUIRED_OUTPUTS:
        path = out_dir / name
        if not path.is_file():
            missing.append(name)
            print(f"  MISSING: {name}")
        else:
            sz = path.stat().st_size
            startup_bytes += sz
            print(f"  {name}: {sz / MIB:.2f} MiB")

    # Split chapter packs are loaded later.
    for split_name in ("late_shared.pck", "ch2.pck", "ch3.pck", "ch4.pck", "ch5.pck"):
        split_path = out_dir / split_name
        if split_path.is_file():
            sz = split_path.stat().st_size
            print(f"  {split_name}: {sz / MIB:.2f} MiB")

    # Count everything that Pages will upload, including nested assets.
    total_bytes = sum(p.stat().st_size for p in out_dir.rglob("*") if p.is_file())
    print(f"  Startup (required files): {startup_bytes / MIB:.2f} MiB")
    print(f"  Total ({out_dir.name}): {total_bytes / MIB:.2f} MiB")

    if missing:
        print(f"ERROR: Missing expected web export files: {', '.join(missing)}", file=sys.stderr)
        return 1
    if args.audit:
        for label, size, limit in (("startup", startup_bytes, STARTUP_LIMIT), ("total", total_bytes, TOTAL_LIMIT)):
            if size > limit:
                print(f"ERROR: Web {label} {size / MIB:.2f} MiB exceeds {limit // MIB} MiB", file=sys.stderr)
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
