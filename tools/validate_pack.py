#!/usr/bin/env python3
"""Validate dist/all: model files, internal paths, mesh blocks, materials.

Exit code is 1 only when a model file or its compat mirror is missing. Missing
material references are reported separately because a model may legitimately
reference a base-game material that is not part of this pack.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "all"
CSGO = DIST / "csgo"
INDEX = DIST / "MODEL_INDEX.json"

MATERIAL_RE = re.compile(
    rb"((?:characters|materials|models)/[A-Za-z0-9_./ -]{1,180}?\.vmat)"
)


def main() -> int:
    if not INDEX.exists():
        raise SystemExit("run tools/build_dist.py first")
    payload = json.loads(INDEX.read_text(encoding="utf-8"))
    entries = payload["models_index"]

    # Case-insensitive file lookup for Source's case-insensitive paths.
    file_map: dict[str, Path] = {}
    for path in CSGO.rglob("*"):
        if path.is_file():
            file_map[path.relative_to(CSGO).as_posix().lower()] = path

    status: Counter[str] = Counter()
    missing_models: list[str] = []
    missing_mirrors: list[str] = []
    missing_materials: list[dict] = []
    no_mesh: list[str] = []
    needs_review: list[str] = []

    for entry in entries:
        rel = entry["install_path"]
        path = CSGO / rel
        if not path.exists():
            missing_models.append(rel)
            continue
        if entry["type"] in ("body", "arms"):
            mirror = CSGO / (entry["internal_path"].removesuffix(".vmdl") + ".vmdl_c")
            if not mirror.exists():
                missing_mirrors.append(entry["internal_path"])
        data = path.read_bytes()
        if b"MDAT" not in data or (b"MVTX" not in data and b"MBUF" not in data):
            no_mesh.append(rel)
        if entry["type"] == "body" and entry["rig_status"] == "needs-review":
            needs_review.append(rel)
        for ref in entry.get("materials", []):
            compiled = (ref + "_c").lower()
            if compiled not in file_map and ref.lower() not in file_map:
                missing_materials.append({"model": rel, "material": ref})
        status[entry["type"]] += 1

    report = [
        "# Validation - dist/all",
        "",
        f"- Indexed models: **{len(entries)}**",
        f"- Body: **{status.get('body', 0)}**",
        f"- First-person arms: **{status.get('arms', 0)}**",
        f"- Shared: **{status.get('shared', 0)}**",
        f"- Missing model files: **{len(missing_models)}**",
        f"- Missing compat mirrors: **{len(missing_mirrors)}**",
        f"- Models without MDAT/MVTX: **{len(no_mesh)}**",
        f"- Missing material refs: **{len(missing_materials)}**",
        f"- Body models marked needs-review: **{len(needs_review)}**",
        "",
    ]
    if missing_models:
        report += ["## Missing model files", ""] + [f"- `{x}`" for x in missing_models] + [""]
    if missing_mirrors:
        report += ["## Missing compat mirrors", ""] + [f"- `{x}`" for x in missing_mirrors] + [""]
    if no_mesh:
        report += ["## No mesh block", ""] + [f"- `{x}`" for x in no_mesh] + [""]
    if needs_review:
        report += ["## Needs review", ""] + [f"- `{x}`" for x in needs_review] + [""]
    if missing_materials:
        report += ["## Material references not found in the pack", ""]
        report += [
            f"- `{x['model']}` -> `{x['material']}`" for x in missing_materials[:200]
        ]
        if len(missing_materials) > 200:
            report.append(f"- ... and {len(missing_materials) - 200} more")
        report.append("")

    (DIST / "VALIDATION.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    (DIST / "validation.json").write_text(
        json.dumps(
            {
                "models": len(entries),
                "types": dict(status),
                "missing_models": missing_models,
                "missing_mirrors": missing_mirrors,
                "no_mesh": no_mesh,
                "needs_review": needs_review,
                "missing_materials": missing_materials,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(f"models={len(entries)} types={dict(status)}")
    print(
        f"missing_models={len(missing_models)} missing_mirrors={len(missing_mirrors)} "
        f"no_mesh={len(no_mesh)} missing_materials={len(missing_materials)} "
        f"needs_review={len(needs_review)}"
    )
    return 1 if (missing_models or missing_mirrors) else 0


if __name__ == "__main__":
    raise SystemExit(main())
