"""
BaseUploader — abstract contract for registering a file as an upload.

``FilesystemUploader`` registers a file already reachable on disk — it
does not copy or move it. Adding a storage backend that actually persists
uploaded bytes elsewhere (S3, a dedicated uploads directory) is a future
extension behind the same interface — see the package README.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.acquisition.models.models import UploadedDocument
from app.acquisition.upload.checksum import compute_checksum


class BaseUploader(ABC):
    """Abstract contract: register a file as an ``UploadedDocument``."""

    @abstractmethod
    def upload(self, path: Path | str) -> UploadedDocument:
        """
        Register the file at *path* as an upload.

        Raises:
            FileNotFoundError: If *path* does not exist or is not a file.
        """
        ...


class FilesystemUploader(BaseUploader):
    """Registers an already-on-disk file as an upload — no copy, no move."""

    def upload(self, path: Path | str) -> UploadedDocument:
        resolved = Path(path).resolve()
        if not resolved.is_file():
            raise FileNotFoundError(f"Upload source does not exist or is not a file: {resolved}")

        return UploadedDocument(
            original_filename=resolved.name,
            stored_path=str(resolved),
            checksum=compute_checksum(resolved),
            size_bytes=resolved.stat().st_size,
        )
