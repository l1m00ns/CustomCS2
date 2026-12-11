#!/usr/bin/env python3
"""Check that material refs missing from the pack exist in the installed CS2 VPK.

Usage:
    python tools/check_basegame.py --csgo "E:/SteamLibrary/steamapps/common/Counter-Strike Global Offensive/game/csgo"
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "tools" / "source2viewer" / "Source2Viewer-CLI.exe"
VALIDATION = ROOT / "dist" / "all" / "validation.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--csgo",
        default=os.environ.get("CS2_DIR", ""),
        help="Path to the game/csgo folder containing pak01_dir.vpk",
    )
    args = parser.parse_args()
    if not args.csgo:
        raise SystemExit("pass --csgo or set CS2_DIR")
    csgo = Path(args.csgo)
    if not (csgo / "pak01_dir.vpk").exists():
        raise SystemExit(f"missing {csgo / 'pak01_dir.vpk'}")
    if not CLI.exists():
        raise SystemExit(f"missing {CLI}")

    # The global dev materials live in game/core/pak01, not game/csgo/pak01.
    # Avoid a recursive glob through game/csgo (it contains links to VPK roots).
    roots = [csgo, csgo.parent / "core", csgo.parent / "csgo_lv"]
    vpks: list[Path] = []
    for root in roots:
        if root.exists():
            vpks += sorted(root.glob("*_dir.vpk"))
    addons = csgo.parent / "csgo_community_addons"
    if addons.exists():
        vpks += sorted(addons.glob("*/*_dir.vpk"))
    vpks = [csgo / "pak01_dir.vpk"] + [v for v in vpks if v != csgo / "pak01_dir.vpk"]

    missing = json.loads(VALIDATION.read_text(encoding="utf-8"))["missing_materials"]
    refs = sorted({item["material"] for item in missing})
    found: list[str] = []
    found_where: dict[str, str] = {}
    not_found: list[str] = []
    for ref in refs:
        compiled = ref + "_c"
        ok = False
        for vpk in vpks:
            proc = subprocess.run(
                [str(CLI), "-i", str(vpk), "--vpk_filepath", compiled, "-l"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if re.search(re.escape(compiled) + r"\s+CRC:", proc.stdout, re.I):
                ok = True
                found_where[ref] = vpk.relative_to(csgo.parent).as_posix()
                break
        (found if ok else not_found).append(ref)
        print(f"{'OK ' if ok else 'MISS'} {ref}", flush=True)

    md = [
        "# Base-game material check",
        "",
        f"- References missing from the pack: **{len(refs)}**",
        f"- Found in the installed CS2 VPK: **{len(found)}**",
        f"- Not found in the installed CS2 VPK: **{len(not_found)}**",
        "",
    ]
    if found:
        md += ["## Found in base game", ""]
        md += [f"- `{x}` — `{found_where.get(x, '?')}`" for x in found]
        md += [""]
    if not_found:
        md += ["## Not found", ""] + [f"- `{x}`" for x in not_found] + [""]
    (ROOT / "dist" / "all" / "BASE_GAME_MATERIALS.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8"
    )
    (ROOT / "dist" / "all" / "base_game_materials.json").write_text(
        json.dumps(
            {"found": found, "found_where": found_where, "not_found": not_found},
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"found={len(found)} not_found={len(not_found)}")
    return 0 if not not_found else 1


if __name__ == "__main__":
    raise SystemExit(main())
