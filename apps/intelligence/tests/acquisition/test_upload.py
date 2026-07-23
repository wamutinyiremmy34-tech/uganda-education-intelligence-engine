"""Tests for checksum generation and FilesystemUploader."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.acquisition.upload.checksum import compute_checksum
from app.acquisition.upload.uploader import FilesystemUploader


class TestComputeChecksum:
    def test_same_content_yields_the_same_checksum(self, tmp_path: Path) -> None:
        a = tmp_path / "a.txt"
        b = tmp_path / "b.txt"
        a.write_text("identical content", encoding="utf-8")
        b.write_text("identical content", encoding="utf-8")

        assert compute_checksum(a) == compute_checksum(b)

    def test_different_content_yields_different_checksums(self, tmp_path: Path) -> None:
        a = tmp_path / "a.txt"
        b = tmp_path / "b.txt"
        a.write_text("content one", encoding="utf-8")
        b.write_text("content two", encoding="utf-8")

        assert compute_checksum(a) != compute_checksum(b)

    def test_is_a_sha256_hex_digest(self, tmp_path: Path) -> None:
        path = tmp_path / "a.txt"
        path.write_text("hello", encoding="utf-8")

        checksum = compute_checksum(path)

        assert len(checksum) == 64
        int(checksum, 16)  # raises ValueError if not valid hex


class TestFilesystemUploader:
    def test_upload_populates_every_field(self, tmp_path: Path) -> None:
        path = tmp_path / "doc.txt"
        path.write_text("some content", encoding="utf-8")

        upload = FilesystemUploader().upload(path)

        assert upload.original_filename == "doc.txt"
        assert upload.stored_path == str(path.resolve())
        assert upload.size_bytes == len(b"some content")
        assert upload.checksum == compute_checksum(path)

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            FilesystemUploader().upload(tmp_path / "does_not_exist.txt")
