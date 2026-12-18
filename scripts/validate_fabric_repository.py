#!/usr/bin/env python3
"""Run dependency-free structural and secret-pattern checks on a Fabric repository."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from validate_release_evidence import PRIVATE_KEY_VALUE_PATTERN, SECRET_ASSIGNMENT_VALUE_PATTERN


SKIP_DIRECTORIES = {".git", ".venv", "__pycache__", "out", "node_modules"}
JSON_EXTENSIONS = {".json", ".ipynb", ".pbir", ".pbism", ".pbip"}
V1_METADATA = {"item.metadata.json", "item.config.json"}
ITEM_MARKERS = V1_METADATA | {".platform"}
TEXT_SCAN_CHUNK_SIZE = 64 * 1024
TEXT_SCAN_OVERLAP = 512
MAX_JSON_PARSE_BYTES = 10 * 1024 * 1024


def is_skipped(path: Path) -> bool:
    return any(part in SKIP_DIRECTORIES for part in path.parts)


def check_json(path: Path, errors: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError:
        errors.append(f"{path}: expected UTF-8 JSON-compatible text")
    except json.JSONDecodeError as error:
        errors.append(f"{path}: invalid JSON-compatible file: {error.msg} at line {error.lineno}")
    return None


def check_items(markers: dict[Path, dict[str, Any]], errors: list[str]) -> int:
    """Check identity and packaging only. The Fabric service validates item-specific definitions."""
    seen: dict[str, Path] = {}
    for folder, files in sorted(markers.items()):
        if ".platform" in files:
            if V1_METADATA.intersection(files):
                errors.append(f"{folder}: cannot mix .platform and version 1 item files")
                continue
            item = files[".platform"]
            if not isinstance(item, dict):
                errors.append(f"{folder}/.platform: expected an object")
                continue
            metadata, config = item.get("metadata"), item.get("config")
        elif V1_METADATA.issubset(files):
            metadata, config = files["item.metadata.json"], files["item.config.json"]
        else:
            errors.append(f"{folder}: version 1 needs both item.metadata.json and item.config.json")
            continue

        for obj, key in ((metadata, "type"), (metadata, "displayName"), (config, "logicalId")):
            if not isinstance(obj, dict) or not isinstance(obj.get(key), str) or not obj[key].strip():
                errors.append(f"{folder}: missing or invalid item {key}")
                break
        else:
            identity = config["logicalId"].strip().casefold()
            if identity in seen:
                errors.append(f"{folder}: duplicate logicalId also used by {seen[identity]}")
            else:
                seen[identity] = folder
    return len(seen)


def check_text_for_secrets(path: Path, relative: Path, errors: list[str]) -> bool:
    """Scan UTF-8 text incrementally so large artifacts are never exempt from secret checks."""
    try:
        with path.open("r", encoding="utf-8") as source:
            tail = ""
            found_private_key = False
            found_assignment = False
            while chunk := source.read(TEXT_SCAN_CHUNK_SIZE):
                text = tail + chunk
                if not found_private_key and PRIVATE_KEY_VALUE_PATTERN.search(text):
                    errors.append(f"{relative}: private-key material detected")
                    found_private_key = True
                if not found_assignment and SECRET_ASSIGNMENT_VALUE_PATTERN.search(text):
                    errors.append(f"{relative}: possible inline secret assignment detected")
                    found_assignment = True
                tail = text[-TEXT_SCAN_OVERLAP:]
    except UnicodeDecodeError:
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root to inspect.")
    parser.add_argument(
        "--require-fabric-items",
        action="store_true",
        help="Require at least one recognizable Git-integrated Fabric item under fabric/.",
    )
    args = parser.parse_args()
    root = args.root.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    fabric_root = root / "fabric"
    if not fabric_root.is_dir():
        errors.append(f"{fabric_root}: missing fabric item-definition directory")
    markers: dict[Path, dict[str, Any]] = {}
    definitions: set[Path] = set()
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if is_skipped(relative):
            continue
        if path.is_symlink():
            if fabric_root in path.parents or path == fabric_root:
                errors.append(f"{relative}: Fabric source must not be a symbolic link")
            continue
        if not path.is_file():
            continue
        is_marker = fabric_root in path.parents and path.name in ITEM_MARKERS
        if fabric_root in path.parents and path.name in {"definition.pbir", "definition.pbism", "pipeline-content.json"}:
            definitions.add(relative.parent)
        if not check_text_for_secrets(path, relative, errors):
            if is_marker or (args.require_fabric_items and fabric_root in path.parents):
                errors.append(f"{relative}: unable to scan Fabric artifact as UTF-8 text")
            else:
                warnings.append(f"{relative}: skipped secret scan because file is not UTF-8 text")
            continue
        # A literal .platform is a dotfile, so Path.suffix is empty.
        if path.name == ".platform" or path.suffix.lower() in JSON_EXTENSIONS:
            if path.stat().st_size > MAX_JSON_PARSE_BYTES:
                issues = errors if is_marker or (args.require_fabric_items and fabric_root in path.parents) else warnings
                issues.append(
                    f"{relative}: skipped JSON syntax validation because file exceeds "
                    f"{MAX_JSON_PARSE_BYTES // (1024 * 1024)} MB; secret scan still ran"
                )
            else:
                data = check_json(path, errors)
                if is_marker:
                    markers.setdefault(relative.parent, {})[path.name] = data

    count = check_items(markers, errors)
    if args.require_fabric_items:
        for folder in sorted(definitions - markers.keys()):
            errors.append(f"{folder}: item definition has no Git metadata")
        if not count:
            errors.append("fabric/: no valid .platform or version 1 item metadata found")
    elif not markers:
        warnings.append("fabric/: no Git item metadata found; template mode is active")

    for warning in warnings:
        print(f"[WARN] {warning}")
    if errors:
        print(f"[FAIL] Found {len(errors)} problem(s):")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"[PASS] Repository structure and lightweight secret scan passed. Fabric items: {count}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
