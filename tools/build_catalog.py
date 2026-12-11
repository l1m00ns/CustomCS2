#!/usr/bin/env python3
"""Build the exhaustive root catalog.json.

The catalog is intentionally explicit: every mod, every source model, every
indexed model, every compiled model in the release tree, every release file,
and every source archive is represented with a stable path.

Usage:
    python tools/build_catalog.py
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "custom_models" / "catalog.json"
RIG_INDEX = ROOT / "rig" / "rig_index.json"
MODEL_INDEX = ROOT / "dist" / "all" / "MODEL_INDEX.json"
VALIDATION = ROOT / "dist" / "all" / "validation.json"
RELEASE_ROOT = ROOT / "dist" / "all" / "csgo"
OUT = ROOT / "catalog.json"

RELEASE = {
    "tag": "v1.0.0",
    "url": "https://github.com/l1m00ns/CustomCS2/releases/tag/v1.0.0",
    "asset_name": "CustomCS2-v1.0.0.7z",
    "asset_url": "https://github.com/l1m00ns/CustomCS2/releases/download/v1.0.0/CustomCS2-v1.0.0.7z",
    "asset_size_bytes": 729704376,
    "asset_sha256": "a5adda7218f275951f9de6c894bb0fc4a4f435014218db7e1dfc7e636107c090",
    "uncompressed_size_bytes": 1572605227,
    "published_at_utc": "2026-12-11T19:50:19Z",
}

KIND_BY_SUFFIX = {
    ".vmdl_c": "compiled_model",
    ".vmat_c": "compiled_material",
    ".vtex_c": "compiled_texture",
    ".vanmgrph_c": "compiled_animgraph",
    ".vpcf_c": "compiled_particle",
    ".jpg": "image",
    ".jpeg": "image",
    ".png": "image",
    ".mp4": "video",
    ".txt": "text",
    ".ini": "config",
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def posix(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def iso_utc(timestamp: int | float | None) -> str | None:
    if not timestamp:
        return None
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def main() -> int:
    catalog = read_json(CATALOG)
    rig = read_json(RIG_INDEX)
    index = read_json(MODEL_INDEX)
    validation = read_json(VALIDATION)

    mods = sorted(catalog["mods"], key=lambda item: item["id"])
    mod_by_id = {item["id"]: item for item in mods}
    mod_folder = {item["id"]: item["folder"] for item in mods}

    source_models = sorted(rig["models_index"], key=lambda item: (item["mod_id"], item["rel"].lower()))
    internal_models = sorted(index["models_index"], key=lambda item: (item["mod_id"], item["install_path"].lower()))

    # ------------------------------------------------------------------
    # Release tree inventory
    # ------------------------------------------------------------------
    release_files: list[dict] = []
    release_models: list[dict] = []
    release_by_path: dict[str, dict] = {}
    for path in sorted(RELEASE_ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(RELEASE_ROOT).as_posix()
        entry = {
            "path": rel,
            "file_name": path.name,
            "extension": path.suffix.lower(),
            "kind": KIND_BY_SUFFIX.get(path.suffix.lower(), "other"),
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        release_files.append(entry)
        release_by_path[rel] = entry
        if path.suffix.lower() == ".vmdl_c":
            release_models.append(
                {
                    "path": rel,
                    "file_name": path.name,
                    "model_name": path.stem,
                    "size_bytes": entry["size_bytes"],
                    "sha256": entry["sha256"],
                }
            )

    # ------------------------------------------------------------------
    # Path -> mod mapping (source paths, install paths, compat paths)
    # ------------------------------------------------------------------
    path_to_mod: dict[str, int] = {}
    for model in source_models:
        path_to_mod[model["rel"]] = model["mod_id"]
        if model.get("compat_rel"):
            path_to_mod[model["compat_rel"]] = model["mod_id"]
    for model in internal_models:
        path_to_mod[model["install_path"]] = model["mod_id"]
        path_to_mod[model["internal_path"]] = model["mod_id"]

    for rel in release_by_path:
        if rel.startswith("characters/models/_compat/"):
            parts = rel.split("/")
            if len(parts) > 3 and parts[3].isdigit():
                path_to_mod[rel] = int(parts[3])
        elif rel.startswith("custom_models/"):
            parts = rel.split("/")
            if len(parts) > 1 and parts[1].isdigit():
                path_to_mod[rel] = int(parts[1])

    # ------------------------------------------------------------------
    # Indexed models
    # ------------------------------------------------------------------
    internal_by_install: dict[str, dict] = {m["install_path"]: m for m in internal_models}
    internal_by_internal: dict[str, dict] = {}
    for item in internal_models:
        internal_by_internal[item["internal_path"]] = item
        internal_by_internal[item["internal_path"] + "_c"] = item
    internal_entries: list[dict] = []
    for position, model in enumerate(internal_models, start=1):
        internal_entries.append(
            {
                "catalog_position": position,
                "mod_id": model["mod_id"],
                "mod_name": model["mod_name"],
                "author_name": model["author"],
                "model_type": model["type"],
                "rig_status": model["rig_status"],
                "install_path": model["install_path"],
                "internal_path": model["internal_path"],
                "precache_path": model["precache_path"],
                "release_install_path": f"dist/all/csgo/{model['install_path']}",
                "release_compat_path": (
                    f"dist/all/csgo/{model['internal_path']}_c"
                    if model["internal_path"].startswith("characters/models/_compat/")
                    else None
                ),
                "file_name": model["file"],
                "size_bytes": model["size"],
                "variant": bool(model.get("variant")),
                "materials": model.get("materials", []),
                "notes": model.get("notes", []),
            }
        )

    # ------------------------------------------------------------------
    # Source models (362 compiled files in custom_models)
    # ------------------------------------------------------------------
    source_by_rel: dict[str, list[dict]] = defaultdict(list)
    source_by_compat: dict[str, dict] = {}
    source_entries: list[dict] = []
    for model in source_models:
        folder = mod_folder[model["mod_id"]]
        source_game_path = ROOT / folder / "game" / model["rel"]
        compat_game_path = ROOT / folder / "game" / model["compat_rel"] if model.get("compat_rel") else None
        internal = internal_by_install.get(model["rel"])
        mirror = internal_by_internal.get(model["compat_rel"]) if model.get("compat_rel") else None
        entry = {
            "mod_id": model["mod_id"],
            "mod_name": model["mod_name"],
            "author_name": model["author"],
            "source_model_path": model["rel"],
            "source_game_path": posix(source_game_path),
            "file_name": model["file"],
            "model_name": Path(model["file"]).stem,
            "model_type": model["type"],
            "rig_status": model["rig_status"],
            "variant": bool(model.get("variant")),
            "outlier": bool(model.get("outlier")),
            "compatibility_path": model.get("compat_rel"),
            "compatibility_game_path": posix(compat_game_path) if compat_game_path else None,
            "size_bytes": model.get("size"),
            "sha256": sha256_file(source_game_path),
            "materials": model.get("materials", []),
            "notes": model.get("notes", []),
            "indexed_internal_model": bool(internal or mirror),
            "internal_install_path": internal["install_path"] if internal else None,
            "internal_path": internal["internal_path"] if internal else None,
            "precache_path": internal["precache_path"] if internal else None,
            "release_model_paths": [],
        }
        source_entries.append(entry)
        source_by_rel[model["rel"]].append(entry)
        if model.get("compat_rel"):
            source_by_compat[model["compat_rel"]] = entry

    # ------------------------------------------------------------------
    # Release models (376 .vmdl_c files in dist/all/csgo)
    # ------------------------------------------------------------------
    install_paths = {m["install_path"] for m in internal_models}
    internal_paths = {m["internal_path"] for m in internal_models}
    release_model_entries: list[dict] = []
    for model in release_models:
        rel = model["path"]
        internal = internal_by_install.get(rel) or internal_by_internal.get(rel)
        source = source_by_compat.get(rel) or source_by_rel.get(rel, [None])[0]
        if internal and internal["install_path"] == rel:
            role = "indexed_install_source"
        elif internal and (
            internal["internal_path"] == rel or internal["internal_path"] + "_c" == rel
        ):
            role = "indexed_compat_mirror"
        elif source is not None:
            role = "unindexed_source_copy"
        else:
            role = "extra_release_copy"
        entry = {
            "path": rel,
            "file_name": model["file_name"],
            "model_name": model["model_name"],
            "size_bytes": model["size_bytes"],
            "sha256": model["sha256"],
            "mod_id": path_to_mod.get(rel),
            "model_type": (internal or source or {}).get("type")
            or (internal or source or {}).get("model_type"),
            "rig_status": (internal or source or {}).get("rig_status"),
            "role": role,
            "indexed": bool(internal),
            "internal_install_path": internal["install_path"] if internal else None,
            "internal_path": internal["internal_path"] if internal else None,
            "precache_path": internal["precache_path"] if internal else None,
            "source_model_path": source["source_model_path"] if source else None,
        }
        release_model_entries.append(entry)


    for source_entry in source_entries:
        for rel in (source_entry["source_model_path"], source_entry["compatibility_path"]):
            if rel and rel in release_by_path and rel not in source_entry["release_model_paths"]:
                source_entry["release_model_paths"].append(rel)

    # ------------------------------------------------------------------
    # Source archives
    # ------------------------------------------------------------------
    source_archives: list[dict] = []
    archives_by_mod: dict[int, list[dict]] = defaultdict(list)
    for mod in mods:
        folder = mod["folder"]
        for archive in mod.get("source_files", []):
            path = ROOT / folder / "source" / archive["name"]
            entry = {
                "mod_id": mod["id"],
                "mod_name": mod["name"],
                "path": posix(path),
                "file_name": archive["name"],
                "size_bytes": archive.get("bytes"),
                "sha256": archive.get("sha256"),
                "download_url": archive.get("url"),
            }
            source_archives.append(entry)
            archives_by_mod[mod["id"]].append(entry)

    # ------------------------------------------------------------------
    # Mods with model references
    # ------------------------------------------------------------------
    source_by_mod: dict[int, list[dict]] = defaultdict(list)
    for model in source_entries:
        source_by_mod[model["mod_id"]].append(model)
    internal_by_mod: dict[int, list[dict]] = defaultdict(list)
    for model in internal_entries:
        internal_by_mod[model["mod_id"]].append(model)
    release_by_mod: dict[int, list[str]] = defaultdict(list)
    for model in release_model_entries:
        if model["mod_id"] is not None:
            release_by_mod[model["mod_id"]].append(model["path"])

    mod_entries: list[dict] = []
    for mod in mods:
        mod_id = mod["id"]
        folder = mod["folder"]
        mod_entries.append(
            {
                "mod_id": mod_id,
                "mod_slug": mod["slug"],
                "mod_name": mod["name"],
                "author_name": mod["author"],
                "author_url": mod.get("author_url"),
                "gamebanana": {
                    "profile_url": mod.get("profile_url"),
                    "category": mod.get("category"),
                    "game": mod.get("game"),
                    "version": mod.get("version"),
                    "description": mod.get("description"),
                    "downloads": mod.get("downloads"),
                    "likes": mod.get("likes"),
                    "views": mod.get("views"),
                    "date_added_unix": mod.get("date_added"),
                    "date_added_utc": iso_utc(mod.get("date_added")),
                    "date_modified_unix": mod.get("date_modified"),
                    "date_modified_utc": iso_utc(mod.get("date_modified")),
                    "withheld": bool(mod.get("withheld")),
                    "trashed": bool(mod.get("trashed")),
                    "private": bool(mod.get("private")),
                    "status": mod.get("status"),
                },
                "paths": {
                    "mod_folder": folder,
                    "mod_metadata": f"{folder}/mod.json",
                    "source_game_tree": f"{folder}/game",
                    "rig_profile": f"{folder}/rig/rig_profile.json",
                    "source_archive_folder": f"{folder}/source",
                },
                "counts": {
                    "source_models": len(source_by_mod[mod_id]),
                    "indexed_models": len(internal_by_mod[mod_id]),
                    "release_models": len(release_by_mod[mod_id]),
                    "source_archives": len(archives_by_mod[mod_id]),
                },
                "source_models": [m["source_model_path"] for m in source_by_mod[mod_id]],
                "internal_models": [m["internal_path"] for m in internal_by_mod[mod_id]],
                "release_models": sorted(release_by_mod[mod_id]),
                "source_archives": archives_by_mod[mod_id],
                "errors": mod.get("errors", []),
                "normalization": mod.get("normalization", {}),
            }
        )

    # ------------------------------------------------------------------
    # Authors
    # ------------------------------------------------------------------
    author_ids: dict[str, list[int]] = defaultdict(list)
    author_urls: dict[str, str | None] = {}
    for mod in mods:
        author = mod["author"]
        author_ids[author].append(mod["id"])
        author_urls.setdefault(author, mod.get("author_url"))
    authors = [
        {
            "author_name": author,
            "author_url": author_urls.get(author),
            "mod_count": len(ids),
            "mod_ids": sorted(ids),
        }
        for author, ids in sorted(author_ids.items(), key=lambda item: (-len(item[1]), item[0].lower()))
    ]

    # ------------------------------------------------------------------
    # Summary and validation
    # ------------------------------------------------------------------
    type_counts = Counter(m["type"] for m in source_models)
    status_counts = Counter(m["rig_status"] for m in source_models)
    release_kind_counts = Counter(f["kind"] for f in release_files)
    validation_summary = {
        "indexed_models": validation.get("models"),
        "missing_models": validation.get("missing_models"),
        "missing_mirrors": validation.get("missing_mirrors"),
        "models_without_mesh": validation.get("no_mesh"),
        "missing_material_references": validation.get("missing_materials"),
        "needs_review": validation.get("needs_review"),
        "report": "dist/all/VALIDATION.md",
    }

    output = {
        "catalog_schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "generated_by": "tools/build_catalog.py",
        "description": "Catalogue exhaustif du pack CustomCS2 : mods GameBanana, modèles sources, index internal, arbre de release, chemins et hashes.",
        "source": {
            "name": "GameBanana",
            "game": "Counter-Strike 2",
            "category": "Counter-Strike 2 / Skins / Server-Side Players",
            "category_id": 25415,
            "category_url": "https://gamebanana.com/mods/cats/25415",
        },
        "repository": {
            "owner": "l1m00ns",
            "name": "CustomCS2",
            "url": "https://github.com/l1m00ns/CustomCS2",
            "default_branch": "main",
            "root_catalog": "catalog.json",
            "readme": "README.md",
            "integration_guide": "HowToUse.md",
        },
        "release": RELEASE,
        "paths": {
            "repository_root": ".",
            "source_mods_root": "custom_models",
            "source_game_tree_template": "custom_models/{mod_folder}/game",
            "source_archive_template": "custom_models/{mod_folder}/source/{file_name}",
            "rig_profile_template": "custom_models/{mod_folder}/rig/rig_profile.json",
            "compiled_pack_root": "dist/all/csgo",
            "internal_scan_root": "dist/all/csgo/characters/models",
            "internal_compat_root": "dist/all/csgo/characters/models/_compat",
            "model_index": "dist/all/MODEL_INDEX.json",
            "validation_report": "dist/all/VALIDATION.md",
            "collisions_report": "dist/all/COLLISIONS.md",
            "material_aliases_report": "dist/all/MATERIAL_ALIASES.md",
            "base_game_materials_report": "dist/all/BASE_GAME_MATERIALS.md",
            "rig_contract": "rig/canonical_skeleton.json",
            "rig_report": "rig/RIG_REPORT.md",
        },
        "availability": {
            "compiled_models_in_git": True,
            "compiled_models_in_release": True,
            "source_game_trees_in_git": False,
            "source_archives_in_git": False,
            "source_archives_reproducible_by": "python tools/gb_download.py",
        },
        "summary": {
            "mods": len(mods),
            "source_models": len(source_models),
            "internal_models": len(internal_models),
            "release_models": len(release_model_entries),
            "release_files": len(release_files),
            "source_archives": len(source_archives),
            "source_archive_bytes": sum((a.get("size_bytes") or 0) for a in source_archives),
            "release_uncompressed_bytes": RELEASE["uncompressed_size_bytes"],
            "model_types": dict(sorted(type_counts.items())),
            "rig_statuses": dict(sorted(status_counts.items())),
            "body_models": type_counts.get("body", 0),
            "body_canonical_linked": status_counts.get("canonical-linked", 0),
            "body_needs_review": len(rig.get("needs_review", [])),
            "compatibility_mirrors": index.get("mirrors"),
            "material_aliases": len(index.get("material_aliases") or []),
            "collisions": len(index.get("counts", {}).get("collision", [])) if isinstance(index.get("counts", {}).get("collision"), list) else index.get("counts", {}).get("collision", 0),
            "release_kinds": dict(sorted(release_kind_counts.items())),
        },
        "validation": validation_summary,
        "known_issues": [
            {
                "issue": "unresolved_material",
                "material": "materials/models/weapons/v_models/arms/t_base_fingerless_glove.vmat",
                "affected_mod_ids": [513685],
                "affected_models": [
                    m["path"]
                    for m in release_model_entries
                    if m["path"].startswith("characters/models/twyxe/prisonpack/")
                ],
                "report": "dist/all/BASE_GAME_MATERIALS.md",
                "note": "Référencé par les 9 modèles du Prisoners Pack ; absent du VPK CS2 installé.",
            },
            {
                "issue": "path_collisions",
                "count": 3,
                "report": "dist/all/COLLISIONS.md",
                "note": "Pour les mods 474395 et 578068, installer leur arbre game/ au lieu du pack fusionné.",
            },
            {
                "issue": "arms_not_player_models",
                "count": type_counts.get("arms", 0),
                "note": "Filtrer type == body && rig_status == canonical-linked dans le menu.",
            },
            {
                "issue": "compiled_models_not_rewritten",
                "note": "Les .vmdl_c sont compilés ; les skeletons existants sont validés, pas injectés. Voir rig/RIG_REPORT.md.",
            },
        ],
        "authors": authors,
        "mods": mod_entries,
        "source_models": source_entries,
        "internal_models": internal_entries,
        "release_models": release_model_entries,
        "release_files": release_files,
        "source_archives": source_archives,
    }

    OUT.write_text(json.dumps(output, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"catalog={OUT} mods={len(mods)} source_models={len(source_models)} "
        f"internal_models={len(internal_models)} release_models={len(release_model_entries)} "
        f"release_files={len(release_files)} source_archives={len(source_archives)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
