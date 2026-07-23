"""
BaseUploadRegistry — bridges an HTTP multipart upload (raw bytes in a
request body) to the filesystem-path-based ingestion
``AcquisitionService`` expects.

Distinct from ``FilesystemUploader`` (registers a file *already* on
disk — no copy, no move): this module is what actually persists incoming
bytes to disk in the first place, for ``POST /knowledge/upload``, before
``FilesystemUploader`` (invoked internally by
``AcquisitionProcessor.process()``) ever runs against the saved path.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from pathlib import Path
from uuid import uuid4

from app.acquisition.models.models import UploadedDocument
from app.acquisition.upload.checksum import compute_checksum

_UNSAFE_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9._-]+")


def _safe_filename(original_filename: str) -> str:
    """Strip any path components and replace anything but a conservative safe set."""
    name = Path(original_filename).name
    cleaned = _UNSAFE_FILENAME_CHARS.sub("_", name)
    return cleaned or "upload"


class BaseUploadRegistry(ABC):
    """Abstract contract: persist raw upload bytes to disk and register them as an ``UploadedDocument``."""

    @abstractmethod
    def register(self, filename: str, content: bytes) -> UploadedDocument:
        """Persist *content* under a name derived from *filename* and return its ``UploadedDocument``."""
        ...

    @abstractmethod
    def get(self, document_id: str) -> UploadedDocument | None:
        """Return the previously registered upload with this id, or ``None``."""
        ...


class FilesystemUploadRegistry(BaseUploadRegistry):
    """
    Persists uploaded bytes under *directory*, one **subdirectory per
    upload** — ``<directory>/<upload_id>/<sanitised original filename>`` —
    so repeated filenames never collide while the file's on-disk basename
    stays exactly the original filename.

    This matters beyond cosmetics: ``AcquisitionProcessor.process()``
    later re-registers this same path via ``FilesystemUploader``, which
    derives ``UploadedDocument.original_filename`` from the path's
    basename (correct for its own use case — files already on disk under
    their real name). Prefixing the *filename itself* with ``upload_id``
    (as an earlier version of this class did) would leak that prefix into
    every downstream ``AcquisitionJob.upload.original_filename`` — visible
    to admins via ``GET /knowledge/jobs``. Uniqueness via a per-upload
    directory avoids that entirely.

    Registered uploads are memoised in an in-memory dict for the process
    lifetime — the same pattern ``InMemoryJobRepository`` and
    ``InMemoryCBTRepository`` already use — keyed by
    ``UploadedDocument.upload_id``, which doubles as the ``document_id``
    clients pass to ``/knowledge/process``.
    """

    def __init__(self, directory: Path | str) -> None:
        self._directory = Path(directory)
        self._directory.mkdir(parents=True, exist_ok=True)
        self._by_id: dict[str, UploadedDocument] = {}

    def register(self, filename: str, content: bytes) -> UploadedDocument:
        upload_id = str(uuid4())
        upload_dir = self._directory / upload_id
        upload_dir.mkdir(parents=True, exist_ok=True)
        stored_path = upload_dir / _safe_filename(filename)
        stored_path.write_bytes(content)

        upload = UploadedDocument(
            upload_id=upload_id,
            original_filename=Path(filename).name,
            stored_path=str(stored_path.resolve()),
            checksum=compute_checksum(stored_path),
            size_bytes=len(content),
        )
        self._by_id[upload.upload_id] = upload
        return upload

    def get(self, document_id: str) -> UploadedDocument | None:
        return self._by_id.get(document_id)
