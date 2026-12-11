#!/usr/bin/env python3
"""Build a rig/type profile for every compiled model in custom_models/.

CS2 player models are compiled .vmdl_c resources. Their skeleton is not a
separate file you can inject after compilation: a body model is bound to the
shared ``animation/skeletons/characters/worldmodel.vnmskel`` (or carries its own
compiled skeleton) and references the player animgraph. This script records the
facts that matter for integration:

  * body / first-person arms / shared resource
  * animgraph + physics + mesh markers in the compiled resource
  * whether the model needs a compatibility mount under characters/models
  * material references found in the resource
  * a canonical 74-bone contract to test a source rig against

It does not pretend to re-rig a compiled .vmdl_c. Re-rigging belongs to the
source .vmdl/.dmx/.blend + resourcecompiler pipeline documented in HowToUse.md.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "custom_models"
RIG = ROOT / "rig"
CANON_FILE = RIG / "canonical_skeleton.txt"

CORE_BONES = [
    "root_motion",
    "pelvis",
    "spine_0",
    "spine_1",
    "spine_2",
    "spine_3",
    "neck_0",
    "head_0",
    "clavicle_L",
    "arm_upper_L",
    "arm_lower_L",
    "hand_L",
    "clavicle_R",
    "arm_upper_R",
    "arm_lower_R",
    "hand_R",
    "leg_upper_L",
    "leg_lower_L",
    "ankle_L",
    "leg_upper_R",
    "leg_lower_R",
    "ankle_R",
    "wpnPivot",
    "wpn",
    "attachHand_L",
    "attachHand_R",
    "attachFoot_L",
    "attachFoot_R",
]

MATERIAL_RE = re.compile(
    rb"((?:characters|materials|models)/[A-Za-z0-9_./ -]{1,180}?\.vmat)"
)


def read_canonical() -> list[dict]:
    bones = []
    if not CANON_FILE.exists():
        return bones
    for line in CANON_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            bones.append({"name": parts[0], "parent": parts[1]})
    return bones


def compat_rel(mod_id: int, rel: str) -> str:
    clean = rel
    for prefix in ("Downloadserver/game/csgo/", "Gameserver/game/csgo/"):
        if clean.startswith(prefix):
            clean = clean[len(prefix) :]
            break
    if clean.startswith("characters/"):
        clean = clean[len("characters/") :]
    return f"characters/models/_compat/{mod_id}/{clean}"


def is_outlier(rel: str) -> bool:
    return not rel.startswith("characters/models/")


def type_of(rel: str, size: int) -> str:
    p = rel.lower().replace("\\", "/")
    stem = p.rsplit("/", 1)[-1].removesuffix(".vmdl_c")
    parts = p.split("/")
    if "_conflicts" in parts:
        return "conflict"
    if p.startswith("gameserver/"):
        return "duplicate"
    if (
        "animset" in p
        or "v_bare_arms" in p
        or "v_glove" in p
        or "shared_hand" in p
        or "/shared/arms/" in p
    ):
        return "shared"
    if (
        re.search(r"(^|[/_])arms?([/_.]|$)", stem)
        or re.search(r"(^|[/_])arm([/_.]|$)", stem)
        or "pm_arm" in p
        or "arms_" in stem
        or stem.endswith("_arm")
    ):
        return "arms"
    if "/sleeve/" in p or stem.startswith("sleeve"):
        return "accessory"
    if "info_player_start" in p:
        return "prop"
    return "body"


def rig_status_of(typ: str, data: bytes, size: int) -> str:
    if typ == "arms":
        return "first-person-arms"
    if typ in ("shared", "prop", "accessory", "conflict", "duplicate"):
        return typ
    linked = (
        b"player_ct.vanmgrph" in data
        or b"player_t.vanmgrph" in data
        or b"anim_graph_resource" in data
        or b"worldmodel.vnmskel" in data
        or b"viewmodel.vnmskel" in data
    )
    if linked:
        return "canonical-linked"
    if b"PHYS" in data and size > 100_000:
        return "canonical-probable"
    return "needs-review"


def materials_of(data: bytes) -> list[str]:
    seen: list[str] = []
    for match in MATERIAL_RE.findall(data):
        try:
            ref = match.decode("ascii")
        except UnicodeDecodeError:
            continue
        ref = ref.replace("\\", "/")
        if ref not in seen:
            seen.append(ref)
    return seen


def main() -> int:
    RIG.mkdir(exist_ok=True)
    canonical = read_canonical()
    if not canonical:
        print("warning: rig/canonical_skeleton.txt is missing", file=sys.stderr)

    mods = []
    for mod_json in sorted(DEST.glob("*/mod.json"), key=lambda p: int(p.parent.name.split("_")[0])):
        try:
            mod = json.loads(mod_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        mods.append(mod)

    index: list[dict] = []
    by_type: Counter[str] = Counter()
    by_status: Counter[str] = Counter()
    needs_review: list[dict] = []
    missing: list[str] = []
    seen_paths: dict[str, list[int]] = defaultdict(list)

    for mod in mods:
        folder = ROOT / (mod.get("folder") or "")
        game = folder / "game"
        entries: list[dict] = []
        for rel in (mod.get("inventory") or {}).get("models") or []:
            path = game / rel
            if not path.exists():
                missing.append(f"{mod['id']}: {rel}")
                continue
            data = path.read_bytes()
            size = path.stat().st_size
            typ = type_of(rel, size)
            status = rig_status_of(typ, data, size)
            mrefs = materials_of(data)
            entry = {
                "mod_id": int(mod["id"]),
                "mod_name": mod.get("name"),
                "author": mod.get("author"),
                "rel": rel,
                "file": path.name,
                "size": size,
                "type": typ,
                "rig_status": status,
                "variant": bool(
                    re.search(r"nohitbox|no_hitbox|_fix|_chibi|_ct|_t\b", path.stem, re.I)
                ),
                "outlier": is_outlier(rel),
                "compat_rel": compat_rel(int(mod["id"]), rel) if is_outlier(rel) else None,
                "markers": {
                    "mdat": b"MDAT" in data,
                    "mvtx": b"MVTX" in data,
                    "mbuf": b"MBUF" in data,
                    "phys": b"PHYS" in data,
                    "animgraph": (
                        b"player_ct.vanmgrph" in data
                        or b"player_t.vanmgrph" in data
                        or b"anim_graph_resource" in data
                    ),
                    "worldmodel_skeleton": b"worldmodel.vnmskel" in data,
                    "viewmodel_skeleton": b"viewmodel.vnmskel" in data,
                    "wpn_pivot": b"wpnPivot" in data,
                    "attach_hand_l": b"attachHand_L" in data,
                    "attach_hand_r": b"attachHand_R" in data,
                    "attach_foot_l": b"attachFoot_L" in data,
                    "attach_foot_r": b"attachFoot_R" in data,
                },
                "skeleton_contract": {
                    "skeleton": "animation/skeletons/characters/worldmodel.vnmskel",
                    "core_bones": CORE_BONES,
                    "bone_count": len(canonical),
                },
                "materials": mrefs,
                "notes": [],
            }
            if typ == "body" and status == "needs-review":
                entry["notes"].append(
                    "No animgraph/skeleton marker found in the compiled bytes; "
                    "check this model in ModelDoc or Source2Viewer before shipping."
                )
                needs_review.append(entry)
            if typ == "arms":
                entry["notes"].append(
                    "First-person arms/shared body part; not a standalone player model."
                )
            if typ == "shared":
                entry["notes"].append("Shared animation/material resource, not a player model.")
            entries.append(entry)
            index.append(entry)
            by_type[typ] += 1
            by_status[status] += 1
            seen_paths[rel].append(int(mod["id"]))

        rig_dir = folder / "rig"
        rig_dir.mkdir(exist_ok=True)
        (rig_dir / "rig_profile.json").write_text(
            json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    # Duplicate model paths across mods (the pack keeps both, dist resolves them).
    for rel, ids in seen_paths.items():
        if len(ids) > 1:
            for entry in index:
                if entry["rel"] == rel:
                    entry["duplicate_path"] = True
                    entry["notes"].append(f"Same relative path also shipped by mod(s) {ids}.")

    payload = {
        "category": "Counter-Strike 2 / Server-Side Players",
        "mods": len(mods),
        "models": len(index),
        "by_type": dict(by_type),
        "by_status": dict(by_status),
        "canonical_skeleton": canonical,
        "missing_files": missing,
        "needs_review": [
            {
                "mod_id": e["mod_id"],
                "mod_name": e["mod_name"],
                "rel": e["rel"],
                "size": e["size"],
            }
            for e in needs_review
        ],
        "models_index": index,
    }
    (RIG / "rig_index.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    lines = [
        "# Rig report - CS2 Server-Side Players pack",
        "",
        f"- Mods: **{len(mods)}**",
        f"- Compiled models: **{len(index)}**",
        f"- Canonical bones in contract: **{len(canonical)}**",
        f"- Body models: **{by_type.get('body', 0)}**",
        f"- First-person arms: **{by_type.get('arms', 0)}**",
        f"- Shared resources: **{by_type.get('shared', 0)}**",
        f"- Props / other: **{by_type.get('prop', 0)}**",
        "",
        "## Rig status",
        "",
    ]
    for status, count in by_status.most_common():
        lines.append(f"- `{status}`: **{count}**")
    lines += [
        "",
        "## Body models that need a manual check",
        "",
    ]
    if needs_review:
        lines += [
            "| Mod | Model | Size |",
            "|-----|-------|------|",
        ]
        for e in needs_review:
            lines.append(f"| {e['mod_id']} {e['mod_name']} | `{e['rel']}` | {e['size']} |")
    else:
        lines.append("None. Every body model carries an animgraph/physics marker.")
    lines += [
        "",
        "## Contract",
        "",
        "The canonical skeleton is rooted at `root_motion` with `pelvis` as its child, "
        "then `spine_0..3 -> neck_0 -> head_0`, arms from `clavicle_*`, legs from "
        "`pelvis`, and `wpnPivot -> wpn` for weapon placement. Finger chains and "
        "`attachHand_*`/`attachFoot_*`/`ball_*`/`wpnAimIntent`/`attachWorld` complete "
        "the 74-bone document.",
        "",
        "A `.vmdl_c` is compiled data: this report does not modify it. If a source "
        "model is unrigged, use `tools/blender_cs2_rig.py` with "
        "`rig/canonical_skeleton.json`, then recompile with `resourcecompiler.exe`.",
        "",
    ]
    (RIG / "RIG_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"models={len(index)} mods={len(mods)}")
    print(f"types={dict(by_type)}")
    print(f"status={dict(by_status)}")
    print(f"needs_review={len(needs_review)} missing={len(missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
