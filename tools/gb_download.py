#!/usr/bin/env python3
"""Download every mod in a GameBanana category, extract it, and keep CS2 paths intact.

Category 25415 = Counter-Strike 2 / Skins / Server-Side Players.

Layout produced:

    custom_models/
      catalog.json
      catalog.tsv
      CATALOG.md
      <mod_id>_<slug>/
        mod.json
        source/<original archive>
        game/characters/...        <- drop-in CS2 content tree
        rig/                       <- written by tools/rig_profile.py

The downloader is resumable: a mod with status "complete" is skipped unless
--force is passed. Partial downloads use .part files and HTTP Range requests.

Usage:
    python tools/gb_download.py --catalog-only
    python tools/gb_download.py
    python tools/gb_download.py --only 691873 --force
    python tools/gb_download.py --limit 5
"""
from __future__ import annotations

import argparse
import bz2
import concurrent.futures
import hashlib
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import unicodedata
import urllib.parse
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "custom_models"
CATEGORY_ID = 25415
CATEGORY_URL = f"https://gamebanana.com/mods/cats/{CATEGORY_ID}"
API = "https://gamebanana.com/apiv11"
PER_PAGE = 50
PROFILE_PROPS = ",".join(
    [
        "_idRow",
        "_sName",
        "_sProfileUrl",
        "_sVersion",
        "_sText",
        "_aSubmitter",
        "_aCategory",
        "_aGame",
        "_aSuperCategory",
        "_aFiles",
        "_aCredits",
        "_aLicenseChecklist",
        "_aPreviewMedia",
        "_nDownloadCount",
        "_nLikeCount",
        "_nViewCount",
        "_tsDateAdded",
        "_tsDateModified",
        "_bIsWithheld",
        "_bIsTrashed",
        "_bIsPrivate",
    ]
)

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": CATEGORY_URL,
        "Accept-Encoding": "gzip, deflate",
    }
)


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
def api_json(path: str, params: dict | None = None, retries: int = 5) -> dict:
    url = f"{API}/{path.lstrip('/')}"
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            r = SESSION.get(url, params=params, timeout=45)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                raise RuntimeError(f"HTTP {r.status_code}")
            r.raise_for_status()
        except Exception as exc:  # noqa: BLE001 - retried below
            last_error = exc
            time.sleep(min(2 ** attempt, 20) + 0.4)
    raise RuntimeError(f"GET {url} failed after {retries} tries: {last_error}")


def fetch_catalog() -> tuple[list[dict], dict]:
    """Return all category records plus the category metadata."""
    records: list[dict] = []
    meta: dict = {}
    page = 1
    while True:
        data = api_json(
            "Mod/Index",
            {
                "_nPage": page,
                "_nPerpage": PER_PAGE,
                "_aFilters[Generic_Category]": CATEGORY_ID,
                "_sSort": "Generic_Newest",
            },
        )
        meta = data.get("_aMetadata") or meta
        batch = data.get("_aRecords") or []
        if not batch:
            break
        records.extend(batch)
        total = int(meta.get("_nRecordCount") or 0)
        print(f"  index page {page}: {len(records)}/{total}")
        if total and len(records) >= total:
            break
        if len(batch) < PER_PAGE:
            break
        page += 1
        time.sleep(0.3)

    # De-duplicate while preserving order.
    seen: set[int] = set()
    unique: list[dict] = []
    for rec in records:
        rid = int(rec["_idRow"])
        if rid not in seen:
            seen.add(rid)
            unique.append(rec)
    return unique, meta


def fetch_profile(mod_id: int) -> dict:
    return api_json(
        f"Mod/{mod_id}/ProfilePage",
        {"_csvProperties": PROFILE_PROPS},
    )


# --------------------------------------------------------------------------- #
# Naming / text
# --------------------------------------------------------------------------- #
def slugify(value: str, fallback: str = "mod") -> str:
    value = html.unescape(value or "")
    value = unicodedata.normalize("NFKD", value)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip(".-_")
    value = re.sub(r"-{2,}", "-", value)
    return (value[:64].strip(".-_") or fallback)


def plain_text(value: str) -> str:
    value = value or ""
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.I)
    value = re.sub(r"</p>", "\n\n", value, flags=re.I)
    value = re.sub(r"<[^>]+>", "", value)
    return html.unescape(value).strip()


