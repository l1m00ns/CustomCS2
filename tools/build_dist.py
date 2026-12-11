#!/usr/bin/env python3
"""Merge every downloaded mod into dist/all/csgo and add _compat mirrors.

The internal model changer scans ``csgo/characters/models`` recursively. Most
downloads already live there. A minority ship under ``models/``, ``nozb1/``,
``characters/wcsnik/`` or an addon wrapper. Moving a compiled .vmdl_c would
break its baked material references, so the original tree is preserved and a
mirror copy is placed under ``characters/models/_compat/<mod_id>/``. The mirror
is what the menu sees; materials still resolve from the original paths.

Files are hardlinked when possible (same NTFS volume), so dist does not double
the 1.5 GB payload. Collisions keep the first copy and store the alternate
outside csgo under dist/data/collisions/.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "custom_models"
DIST = ROOT / "dist" / "all"
CSGO = DIST / "csgo"
COL = ROOT / "dist" / "data" / "collisions"
RIG_INDEX = ROOT / "rig" / "rig_index.json"
COLLISIONS: list[dict] = []
MATERIAL_ALIASES: list[dict] = []


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def link_or_copy(src: Path, dst: Path, rel: str, mod_id: int) -> str:
    if dst.exists():
        if dst.stat().st_size == src.stat().st_size and sha256(dst) == sha256(src):
            return "same"
        alt = COL / str(mod_id) / rel
        alt.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, alt)
        COLLISIONS.append(
            {"rel": rel, "mod_id": mod_id, "size": src.stat().st_size, "alternate": alt.as_posix()}
        )
        return "collision"
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)
        return "link"
    except OSError:
        shutil.copy2(src, dst)
        return "copy"


def skip(rel: str) -> bool:
    p = rel.replace("\\", "/")
    if p.startswith("_conflicts/") or "/_conflicts/" in p:
        return True
    if p.startswith("Gameserver/"):
        return True  # Misc pack ships an identical Gameserver copy
    if p.lower().endswith(("readme.txt", "license.txt", ".url", ".html")):
        return True
    if p.endswith((".part", ".tmp", ".json.tmp")):
        return True
    return False


def main() -> int:
    if not RIG_INDEX.exists():
        raise SystemExit("run tools/rig_profile.py first")
    rig = json.loads(RIG_INDEX.read_text(encoding="utf-8"))
    entries = rig["models_index"]

    CSGO.mkdir(parents=True, exist_ok=True)
    COL.mkdir(parents=True, exist_ok=True)

    previous_collisions: list[dict] = []
    if (DIST / "collisions.json").exists():
        try:
            previous_collisions = json.loads((DIST / "collisions.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous_collisions = []

    counts: Counter[str] = Counter()
    mods = sorted(DEST.glob("*/mod.json"), key=lambda p: int(p.parent.name.split("_")[0]))
    for mod_json in mods:
        mod = json.loads(mod_json.read_text(encoding="utf-8"))
        game = (ROOT / mod["folder"]) / "game"
        if not game.exists():
            continue
        for path in game.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(game).as_posix()
            if skip(rel):
                continue
            counts[link_or_copy(path, CSGO / rel, rel, int(mod["id"]))] += 1

    # Repair common authoring mismatches: a model may reference
    # models/<name>/materials/x.vmat while the archive actually ships
    # materials/x.vmat_c. Link a local match into the referenced path.
    mod_games: dict[int, Path] = {}
    for mod_json in mods:
        mod = json.loads(mod_json.read_text(encoding="utf-8"))
        mod_games[int(mod["id"])] = (ROOT / mod["folder"]) / "game"
    seen_alias_refs: set[str] = set()
    for entry in entries:
        if entry["type"] in ("conflict", "duplicate"):
            continue
        game = mod_games.get(entry["mod_id"])
        if not game or not game.exists():
            continue
        for ref in entry.get("materials", []):
            alias_rel = ref + "_c"
            # If the mod ships the referenced path itself, it is not an alias.
            if (game / alias_rel).exists():
                continue
            parts = Path(ref).parts
            candidate = None
            for start in range(len(parts)):
                suffix = Path(*parts[start:]).with_suffix(".vmat_c")
                probe = game / suffix
                if probe.exists():
                    candidate = probe
                    break
            if candidate is None:
                candidate = next(game.rglob(Path(ref).with_suffix(".vmat_c").name), None)
            if candidate is None:
                continue
            destination = CSGO / alias_rel
            if destination.exists():
                if sha256(destination) != sha256(candidate):
                    continue
            else:
                link_or_copy(candidate, destination, alias_rel, entry["mod_id"])
            if alias_rel not in seen_alias_refs:
                seen_alias_refs.add(alias_rel)
                MATERIAL_ALIASES.append(
                    {
                        "ref": ref,
                        "source": candidate.relative_to(ROOT).as_posix(),
                        "mod_id": entry["mod_id"],
                    }
                )

    # Compatibility mirrors for models outside characters/models. Count the
    # mirrors present in the tree, not only the ones created by this run; the
    # merger must stay idempotent when dist/all already exists.
    missing = 0
    for entry in entries:
        if entry["type"] not in ("body", "arms"):
            continue
        if not entry["outlier"]:
            continue
        src = CSGO / entry["rel"]
        if not src.exists():
            missing += 1
            continue
        dst = CSGO / entry["compat_rel"]
        if dst.exists() and sha256(dst) == sha256(src):
            continue
        link_or_copy(src, dst, entry["compat_rel"], entry["mod_id"])
    mirrors = sum(
        1
        for entry in entries
        if entry["type"] in ("body", "arms")
        and entry["outlier"]
        and entry.get("compat_rel")
        and (CSGO / entry["compat_rel"]).exists()
    )

    # Model index consumed by the internal and by LLM agents.
    model_index = []
    for entry in entries:
        if entry["type"] in ("conflict", "duplicate"):
            continue
        install_path = entry["rel"]
        internal = (
            entry["compat_rel"]
            if entry["outlier"] and entry["type"] in ("body", "arms")
            else entry["rel"]
        )
        if internal.endswith(".vmdl_c"):
            internal = internal[:-2]  # .vmdl_c -> .vmdl
        model_index.append(
            {
                "mod_id": entry["mod_id"],
                "mod_name": entry["mod_name"],
                "author": entry["author"],
                "type": entry["type"],
                "rig_status": entry["rig_status"],
                "install_path": install_path,
                "internal_path": internal,
                "precache_path": internal,
                "file": entry["file"],
                "size": entry["size"],
                "variant": entry.get("variant", False),
                "materials": entry.get("materials", []),
                "notes": entry.get("notes", []),
            }
        )

    (DIST / "MODEL_INDEX.json").write_text(
        json.dumps(
            {
                "generated_by": "tools/build_dist.py",
                "category": "Counter-Strike 2 / Server-Side Players",
                "mods": len(mods),
                "models": len(model_index),
                "counts": dict(counts),
                "mirrors": mirrors,
                "material_aliases": MATERIAL_ALIASES,
                "models_index": model_index,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    body = sum(1 for m in model_index if m["type"] == "body")
    arms = sum(1 for m in model_index if m["type"] == "arms")
    shared = sum(1 for m in model_index if m["type"] == "shared")
    readme = [
        "# Drop-in tree - CS2 Server-Side Players",
        "",
        f"- Mods: **{len(mods)}**",
        f"- Models indexed: **{len(model_index)}**",
        f"- Body models: **{body}**",
        f"- First-person arms: **{arms}**",
        f"- Shared resources: **{shared}**",
        f"- Compatibility mirrors: **{mirrors}**",
        f"- Material path repairs: **{len(MATERIAL_ALIASES)}**",
        f"- File operations: `{dict(counts)}`",
        "",
        "Copy the contents of `csgo/` into the game's `game/csgo/` folder, or point "
        "the model changer's scan root at this tree. `MODEL_INDEX.json` is the "
        "authoritative list: use `internal_path` for SetModel/precache and never "
        "move a `.vmdl_c` without updating its material references.",
        "",
    ]
    (DIST / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")

    # Preserve collisions found on a previous run: an idempotent merge does not
    # recreate them, but they are still part of the shipped tree.
    seen_collisions = {(item["rel"], item["mod_id"]) for item in COLLISIONS}
    for item in previous_collisions:
        key = (item.get("rel"), item.get("mod_id"))
        if key not in seen_collisions:
            COLLISIONS.append(item)
            seen_collisions.add(key)

    collision_md = [
        "# Collisions in the merged tree",
        "",
        "The first mod in numeric order keeps the path in `csgo/`. Every losing "
        "copy is preserved under `dist/data/collisions/<mod_id>/<path>`; for a "
        "model affected by a collision, install that mod's own `game/` tree "
        "instead of the merged tree.",
        "",
        "| Path | Losing mod | Size |",
        "|------|------------|------|",
    ]
    for item in COLLISIONS:
        collision_md.append(f"| `{item['rel']}` | {item['mod_id']} | {item['size']} |")
    if not COLLISIONS:
        collision_md.append("| none | - | - |")
    (DIST / "COLLISIONS.md").write_text("\n".join(collision_md) + "\n", encoding="utf-8")
    (DIST / "collisions.json").write_text(
        json.dumps(COLLISIONS, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    alias_md = [
        "# Material path repairs",
        "",
        "Compiled models sometimes reference a material at a path the archive "
        "does not ship verbatim. A local file with the same trailing path was "
        "linked into the referenced location; the original material is untouched.",
        "",
        "| Reference | Source | Mod |",
        "|-----------|--------|-----|",
    ]
    for item in MATERIAL_ALIASES:
        alias_md.append(f"| `{item['ref']}` | `{item['source']}` | {item['mod_id']} |")
    if not MATERIAL_ALIASES:
        alias_md.append("| none | - | - |")
    (DIST / "MATERIAL_ALIASES.md").write_text("\n".join(alias_md) + "\n", encoding="utf-8")
    (DIST / "material_aliases.json").write_text(
        json.dumps(MATERIAL_ALIASES, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Keep the rig contract next to the drop-in tree.
    rig_out = DIST / "rig"
    rig_out.mkdir(exist_ok=True)
    for name in ("canonical_skeleton.txt", "canonical_skeleton.json", "RIG_REPORT.md"):
        src = ROOT / "rig" / name
        if src.exists():
            shutil.copy2(src, rig_out / name)

    print(f"dist={DIST}")
    print(f"models={len(model_index)} body={body} arms={arms} shared={shared}")
    print(f"mirrors={mirrors} missing={missing} ops={dict(counts)}")
    return 0 if missing == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
