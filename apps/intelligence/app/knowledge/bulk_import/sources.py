"""
Input normalization for the Bulk JSON Import Engine.

Every supported input shape — single/multiple plain ``.json`` files, a
folder of them, or a ``.zip`` archive — is reduced to the same lazy stream
of ``ImportSourceItem | SkippedSourceItem``, so
``service.JsonKnowledgeImportService`` never needs to know which shape it's
consuming. Every iterator is a generator: at most one item's raw bytes is
resident in memory at a time, never the whole input.

``SkippedSourceItem`` (not an exception) is how a *per-entry* problem
(zip-slip, oversized entry, suspicious compression ratio, a non-``.json``
entry) is reported without ending the generator early — raising from inside
a generator terminates it, which would silently drop every entry after the
first bad one. Only a whole-run resource-exhaustion guard (total
uncompressed size, entry count, a corrupt archive) raises
``ImportSizeLimitExceededError``, since those legitimately should stop the
run rather than skip past it.
"""

from __future__ import annotations

import io
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from app.knowledge.bulk_import.exceptions import ImportSizeLimitExceededError

# Defense-in-depth against a crafted small-file/huge-uncompressed-size ZIP
# bomb even when each individual entry is under the per-file size cap.
_MAX_COMPRESSION_RATIO = 100


@dataclass(frozen=True)
class ImportSourceItem:
    """One candidate JSON file: a display name (for reporting/logging) and its raw bytes."""

    name: str
    raw_bytes: bytes


@dataclass(frozen=True)
class SkippedSourceItem:
    """One source entry that was rejected before it ever became a parse candidate, and why."""

    name: str
    reason: str


SourceEvent = ImportSourceItem | SkippedSourceItem


def iter_files(paths: list[Path]) -> Iterator[SourceEvent]:
    """Single/multiple plain ``.json`` files — reads one file at a time."""
    for path in paths:
        yield ImportSourceItem(name=path.name, raw_bytes=path.read_bytes())


def iter_folder(folder: Path, pattern: str = "*.json") -> Iterator[SourceEvent]:
    """Every file matching *pattern* under *folder* (recursive), sorted for deterministic output."""
    for path in sorted(folder.rglob(pattern)):
        if path.is_file():
            yield ImportSourceItem(name=str(path.relative_to(folder)), raw_bytes=path.read_bytes())


def _is_unsafe_zip_entry_path(raw_filename: str) -> bool:
    """
    True if *raw_filename* (the entry path exactly as stored in the ZIP's
    central directory, before any sanitization) would escape a nominal
    extraction root — i.e. a "zip slip" / path-traversal attempt.

    Checked on the *raw* path deliberately: sanitizing the name first
    (e.g. stripping ``..`` components) would launder a malicious entry
    like ``../../evil.json`` into a safe-looking label before this check
    ever ran.
    """
    if not raw_filename or not raw_filename.strip():
        return True
    normalised = raw_filename.replace("\\", "/")
    pure = PurePosixPath(normalised)
    if pure.is_absolute():
        return True
    if ":" in normalised.split("/")[0]:  # Windows drive letter, e.g. "C:evil.json"
        return True
    if ".." in pure.parts:
        return True
    # Resolve against a fixed nominal root and confirm it stays inside it —
    # belt-and-braces on top of the structural checks above.
    root = Path("/__import_root__").resolve()
    resolved = (root / normalised).resolve()
    return root != resolved and root not in resolved.parents


def iter_zip(
    zip_bytes: bytes,
    *,
    max_uncompressed_total: int,
    max_uncompressed_per_file: int,
    max_entries: int,
) -> Iterator[SourceEvent]:
    """
    Every entry inside *zip_bytes*: ``.json`` entries that pass every
    per-entry guard are yielded as ``ImportSourceItem``; rejected entries
    (zip-slip, oversized, suspicious ratio, non-``.json``) are yielded as
    ``SkippedSourceItem`` so the run continues past them.

    Never calls ``ZipFile.extractall()`` — entries are read directly into
    memory via ``ZipFile.open()``, one at a time; nothing is ever written
    to disk.
    """
    try:
        archive = zipfile.ZipFile(io.BytesIO(zip_bytes))
    except zipfile.BadZipFile as exc:
        raise ImportSizeLimitExceededError(f"Not a valid ZIP archive: {exc}") from exc

    infos = archive.infolist()
    if len(infos) > max_entries:
        raise ImportSizeLimitExceededError(
            f"ZIP archive contains {len(infos)} entries, exceeding the limit of {max_entries}."
        )

    running_total = 0
    for info in infos:
        if info.is_dir():
            continue

        running_total += info.file_size
        if running_total > max_uncompressed_total:
            raise ImportSizeLimitExceededError(
                f"ZIP archive's total uncompressed size exceeds the limit of {max_uncompressed_total} bytes."
            )

        display_name = PurePosixPath(info.filename).name or info.filename

        if not info.filename.lower().endswith(".json"):
            yield SkippedSourceItem(name=display_name, reason="not a .json entry")
            continue

        if _is_unsafe_zip_entry_path(info.filename):
            yield SkippedSourceItem(
                name=display_name, reason=f"entry path '{info.filename}' resolves outside the archive root"
            )
            continue

        if info.file_size > max_uncompressed_per_file:
            yield SkippedSourceItem(
                name=display_name,
                reason=f"entry is {info.file_size} bytes, exceeding the per-file limit of {max_uncompressed_per_file} bytes",
            )
            continue

        if info.compress_size > 0 and info.file_size / info.compress_size > _MAX_COMPRESSION_RATIO:
            yield SkippedSourceItem(
                name=display_name,
                reason=f"suspicious compression ratio ({info.file_size}/{info.compress_size}) — rejected as a possible zip bomb",
            )
            continue

        with archive.open(info) as handle:
            raw = handle.read()
        yield ImportSourceItem(name=display_name, raw_bytes=raw)