def file_size_human(num: int | None) -> str:
    if not num:
        return "?"
    size = float(num)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TiB"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# --------------------------------------------------------------------------- #
# Download
# --------------------------------------------------------------------------- #
def download_file(url: str, target: Path, expected_size: int | None = None) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")
    existing = part.stat().st_size if part.exists() else 0
    headers = {"Referer": CATEGORY_URL}
    if existing:
        headers["Range"] = f"bytes={existing}-"

    last_error: Exception | None = None
    for attempt in range(5):
        try:
            with SESSION.get(
                url,
                headers=headers,
                stream=True,
                timeout=(30, 180),
                allow_redirects=True,
            ) as r:
                if r.status_code == 416:
                    if (
                        expected_size
                        and part.exists()
                        and part.stat().st_size == expected_size
                    ):
                        part.replace(target)
                        return target
                    if part.exists():
                        part.unlink()
                    existing = 0
                    headers.pop("Range", None)
                    continue
                if r.status_code not in (200, 206):
                    raise RuntimeError(f"HTTP {r.status_code} for {url}")
                mode = "ab" if existing and r.status_code == 206 else "wb"
                if mode == "wb":
                    existing = 0
                with part.open(mode) as fh:
                    for chunk in r.iter_content(1024 * 512):
                        if chunk:
                            fh.write(chunk)
            size = part.stat().st_size
            if expected_size and size != expected_size:
                raise RuntimeError(f"size mismatch {size}/{expected_size}")
            part.replace(target)
            return target
        except Exception as exc:  # noqa: BLE001 - retried below
            last_error = exc
            existing = part.stat().st_size if part.exists() else 0
            if existing:
                headers["Range"] = f"bytes={existing}-"
            time.sleep(min(2 ** attempt, 20) + 0.5)
    raise RuntimeError(f"download failed: {url}: {last_error}")


# --------------------------------------------------------------------------- #
# Archives
# --------------------------------------------------------------------------- #
def _safe_rel(name: str) -> Path:
    name = name.replace("\\", "/")
    parts = [p for p in name.split("/") if p not in ("", ".", "..")]
    if not parts:
        return Path(".")
    return Path(*parts)


def extract_zip(path: Path, out_dir: Path) -> int:
    count = 0
    with zipfile.ZipFile(path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel = _safe_rel(info.filename)
            if rel == Path(".") or "__MACOSX" in rel.parts:
                continue
            target = out_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 512)
            count += 1
    return count


def extract_tar(path: Path, out_dir: Path) -> int:
    count = 0
    with tarfile.open(path) as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            rel = _safe_rel(member.name)
            if rel == Path(".") or "__MACOSX" in rel.parts:
                continue
            target = out_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(member)
            if src is None:
                continue
            with src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 512)
            count += 1
    return count


def extract_7z(path: Path, out_dir: Path) -> int:
    import py7zr  # imported lazily; optional dependency

    out_dir.mkdir(parents=True, exist_ok=True)
    before = {p for p in out_dir.rglob("*") if p.is_file()}
    with py7zr.SevenZipFile(path, mode="r") as zf:
        zf.extractall(path=out_dir)
    after = {p for p in out_dir.rglob("*") if p.is_file()}
    return len(after - before)


def extract_rar(path: Path, out_dir: Path) -> int:
    """Extract RAR with rarfile when available, else the local 7-Zip build."""
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        import rarfile  # optional dependency; needs an unrar/bsdtar backend

        count = 0
        with rarfile.RarFile(path) as rf:
            for info in rf.infolist():
                if info.is_dir():
                    continue
                rel = _safe_rel(info.filename)
                if rel == Path("."):
                    continue
                target = out_dir / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                with rf.open(info) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst, 1024 * 512)
                count += 1
        return count
    except Exception:  # noqa: BLE001 - fall back to 7-Zip or Windows bsdtar
        before = {p for p in out_dir.rglob("*") if p.is_file()}
        candidates = [
            ROOT / "tools" / "7zip" / "7z.exe",
            ROOT / "tools" / "7zip" / "x64" / "7z.exe",
            Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tar.exe",
        ]
        proc = None
        for tool in candidates:
            if not tool.exists():
                continue
            if tool.name.lower() == "7z.exe":
                cmd = [str(tool), "x", "-y", f"-o{out_dir}", str(path)]
            else:
                cmd = [str(tool), "-xf", str(path), "-C", str(out_dir)]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            after = {p for p in out_dir.rglob("*") if p.is_file()}
            # bsdtar can return 1 for entries with empty names while still
            # extracting every real file. Treat that warning as success.
            warning = "empty or unreadable filename" in (proc.stderr or "")
            if proc.returncode == 0 or (after - before) or (
                proc.returncode == 1 and warning
            ):
                return len(after - before)
        detail = (proc.stderr or proc.stdout).strip() if proc else "no extractor found"
        raise RuntimeError(f"RAR extraction failed: {detail}")


