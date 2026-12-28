#!/usr/bin/env python3
"""Split chapter-only `.godot/imported/*` payloads out of a Godot 4.8 Web PCK.

Keeps all non-imported metadata, scripts, shaders, core_ch1 assets, and any
unclassified imported payloads in `index.pck`. Moves payloads unambiguously
owned by chapters 2..5 into `ch2.pck`..`ch5.pck` or `late_shared.pck`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

PACK_MAGIC = b"GDPC"
PACK_REL_FILEBASE = 2
ALIGN = 16
LATE_CHAPTERS = ("ch2", "ch3", "ch4", "ch5")


def align_up(value: int, alignment: int = ALIGN) -> int:
    return (value + alignment - 1) & ~(alignment - 1)


def read_pck(path: Path) -> tuple[dict, dict[str, dict]]:
    with path.open("rb") as f:
        header_raw = f.read(40)
        magic, fmt, ver_maj, ver_min, ver_pat, flags, file_base, dir_base = struct.unpack(
            "<4sIIIIIQQ", header_raw
        )
        if magic != PACK_MAGIC:
            raise ValueError(f"{path}: invalid PCK magic {magic!r}")
        if fmt < 3:
            raise ValueError(f"{path}: unsupported PCK format {fmt} (expected >= 3)")
        reserved = f.read(64)
        f.seek(dir_base)
        count = struct.unpack("<I", f.read(4))[0]
        entries: dict[str, dict] = {}
        rel_base = file_base if (flags & PACK_REL_FILEBASE) else 0
        for _ in range(count):
            plen = struct.unpack("<I", f.read(4))[0]
            raw_path = f.read(plen)
            epath = raw_path.rstrip(b"\x00").decode("utf-8")
            ofs, size = struct.unpack("<QQ", f.read(16))
            md5 = f.read(16)
            eflags = struct.unpack("<I", f.read(4))[0]
            entries[epath] = {
                "path": epath,
                "abs_ofs": rel_base + ofs,
                "size": size,
                "md5": md5,
                "flags": eflags,
            }
    meta = {
        "fmt": fmt,
        "ver_maj": ver_maj,
        "ver_min": ver_min,
        "ver_pat": ver_pat,
        "flags": flags,
        "reserved": reserved,
        "rel_base": bool(flags & PACK_REL_FILEBASE),
    }
    return meta, entries


def build_payload_to_source(src_pck: Path, entries: dict[str, dict]) -> dict[str, str]:
    """Map `.godot/imported/...` payload paths to their source `assets/...` path."""
    mapping: dict[str, str] = {}
    ambiguous: set[str] = set()
    ref_re = re.compile(r'path(?:\.[a-z0-9]+)?="(res://\.godot/imported/[^"]+)"')
    with src_pck.open("rb") as f:
        for epath, info in entries.items():
            if not (epath.startswith("assets/") and epath.endswith(".import")):
                continue
            f.seek(info["abs_ofs"])
            text = f.read(info["size"]).decode("utf-8", "replace")
            src_rel = epath[:-7]
            for m in ref_re.findall(text):
                payload = m[6:]  # strip "res://"
                if payload in mapping and mapping[payload] != src_rel:
                    ambiguous.add(payload)
                else:
                    mapping[payload] = src_rel
    for payload in ambiguous:
        mapping.pop(payload, None)
    return mapping


def write_pck(
    dst_path: Path,
    src_pck: Path,
    meta: dict,
    selected: list[dict],
) -> None:
    """Write a Godot 4.8 PCK matching the source header, alignment, and dir format."""
    sorted_entries = sorted(selected, key=lambda e: e["path"].encode("utf-8"))
    header_size = 40 + len(meta["reserved"])  # 104 bytes
    file_base = align_up(header_size, ALIGN)  # 112 bytes
    rel_base = meta["rel_base"]

    dir_records: list[tuple[bytes, int, int, bytes, int]] = []
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with src_pck.open("rb") as src, dst_path.open("wb") as dst:
        # Placeholder header + alignment padding to file_base.
        dst.write(b"\x00" * file_base)
        cursor = 0
        for info in sorted_entries:
            ofs_rel = cursor
            ofs_stored = ofs_rel if rel_base else (file_base + ofs_rel)
            src.seek(info["abs_ofs"])
            remaining = info["size"]
            while remaining > 0:
                chunk = src.read(min(1024 * 1024, remaining))
                if not chunk:
                    raise IOError(f"Unexpected EOF reading {info['path']} from {src_pck}")
                dst.write(chunk)
                remaining -= len(chunk)
            pad = align_up(info["size"], ALIGN) - info["size"]
            if pad:
                dst.write(b"\x00" * pad)
            cursor += info["size"] + pad

            path_bytes = info["path"].encode("utf-8")
            padded_len = (len(path_bytes) + 3) & ~3
            path_padded = path_bytes + b"\x00" * (padded_len - len(path_bytes))
            dir_records.append((path_padded, ofs_stored, info["size"], info["md5"], info["flags"]))

        dir_base = file_base + cursor
        dst.write(struct.pack("<I", len(dir_records)))
        for path_padded, ofs_stored, size, md5, eflags in dir_records:
            dst.write(struct.pack("<I", len(path_padded)))
            dst.write(path_padded)
            dst.write(struct.pack("<QQ", ofs_stored, size))
            dst.write(md5)
            dst.write(struct.pack("<I", eflags))

        dst.seek(0)
        dst.write(
            struct.pack(
                "<4sIIIIIQQ",
                PACK_MAGIC,
                meta["fmt"],
                meta["ver_maj"],
                meta["ver_min"],
                meta["ver_pat"],
                meta["flags"],
                file_base,
                dir_base,
            )
        )
        dst.write(meta["reserved"])


def file_md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def verify_split(
    orig_entries: dict[str, dict],
    written_pcks: list[Path],
) -> None:
    seen: dict[str, tuple[int, bytes, str]] = {}
    for pck in written_pcks:
        _, entries = read_pck(pck)
        with pck.open("rb") as f:
            for epath, info in entries.items():
                if epath in seen:
                    raise AssertionError(
                        f"Duplicate entry {epath} in {pck.name} and {seen[epath][2]}"
                    )
                f.seek(info["abs_ofs"])
                data = f.read(info["size"])
                if len(data) != info["size"]:
                    raise AssertionError(f"Short read for {epath} in {pck.name}")
                actual_md5 = hashlib.md5(data).digest()
                if actual_md5 != info["md5"]:
                    raise AssertionError(
                        f"MD5 mismatch for {epath} in {pck.name}: "
                        f"{actual_md5.hex()} != {info['md5'].hex()}"
                    )
                seen[epath] = (info["size"], info["md5"], pck.name)

    orig_keys = set(orig_entries.keys())
    seen_keys = set(seen.keys())
    if seen_keys != orig_keys:
        missing = sorted(orig_keys - seen_keys)
        extra = sorted(seen_keys - orig_keys)
        raise AssertionError(
            f"Entry mismatch: missing={missing[:10]} ({len(missing)}), extra={extra[:10]} ({len(extra)})"
        )
    for epath, orig in orig_entries.items():
        sz, md5, pname = seen[epath]
        if sz != orig["size"] or md5 != orig["md5"]:
            raise AssertionError(
                f"Metadata mismatch for {epath} in {pname}: "
                f"({sz}, {md5.hex()}) != ({orig['size']}, {orig['md5'].hex()})"
            )


def patch_index_html(html_path: Path, index_pck_size: int, cache_ver: str) -> None:
    html = html_path.read_text(encoding="utf-8")
    updated, count = re.subn(
        r'("fileSizes"\s*:\s*\{[^}]*?"index\.pck"\s*:\s*)\d+',
        rf"\g<1>{index_pck_size}",
        html,
        count=1,
    )
    if count != 1:
        raise ValueError(f"Could not update GODOT_CONFIG.fileSizes['index.pck'] in {html_path}")

    ver_tag = f'<script>window.__RL_CACHE_VER="{cache_ver}";</script>'
    # A cached helper from the previous build can silently retain the old
    # WebGL path. Version it independently of the much larger chapter packs.
    helper = html_path.with_name("webgl-fast-swap.js")
    swap_tag = f'<script src="{helper.name}?v={file_md5(helper)[:12]}"></script>'
    # Idempotently remove any previously injected cache version tag.
    updated = re.sub(
        r'<script>\s*window\.__RL_CACHE_VER\s*=\s*"[^"]*";\s*</script>\s*',
        "",
        updated,
    )
    updated, count = re.subn(
        r'<script src="webgl-fast-swap\.js(?:\?v=[a-f0-9]+)?"></script>',
        ver_tag + swap_tag, updated, count=1,
    )
    if count != 1:
        raise ValueError(f"Could not find {helper.name} in {html_path}")
    html_path.write_text(updated, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Split Godot 4.8 Web PCK by chapter.")
    parser.add_argument("--pck", required=True, help="Input monolithic index.pck path.")
    parser.add_argument("--deps", required=True, help="Path to chapter_deps.json.")
    parser.add_argument("--out", required=True, help="Output directory for split PCKs and packs.json.")
    parser.add_argument("--html", required=True, help="Path to index.html to patch.")
    args = parser.parse_args()

    src_pck = Path(args.pck).resolve()
    deps_path = Path(args.deps).resolve()
    out_dir = Path(args.out).resolve()
    html_path = Path(args.html).resolve()

    if not src_pck.is_file():
        print(f"ERROR: PCK not found: {src_pck}", file=sys.stderr)
        return 1
    if not deps_path.is_file():
        print(f"ERROR: deps JSON not found: {deps_path}", file=sys.stderr)
        return 1
    if not html_path.is_file():
        print(f"ERROR: index.html not found: {html_path}", file=sys.stderr)
        return 1

    deps = json.loads(deps_path.read_text(encoding="utf-8"))
    core_set = set(deps.get("core_ch1", []))
    chapter_sets = {cid: set(deps.get(cid, [])) for cid in LATE_CHAPTERS}

    meta, orig_entries = read_pck(src_pck)
    payload_to_src = build_payload_to_source(src_pck, orig_entries)

    buckets: dict[str, list[dict]] = {
        "index": [],
        "late_shared": [],
        "ch2": [],
        "ch3": [],
        "ch4": [],
        "ch5": [],
    }
    for epath, info in orig_entries.items():
        if not epath.startswith(".godot/imported/"):
            buckets["index"].append(info)
            continue
        src_rel = payload_to_src.get(epath)
        if not src_rel or src_rel in core_set:
            buckets["index"].append(info)
            continue
        owners = [cid for cid in LATE_CHAPTERS if src_rel in chapter_sets[cid]]
        if len(owners) == 0:
            buckets["index"].append(info)
        elif len(owners) == 1:
            buckets[owners[0]].append(info)
        else:
            buckets["late_shared"].append(info)

    out_dir.mkdir(parents=True, exist_ok=True)
    # Write to a temporary index.pck first when splitting in-place.
    same_index = (out_dir / "index.pck").resolve() == src_pck
    index_target = out_dir / "index.pck.tmp" if same_index else out_dir / "index.pck"

    written: list[Path] = []
    write_pck(index_target, src_pck, meta, buckets["index"])
    written.append(index_target)

    manifest: dict[str, dict] = {}
    for key in ("late_shared", "ch2", "ch3", "ch4", "ch5"):
        if not buckets[key]:
            stale = out_dir / f"{key}.pck"
            if stale.is_file():
                stale.unlink()
            continue
        pack_name = f"{key}.pck"
        pack_path = out_dir / pack_name
        write_pck(pack_path, src_pck, meta, buckets[key])
        manifest[key] = {"file": pack_name, "size": pack_path.stat().st_size}
        written.append(pack_path)

    print("Running split PCK integrity self-check ...")
    verify_split(orig_entries, written)
    print(f"Self-check OK: {len(orig_entries)} entries verified across {len(written)} packs.")

    final_index = out_dir / "index.pck"
    if same_index:
        index_target.replace(final_index)
        written[0] = final_index

    packs_json_path = out_dir / "packs.json"
    packs_json_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Compute cache version hash from sizes + MD5 of index.pck, index.wasm (if present), packs.json.
    hasher = hashlib.sha256()
    wasm_path = out_dir / "index.wasm"
    for candidate in (final_index, wasm_path, packs_json_path):
        if candidate.is_file():
            hasher.update(f"{candidate.name}:{candidate.stat().st_size}:{file_md5(candidate)}\n".encode("utf-8"))
    cache_ver = hasher.hexdigest()[:12]
    patch_index_html(html_path, final_index.stat().st_size, cache_ver)

    print(f"Updated {html_path.name} (index.pck={final_index.stat().st_size}, __RL_CACHE_VER={cache_ver}).")
    for p in [final_index] + [out_dir / v["file"] for v in manifest.values()]:
        print(f"  {p.name}: {p.stat().st_size / (1024 * 1024):.2f} MB ({p.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
