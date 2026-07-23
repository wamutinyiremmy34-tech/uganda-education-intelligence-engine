"""Tests for FilesystemUploadRegistry — persisting raw HTTP-upload bytes to disk."""

from __future__ import annotations

from pathlib import Path

from app.acquisition.upload.registry import FilesystemUploadRegistry


class TestFilesystemUploadRegistry:
    def test_register_persists_bytes_to_disk(self, tmp_path: Path) -> None:
        registry = FilesystemUploadRegistry(tmp_path / "uploads")

        upload = registry.register("syllabus.txt", b"hello curriculum")

        assert Path(upload.stored_path).exists()
        assert Path(upload.stored_path).read_bytes() == b"hello curriculum"

    def test_register_returns_correct_metadata(self, tmp_path: Path) -> None:
        registry = FilesystemUploadRegistry(tmp_path / "uploads")

        upload = registry.register("syllabus.txt", b"hello curriculum")

        assert upload.original_filename == "syllabus.txt"
        assert upload.size_bytes == len(b"hello curriculum")
        assert len(upload.checksum) == 64  # sha256 hex digest

    def test_get_returns_a_previously_registered_upload(self, tmp_path: Path) -> None:
        registry = FilesystemUploadRegistry(tmp_path / "uploads")
        upload = registry.register("syllabus.txt", b"content")

        assert registry.get(upload.upload_id) == upload

    def test_get_of_unknown_id_returns_none(self, tmp_path: Path) -> None:
        registry = FilesystemUploadRegistry(tmp_path / "uploads")
        assert registry.get("nope") is None

    def test_repeated_filenames_do_not_collide(self, tmp_path: Path) -> None:
        registry = FilesystemUploadRegistry(tmp_path / "uploads")

        first = registry.register("doc.txt", b"first")
        second = registry.register("doc.txt", b"second")

        assert first.stored_path != second.stored_path
        assert Path(first.stored_path).read_bytes() == b"first"
        assert Path(second.stored_path).read_bytes() == b"second"

    def test_path_traversal_in_filename_is_neutralised(self, tmp_path: Path) -> None:
        registry = FilesystemUploadRegistry(tmp_path / "uploads")

        upload = registry.register("../../etc/passwd", b"malicious")

        stored = Path(upload.stored_path)
        assert stored.parent.parent == (tmp_path / "uploads").resolve()

    def test_stored_filename_is_not_prefixed_with_the_upload_id(self, tmp_path: Path) -> None:
        """
        Regression test: an earlier version prefixed the on-disk filename
        with `<upload_id>_`, which leaked into every downstream
        AcquisitionJob.upload.original_filename (FilesystemUploader derives
        it from the path's basename) — visible to admins via
        GET /knowledge/jobs as e.g. "3f2a...-9c1_syllabus.txt" instead of
        "syllabus.txt". Uniqueness must come from the parent directory only.
        """
        registry = FilesystemUploadRegistry(tmp_path / "uploads")

        upload = registry.register("syllabus.txt", b"content")

        assert Path(upload.stored_path).name == "syllabus.txt"

    def test_directory_is_created_if_missing(self, tmp_path: Path) -> None:
        target = tmp_path / "does" / "not" / "exist"
        assert not target.exists()

        FilesystemUploadRegistry(target)

        assert target.exists()