def extract_archive(path: Path, out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    lower = path.name.lower()
    if zipfile.is_zipfile(path):
        return extract_zip(path, out_dir)
    if lower.endswith((".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz")):
        return extract_tar(path, out_dir)
    if lower.endswith(".7z"):
        return extract_7z(path, out_dir)
    if lower.endswith(".rar"):
        return extract_rar(path, out_dir)
    raise RuntimeError(f"unsupported archive type: {path.name}")


# --------------------------------------------------------------------------- #
# VPK (Valve Pak) extraction
# --------------------------------------------------------------------------- #
def extract_vpk(vpk_path: Path, out_dir: Path) -> int:
    """Extract an embedded/dir VPK (versions 1 and 2).

    Only entries stored in the main file or in sibling *_NNN.vpk parts are
    supported. Entries pointing at missing parts are skipped.
    """
    raw = vpk_path.read_bytes()
    if len(raw) < 12:
        raise RuntimeError("VPK too small")
    magic, version = struct.unpack_from("<II", raw, 0)
    if magic != 0x55AA1234:
        raise RuntimeError("not a VPK (bad magic)")
    if version == 1:
        (tree_size,) = struct.unpack_from("<I", raw, 8)
        header_size = 12
    elif version == 2:
        tree_size, _file_data_size, _am, _om, _sig = struct.unpack_from("<IIIII", raw, 8)
        header_size = 28
    else:
        raise RuntimeError(f"unsupported VPK version {version}")

    tree_start = header_size
    pos = tree_start
    tree_end = tree_start + tree_size
    data_start = tree_end
    count = 0

    def read_cstr() -> str:
        nonlocal pos
        end = raw.find(b"\x00", pos, tree_end)
        if end < 0:
            raise RuntimeError("bad VPK tree string")
        value = raw[pos:end].decode("utf-8", "replace")
        pos = end + 1
        return value

    while pos < tree_end:
        ext = read_cstr()
        path = read_cstr()
        name = read_cstr()
        if not ext and not path and not name:
            break
        if pos + 18 > tree_end:
            break
        crc, preload, archive_index, offset, length = struct.unpack_from("<IHHII", raw, pos)
        pos += 18
        preload_data = raw[pos : pos + preload]
        pos += preload

        filename = f"{name}.{ext}" if ext else name
        rel = _safe_rel(f"{path}/{filename}")
        if rel == Path("."):
            continue
        target = out_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)

        if archive_index == 0xFFFF:
            blob = preload_data + raw[data_start + offset : data_start + offset + length]
        else:
            part = vpk_path.with_name(f"{vpk_path.stem}_{archive_index:03d}.vpk")
            if not part.exists():
                continue
            with part.open("rb") as fh:
                fh.seek(offset)
                blob = preload_data + fh.read(length)
        target.write_bytes(blob)
        count += 1
    return count


def extract_vpks(game_dir: Path) -> tuple[int, list[str]]:
    count = 0
    errors: list[str] = []
    for vpk in list(game_dir.rglob("*.vpk")):
        try:
            count += extract_vpk(vpk, vpk.parent)
        except Exception as exc:  # noqa: BLE001 - reported per archive
            errors.append(f"{vpk.relative_to(game_dir)}: {exc}")
    return count, errors


CONTENT_DIRS = {
    "characters": "characters",
    "materials": "materials",
    "particles": "particles",
    "scripts": "scripts",
    "sound": "sound",
    "maps": "maps",
}


