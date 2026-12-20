"""File-level backup and verified restore for isolated, trusted local workspaces."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VERSION = 1
BLOCK = 1024 * 1024
MANIFEST_LIMIT = 16 * 1024 * 1024
MAX_FILES = 100_000
_SHA256 = re.compile(r"[0-9a-f]{64}")
_WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


class BackupError(Exception):
    """An unsafe path, unsupported source or invalid backup."""


def _safe_relative(value: Any) -> Path:
    """Accept only portable, canonical relative paths, independent of host OS."""
    if not isinstance(value, str) or not value or len(value) > 4096:
        raise BackupError("Invalid manifest path")
    # Nomes de arquivos POSIX podem ter bytes sem representação em UTF-8,
    # mas o manifesto portátil só pode guardar nomes Unicode válidos.
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise BackupError("Path is not valid UTF-8") from exc
    parts = value.split("/")
    for part in parts:
        if (
            not part
            or part in {".", ".."}
            or part[-1] in {" ", "."}
            or part.split(".")[0].upper() in _WINDOWS_RESERVED
            or any(ord(c) < 32 or c in '<>:"\\|?*' for c in part)
        ):
            raise BackupError(f"Unsafe or non-portable path: {value!r}")
    return Path(*parts)


def _checked_root(path: Path | str, *, existing: bool) -> Path:
    """Reject symlinks in existing path components before any operation."""
    raw = Path(path).expanduser()
    if ".." in raw.parts:
        raise BackupError("Parent traversal in root path is not permitted")
    absolute = Path(os.path.abspath(raw))
    for item in (*reversed(absolute.parents), absolute):
        if item.is_symlink():
            raise BackupError(f"Symlink path component not allowed: {item}")
        # Junctions e reparse points do NTFS não são diretórios comuns.
        if item.exists():
            attributes = getattr(item.lstat(), "st_file_attributes", 0)
            if attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
                raise BackupError(f"Reparse point not allowed: {item}")
    if existing:
        if not absolute.is_dir():
            raise BackupError(f"Expected an existing directory: {absolute}")
    elif absolute.exists():
        raise BackupError(f"Destination already exists: {absolute}")
    elif not absolute.parent.is_dir():
        raise BackupError(f"Destination parent must already exist: {absolute.parent}")
    return absolute


def _separate(a: Path, b: Path) -> None:
    if a == b or a in b.parents or b in a.parents:
        raise BackupError("Source and destination directories must be separate (not nested)")


def _scan(root: Path) -> dict[str, Path]:
    """Enumerate ordinary files; reject symlinks, special files and name collisions."""
    files: dict[str, Path] = {}
    portable_names: set[str] = set()
    def visit(path: Path) -> None:
        for item in sorted(path.iterdir(), key=lambda p: p.name):
            relative = item.relative_to(root).as_posix()
            _safe_relative(relative)
            folded = relative.casefold()
            if folded in portable_names:
                raise BackupError(f"Case-insensitive path collision: {relative}")
            portable_names.add(folded)
            mode = item.lstat()
            if stat.S_ISLNK(mode.st_mode) or getattr(mode, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
                raise BackupError(f"Link/reparse point not allowed: {relative}")
            if stat.S_ISDIR(mode.st_mode):
                visit(item)
            elif stat.S_ISREG(mode.st_mode):
                files[relative] = item
                if len(files) > MAX_FILES:
                    raise BackupError("File count limit exceeded")
            else:
                raise BackupError(f"Not a regular file: {relative}")
    visit(root)
    return files


def _consume(source: Path, destination: Path | None = None) -> tuple[int, str]:
    """Stream SHA-256 bytes, optionally copying exclusively into a new file."""
    digest = hashlib.sha256()
    size = 0
    # Quando disponível, O_NOFOLLOW protege o componente final do caminho contra links.
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    if not stat.S_ISREG(source.lstat().st_mode):
        raise BackupError("Not a regular file")
    fd = os.open(source, flags)
    with os.fdopen(fd, "rb") as file:
        before = os.fstat(file.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise BackupError("Not a regular file")
        writer = destination.open("xb") if destination is not None else None
        try:
            while chunk := file.read(BLOCK):
                digest.update(chunk)
                size += len(chunk)
                if writer is not None:
                    writer.write(chunk)
            if writer is not None:
                writer.flush()
            after = os.fstat(file.fileno())
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns) or size != before.st_size:
                raise BackupError(f"File changed while reading: {source}")
        finally:
            if writer is not None:
                writer.close()
    return size, digest.hexdigest()


def _load_manifest(backup: Path) -> list[dict[str, Any]]:
    path = backup / "manifest.json"
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MANIFEST_LIMIT:
        raise BackupError("Missing, unsafe or oversized manifest")
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for k, v in pairs:
            if k in result:
                raise BackupError(f"Duplicate manifest field: {k}")
            result[k] = v
        return result
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (ValueError, UnicodeError, RecursionError) as error:
        raise BackupError("Manifest is not valid UTF-8 JSON") from error
    if not isinstance(value, dict) or type(value.get("version")) is not int or value["version"] != VERSION or value.get("algorithm") != "sha256":
        raise BackupError("Unsupported manifest version or algorithm")
    entries = value.get("files")
    if not isinstance(entries, list) or len(entries) > MAX_FILES:
        raise BackupError("Invalid manifest file inventory")
    names: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"path", "size", "sha256"}:
            raise BackupError("Invalid manifest record")
        _safe_relative(entry["path"])
        folded = entry["path"].casefold()
        if folded in names:
            raise BackupError("Duplicate manifest path or case-insensitive collision")
        names.add(folded)
        if type(entry["size"]) is not int or entry["size"] < 0 or not isinstance(entry["sha256"], str) or not _SHA256.fullmatch(entry["sha256"]):
            raise BackupError("Invalid manifest size or hash")
    for path_name in names:
        parts = path_name.split("/")
        if any("/".join(parts[:i]) in names for i in range(1, len(parts))):
            raise BackupError("A file path conflicts with its parent")
    return entries


def create_backup(source: Path | str, destination: Path | str) -> dict[str, Any]:
    """Create an isolated copy and record hashes; never overwrite destination."""
    started = time.perf_counter()
    source, destination = _checked_root(source, existing=True), _checked_root(destination, existing=False)
    _separate(source, destination)
    files = _scan(source)
    destination.mkdir(mode=0o700)
    data = destination / "data"
    data.mkdir(mode=0o700)
    entries = []
    for name, original in files.items():
        copy = data / _safe_relative(name)
        copy.parent.mkdir(parents=True, exist_ok=True)
        size, sha = _consume(original, copy)
        if _consume(copy) != (size, sha):
            raise BackupError("Copied data did not pass immediate verification")
        entries.append({"path": name, "size": size, "sha256": sha})
    manifest = {
        "version": VERSION,
        "algorithm": "sha256",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "files": entries,
    }
    serialized = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    if len(serialized.encode("utf-8")) > MANIFEST_LIMIT:
        raise BackupError("Manifest size limit exceeded; incomplete destination retained")
    with (destination / "manifest.json").open("x", encoding="utf-8", newline="\n") as output:
        output.write(serialized)
    return {"ok": True, "files": len(entries), "bytes": sum(e["size"] for e in entries), "elapsed_seconds": round(time.perf_counter() - started, 6)}


def verify_backup(backup: Path | str) -> dict[str, Any]:
    """Report missing, altered and unexpected files without editing anything."""
    root = _checked_root(backup, existing=True)
    entries = _load_manifest(root)
    data = _checked_root(root / "data", existing=True)
    actual = _scan(data)
    expected = {entry["path"]: entry for entry in entries}
    issues = []
    for name in sorted(expected.keys() - actual.keys()):
        issues.append({"path": name, "kind": "missing"})
    for name in sorted(actual.keys() - expected.keys()):
        issues.append({"path": name, "kind": "unexpected"})
    for name in sorted(expected.keys() & actual.keys()):
        size, sha = _consume(actual[name])
        if size != expected[name]["size"] or sha != expected[name]["sha256"]:
            issues.append({"path": name, "kind": "modified"})
    return {"ok": not issues, "files_expected": len(expected), "files_found": len(actual), "issues": issues}


def restore_backup(backup: Path | str, destination: Path | str) -> dict[str, Any]:
    """Verify backup first, copy into absent path, and verify each restored file."""
    start = time.perf_counter()
    root, target = _checked_root(backup, existing=True), _checked_root(destination, existing=False)
    _separate(root, target)
    report = verify_backup(root)
    if not report["ok"]:
        raise BackupError("Backup integrity validation failed; no destination created")
    entries = _load_manifest(root)
    target.mkdir(mode=0o700)
    for entry in entries:
        relative = _safe_relative(entry["path"])
        output = target / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        expected = entry["size"], entry["sha256"]
        if _consume(root / "data" / relative, output) != expected or _consume(output) != expected:
            raise BackupError("Restored bytes failed verification; incomplete destination retained")
    return {"ok": True, "files": len(entries), "bytes": sum(e["size"] for e in entries), "elapsed_seconds": round(time.perf_counter() - start, 6)}
