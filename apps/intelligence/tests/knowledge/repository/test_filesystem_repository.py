"""
Filesystem-specific behaviour of FilesystemKnowledgeRepository: JSON file
naming/format, directory auto-creation, and corrupt/foreign file handling.
CRUD/duplicate/search behaviour shared with the in-memory backend is covered
by test_repository_contract.py.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.knowledge.repository.exceptions.exceptions import RepositoryIOError
from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.knowledge.schemas.cko import CanonicalKnowledgeObject


class TestDirectoryCreation:
    def test_directory_is_created_if_missing(self, tmp_path: Path) -> None:
        store = tmp_path / "nested" / "cko-store"
        assert not store.exists()

        FilesystemKnowledgeRepository(store)

        assert store.exists() and store.is_dir()

    def test_existing_directory_is_reused_without_error(self, tmp_path: Path) -> None:
        store = tmp_path / "cko-store"
        store.mkdir()

        FilesystemKnowledgeRepository(store)  # should not raise


class TestStorageFormat:
    def test_one_json_file_is_written_per_cko(
        self, tmp_path: Path, one_cko: CanonicalKnowledgeObject
    ) -> None:
        store = tmp_path / "cko-store"
        repo = FilesystemKnowledgeRepository(store)

        repo.save(one_cko)

        expected_path = store / f"{one_cko.cko_id}.json"
        assert expected_path.exists()

    def test_stored_file_contains_a_cko_record_not_a_bare_cko(
        self, tmp_path: Path, one_cko: CanonicalKnowledgeObject
    ) -> None:
        store = tmp_path / "cko-store"
        repo = FilesystemKnowledgeRepository(store)

        repo.save(one_cko)

        raw = json.loads((store / f"{one_cko.cko_id}.json").read_text(encoding="utf-8"))
        assert set(raw.keys()) == {"cko", "stored_at", "updated_at", "storage_version"}
        assert raw["cko"]["metadata"]["id"] == one_cko.cko_id


class TestCorruptFileHandling:
    def test_get_by_id_raises_repository_io_error_for_malformed_json(
        self, tmp_path: Path
    ) -> None:
        store = tmp_path / "cko-store"
        store.mkdir()
        (store / "bad-id.json").write_text("{not valid json", encoding="utf-8")
        repo = FilesystemKnowledgeRepository(store)

        with pytest.raises(RepositoryIOError):
            repo.get_by_id("bad-id")

    def test_list_raises_repository_io_error_when_any_file_is_corrupt(
        self, tmp_path: Path, one_cko: CanonicalKnowledgeObject
    ) -> None:
        store = tmp_path / "cko-store"
        repo = FilesystemKnowledgeRepository(store)
        repo.save(one_cko)
        (store / "corrupt.json").write_text("not a cko record at all", encoding="utf-8")

        with pytest.raises(RepositoryIOError):
            repo.list()

    def test_count_does_not_parse_files_and_survives_corrupt_content(
        self, tmp_path: Path, one_cko: CanonicalKnowledgeObject
    ) -> None:
        store = tmp_path / "cko-store"
        repo = FilesystemKnowledgeRepository(store)
        repo.save(one_cko)
        (store / "corrupt.json").write_text("not json", encoding="utf-8")

        # count() only globs filenames — it never parses contents.
        assert repo.count() == 2


class TestOSErrorWrapping:
    def test_write_failure_is_wrapped_as_repository_io_error(
        self, tmp_path: Path, one_cko: CanonicalKnowledgeObject, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        repo = FilesystemKnowledgeRepository(tmp_path / "cko-store")

        def _boom(*args: object, **kwargs: object) -> None:
            raise OSError("disk full")

        monkeypatch.setattr(Path, "write_text", _boom)

        with pytest.raises(RepositoryIOError, match="Failed to write"):
            repo.save(one_cko)

    def test_read_failure_is_wrapped_as_repository_io_error(
        self, tmp_path: Path, one_cko: CanonicalKnowledgeObject, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        store = tmp_path / "cko-store"
        repo = FilesystemKnowledgeRepository(store)
        repo.save(one_cko)

        def _boom(*args: object, **kwargs: object) -> None:
            raise OSError("permission denied")

        monkeypatch.setattr(Path, "read_text", _boom)

        with pytest.raises(RepositoryIOError, match="Failed to read"):
            repo.get_by_id(one_cko.cko_id)