def decompress_bz2(game_dir: Path) -> dict:
    """CS2 server packs often ship .vmdl_c.bz2 / .vmat_c.bz2 for fastdownload."""
    done: list[str] = []
    errors: list[str] = []
    for source in list(game_dir.rglob("*.bz2")):
        if source.name.lower().endswith(".tar.bz2"):
            continue
        target = source.with_suffix("")
        try:
            if target.exists():
                # Identical payload already present: drop the compressed copy.
                if target.stat().st_size == source.stat().st_size:
                    source.unlink()
                    continue
                target = target.with_name(target.name + ".unpacked")
            target.parent.mkdir(parents=True, exist_ok=True)
            with bz2.open(source, "rb") as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 512)
            source.unlink()
            done.append(target.relative_to(game_dir).as_posix())
        except Exception as exc:  # noqa: BLE001 - reported per file
            errors.append(f"{source.relative_to(game_dir).as_posix()}: {exc}")
    return {"decompressed": done, "errors": errors}


def _same_file(a: Path, b: Path) -> bool:
    if a.stat().st_size != b.stat().st_size:
        return False
    return sha256_file(a) == sha256_file(b)


def _merge_tree(source: Path, target: Path, conflicts: list[str], game_dir: Path) -> None:
    for path in list(source.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(source)
        dst = target / rel
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(dst))
        elif _same_file(path, dst):
            path.unlink()
        else:
            conflict = game_dir / "_conflicts" / rel
            conflict.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(conflict))
            conflicts.append(rel.as_posix())


