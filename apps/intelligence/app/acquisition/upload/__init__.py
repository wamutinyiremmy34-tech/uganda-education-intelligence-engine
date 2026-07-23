"""Document upload: checksum generation, the uploader interface, and the HTTP upload registry."""

from __future__ import annotations

from app.acquisition.upload.checksum import compute_checksum
from app.acquisition.upload.registry import BaseUploadRegistry, FilesystemUploadRegistry
from app.acquisition.upload.uploader import BaseUploader, FilesystemUploader

__all__ = [
    "BaseUploader",
    "FilesystemUploader",
    "BaseUploadRegistry",
    "FilesystemUploadRegistry",
    "compute_checksum",
]