def normalize_game_root(game_dir: Path) -> dict:
    """Flatten addon wrappers (csgo_addons, csgo) into a game-root tree.

    .vmdl_c files reference materials by absolute game paths such as
    ``characters/models/.../mat/body.vmat``. Keeping that subtree intact and
    moving it to ``game/characters`` is what makes the model usable after a
    plain copy into ``csgo/``. Partial RAR/7z extraction and .bz2 fastdownload
    payloads are handled here too.
    """
    result: dict = {"merged": [], "conflicts": [], "decompressed": [], "errors": []}
    if not game_dir.exists():
        return result

    bz = decompress_bz2(game_dir)
    result["decompressed"] = bz["decompressed"]
    result["errors"].extend(bz["errors"])

    # Extract any VPK that survived the archive pass.
    vpk_count, vpk_errors = extract_vpks(game_dir)
    result["vpk_entries"] = vpk_count
    result["errors"].extend(f"vpk: {err}" for err in vpk_errors)

    candidates: list[Path] = []
    for root, dirs, _files in os.walk(game_dir):
        root_path = Path(root)
        for name in list(dirs):
            if name.lower() in CONTENT_DIRS:
                candidates.append(root_path / name)
                dirs.remove(name)  # do not descend into a content tree twice

    # Deepest first so wrapper directories are empty when removed.
    for source in sorted(candidates, key=lambda p: len(p.parts), reverse=True):
        canonical = CONTENT_DIRS[source.name.lower()]
        target = game_dir / canonical
        if source.resolve() == target.resolve():
            continue
        result["merged"].append(
            f"{source.relative_to(game_dir).as_posix()} -> {canonical}"
        )
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(target))
        else:
            _merge_tree(source, target, result["conflicts"], game_dir)
            if source.exists():
                shutil.rmtree(source, ignore_errors=True)

    # Drop empty wrapper/addon directories; keep _conflicts and game root.
    for folder in sorted(
        (p for p in game_dir.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True
    ):
        if folder == game_dir or folder.name == "_conflicts":
            continue
        try:
            if not any(folder.iterdir()):
                folder.rmdir()
        except OSError:
            pass
    return result


# --------------------------------------------------------------------------- #
# Catalog / processing
# --------------------------------------------------------------------------- #
def profile_summary(rec: dict, profile: dict) -> dict:
    files = []
    for item in profile.get("_aFiles") or []:
        files.append(
            {
                "name": item.get("_sFile") or item.get("_sFileName") or "download",
                "size": int(item.get("_nFilesize") or 0),
                "url": item.get("_sDownloadUrl") or "",
                "md5": item.get("_sMd5") or None,
                "date_added": item.get("_tsDateAdded"),
            }
        )
    if not files and profile.get("_sDownloadUrl"):
        files.append(
            {
                "name": f"{rec['_idRow']}.zip",
                "size": 0,
                "url": profile["_sDownloadUrl"],
                "md5": None,
                "date_added": None,
            }
        )

    submitter = profile.get("_aSubmitter") or rec.get("_aSubmitter") or {}
    category = profile.get("_aCategory") or rec.get("_aCategory") or {}
    game = profile.get("_aGame") or rec.get("_aGame") or {}
    return {
        "id": int(rec["_idRow"]),
        "name": html.unescape(profile.get("_sName") or rec.get("_sName") or ""),
        "slug": slugify(profile.get("_sName") or rec.get("_sName") or "", str(rec["_idRow"])),
        "profile_url": profile.get("_sProfileUrl") or rec.get("_sProfileUrl"),
        "version": profile.get("_sVersion") or rec.get("_sVersion"),
        "author": html.unescape(submitter.get("_sName") or ""),
        "author_url": submitter.get("_sProfileUrl"),
        "category": category.get("_sName") or "Server-Side Players",
        "game": game.get("_sName") or "Counter-Strike 2",
        "description": plain_text(profile.get("_sText") or rec.get("_sText") or ""),
        "downloads": int(profile.get("_nDownloadCount") or rec.get("_nDownloadCount") or 0),
        "likes": int(profile.get("_nLikeCount") or rec.get("_nLikeCount") or 0),
        "views": int(profile.get("_nViewCount") or rec.get("_nViewCount") or 0),
        "date_added": profile.get("_tsDateAdded") or rec.get("_tsDateAdded"),
        "date_modified": profile.get("_tsDateModified") or rec.get("_tsDateModified"),
        "withheld": bool(profile.get("_bIsWithheld") or rec.get("_bIsWithheld")),
        "trashed": bool(profile.get("_bIsTrashed") or rec.get("_bIsTrashed")),
        "private": bool(profile.get("_bIsPrivate") or rec.get("_bIsPrivate")),
        "files": files,
    }


def scan_game_dir(game_dir: Path) -> dict:
    from collections import Counter

    counts: Counter[str] = Counter()
    total = 0
    models: list[str] = []
    materials: list[str] = []
    maps: list[str] = []
    for path in game_dir.rglob("*"):
        if not path.is_file():
            continue
        total += path.stat().st_size
        ext = path.suffix.lower()
        counts[ext or "<none>"] += 1
        rel = path.relative_to(game_dir).as_posix()
        if ext == ".vmdl_c":
            models.append(rel)
        elif ext == ".vmat_c":
            materials.append(rel)
        elif ext in (".vpk", ".bsp", ".vmap_c"):
            maps.append(rel)
    return {
        "files": sum(counts.values()),
        "bytes": total,
        "extensions": dict(counts.most_common()),
        "models": models,
        "materials": materials,
        "maps": maps,
    }


def process_mod(meta: dict, force: bool = False) -> dict:
    folder = DEST / f"{meta['id']}_{meta['slug']}"
    folder.mkdir(parents=True, exist_ok=True)
    mod_json = folder / "mod.json"
    state = meta.copy()
    state["folder"] = folder.relative_to(ROOT).as_posix()
    state["errors"] = []
    state["status"] = "pending"

    if mod_json.exists() and not force:
        try:
            previous = json.loads(mod_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            previous = None
        if previous and previous.get("status") == "complete":
            return previous

    if state["withheld"] or state["trashed"] or state["private"]:
        state["status"] = "skipped"
        state["errors"].append("mod is withheld, trashed or private")
        mod_json.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        return state

    source_dir = folder / "source"
    game_dir = folder / "game"
    source_dir.mkdir(exist_ok=True)
    game_dir.mkdir(exist_ok=True)

    downloaded: list[dict] = []
    for index, item in enumerate(state["files"], start=1):
        safe_name = _safe_rel(item["name"]).name or f"file_{index}.zip"
        if not Path(safe_name).suffix:
            safe_name += ".zip"
        target = source_dir / safe_name
        try:
            expected = int(item["size"] or 0)
            if target.exists() and target.stat().st_size > 0 and (
                not expected or target.stat().st_size == expected
            ):
                pass  # already fetched by an interrupted run
            else:
                if target.exists() and expected and target.stat().st_size != expected:
                    target.unlink()
                print(f"    downloading {safe_name} ({file_size_human(item['size'])})", flush=True)
                download_file(item["url"], target, expected or None)
            digest = sha256_file(target)
            downloaded.append(
                {
                    "name": safe_name,
                    "bytes": target.stat().st_size,
                    "sha256": digest,
                    "url": item["url"],
                }
            )
        except Exception as exc:  # noqa: BLE001 - recorded in mod.json
            state["errors"].append(f"download {safe_name}: {exc}")
    state["status"] = "downloaded" if downloaded else "error"
    state["source_files"] = downloaded

    extracted = 0
    for item in downloaded:
        archive = source_dir / item["name"]
        try:
            extracted += extract_archive(archive, game_dir)
        except Exception as exc:  # noqa: BLE001 - recorded in mod.json
            state["errors"].append(f"extract {item['name']}: {exc}")

    normalized = normalize_game_root(game_dir)
    state["normalization"] = normalized
    state["errors"].extend(normalized.get("errors") or [])

    inventory = scan_game_dir(game_dir)
    state["extracted_files"] = extracted + int(normalized.get("vpk_entries") or 0)
    state["inventory"] = inventory
    if inventory["models"]:
        state["status"] = "complete" if not state["errors"] else "complete-with-errors"
    elif state["errors"]:
        state["status"] = "error"
    else:
        state["status"] = "no-models"

    tmp_json = mod_json.with_suffix(".json.tmp")
    tmp_json.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_json.replace(mod_json)
    return state


def write_catalog(states: list[dict]) -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    total_bytes = sum(
        int(file.get("size") or 0) for state in states for file in state.get("files", [])
    )
    payload = {
        "generated": datetime.now(timezone.utc).isoformat(),
        "category": {
            "id": CATEGORY_ID,
            "name": "Server-Side Players",
            "game": "Counter-Strike 2",
            "url": CATEGORY_URL,
        },
        "count": len(states),
        "total_bytes": total_bytes,
        "models_downloaded": sum(
            len((state.get("inventory") or {}).get("models") or []) for state in states
        ),
        "mods": states,
    }
    (DEST / "catalog.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    lines = [
        "id\tname\tauthor\tstatus\tfiles\tsize_bytes\tmodels\tfolder",
    ]
    for state in states:
        inv = state.get("inventory") or {}
        lines.append(
            "\t".join(
                [
                    str(state["id"]),
                    state["name"].replace("\t", " ").replace("\n", " "),
                    (state.get("author") or "").replace("\t", " "),
                    state.get("status") or "",
                    str(len(state.get("files") or [])),
                    str(sum(int(f.get("size") or 0) for f in state.get("files") or [])),
                    str(len(inv.get("models") or [])),
                    state.get("folder") or "",
                ]
            )
        )
    (DEST / "catalog.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    md = [
        "# GameBanana - CS2 Server-Side Players (25415)",
        "",
        f"- Mods: **{len(states)}**",
        f"- Source archives: **{file_size_human(total_bytes)}**",
        f"- Compiled models: **{payload['models_downloaded']}**",
        f"- Generated: `{payload['generated']}`",
        "",
        "| # | Mod | Author | Status | Models |",
        "|---|-----|--------|--------|--------|",
    ]
    for index, state in enumerate(states, start=1):
        inv = state.get("inventory") or {}
        md.append(
            f"| {index} | [{state['name']}]({state.get('profile_url')}) | "
            f"{state.get('author') or '-'} | `{state.get('status')}` | "
            f"{len(inv.get('models') or [])} |"
        )
    (DEST / "CATALOG.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog-only", action="store_true", help="only fetch metadata")
    parser.add_argument("--only", type=int, action="append", help="process one mod id")
    parser.add_argument("--limit", type=int, help="process the first N mods")
    parser.add_argument("--force", action="store_true", help="re-download and re-extract")
    parser.add_argument("--refresh", action="store_true", help="refresh existing catalog JSON")
    parser.add_argument(
        "--renormalize",
        action="store_true",
        help="re-flatten/decompress every already-downloaded mod and refresh its inventory",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="parallel mod downloads (default 4; use 1 to be gentle)",
    )
    args = parser.parse_args()

    DEST.mkdir(parents=True, exist_ok=True)
    catalog_path = DEST / "catalog.json"

    if args.renormalize:
        states = json.loads(catalog_path.read_text(encoding="utf-8"))["mods"]
        refreshed: list[dict] = []
        for index, state in enumerate(states, start=1):
            folder = ROOT / (state.get("folder") or "")
            game_dir = folder / "game"
            if not game_dir.exists():
                refreshed.append(state)
                continue
            normalized = normalize_game_root(game_dir)
            state["normalization"] = normalized
            state["inventory"] = scan_game_dir(game_dir)
            if (state["inventory"]["models"] and state.get("status") in ("error", "no-models")):
                state["status"] = "complete"
            state["errors"] = [
                e for e in (state.get("errors") or []) if not e.startswith(("extract ", "vpk:"))
            ]
            state["errors"].extend(normalized.get("errors") or [])
            tmp = folder / "mod.json.tmp"
            tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(folder / "mod.json")
            refreshed.append(state)
            print(
                f"[{index}/{len(states)}] {state['id']} {state['name']}: "
                f"{len(state['inventory']['models'])} model(s), "
                f"{len(normalized.get('conflicts') or [])} conflict(s)",
                flush=True,
            )
        write_catalog(refreshed)
        return 0

    if args.refresh and catalog_path.exists():
        states = json.loads(catalog_path.read_text(encoding="utf-8"))["mods"]
    else:
        print("Fetching category index...")
        records, meta = fetch_catalog()
        print(f"Category reports {meta.get('_nRecordCount')} records; got {len(records)}.")
        states = []
        for index, rec in enumerate(records, start=1):
            mod_id = int(rec["_idRow"])
            print(f"[{index}/{len(records)}] profile {mod_id}: {rec.get('_sName')}")
            try:
                profile = fetch_profile(mod_id)
                states.append(profile_summary(rec, profile))
            except Exception as exc:  # noqa: BLE001 - keep going
                print(f"  ! profile failed: {exc}")
                states.append(profile_summary(rec, {}))
                states[-1]["errors"] = [f"profile: {exc}"]
            time.sleep(0.25)
        write_catalog(states)
        total = sum(
            int(f.get("size") or 0) for state in states for f in state.get("files", [])
        )
        print(f"Catalog: {len(states)} mods, {file_size_human(total)} of archives.")
        if args.catalog_only:
            return 0

    selected = states
    if args.only:
        wanted = set(args.only)
        selected = [s for s in states if int(s["id"]) in wanted]
    if args.limit:
        selected = selected[: args.limit]

    results: list[dict] = []
    total = len(selected)
    if args.workers > 1 and total > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {
                pool.submit(process_mod, meta, args.force): meta for meta in selected
            }
            for done, future in enumerate(concurrent.futures.as_completed(futures), start=1):
                meta = futures[future]
                try:
                    result = future.result()
                except Exception as exc:  # noqa: BLE001 - keep the batch alive
                    result = {**meta, "status": "error", "errors": [str(exc)]}
                results.append(result)
                inv = result.get("inventory") or {}
                print(
                    f"[{done}/{total}] {result['id']} {result['name']} -> "
                    f"{result['status']}: {len(inv.get('models') or [])} model(s), "
                    f"{file_size_human(inv.get('bytes'))}, "
                    f"{len(result.get('errors') or [])} error(s)",
                    flush=True,
                )
    else:
        for index, meta in enumerate(selected, start=1):
            print(f"[{index}/{len(selected)}] {meta['id']} {meta['name']}", flush=True)
            result = process_mod(meta, force=args.force)
            results.append(result)
            inv = result.get("inventory") or {}
            print(
                f"    -> {result['status']}: {len(inv.get('models') or [])} model(s), "
                f"{file_size_human(inv.get('bytes'))}, {len(result.get('errors') or [])} error(s)",
                flush=True,
            )

    # Merge results back into the full catalog so partial runs do not erase it.
    by_id = {int(state["id"]): state for state in states}
    for result in results:
        by_id[int(result["id"])] = result
    write_catalog([by_id[int(state["id"])] for state in states])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
