"""
Tests for KnowledgeRepositoryService — bulk import from / export to a
directory of bare CKO JSON files, against both repository backends.
"""

from __future__ import annotations

from pathlib import Path

from app.knowledge.repository.filesystem.repository import FilesystemKnowledgeRepository
from app.knowledge.repository.memory.repository import InMemoryKnowledgeRepository
from app.knowledge.repository.services.repository_service import KnowledgeRepositoryService
from app.knowledge.schemas.cko import CanonicalKnowledgeObject

SAMPLES_DIR = (
    Path(__file__).parent.parent.parent.parent / "app" / "knowledge" / "objects" / "samples"
)


class TestImportFromDirectory:
    def test_imports_all_bundled_samples_into_memory_repository(self) -> None:
        service = KnowledgeRepositoryService(InMemoryKnowledgeRepository())

        result = service.import_from_directory(SAMPLES_DIR)

        assert result.imported_count == 5
        assert result.skipped_count == 0
        assert result.is_fully_successful

    def test_imports_all_bundled_samples_into_filesystem_repository(
        self, tmp_path: Path
    ) -> None:
        repo = FilesystemKnowledgeRepository(tmp_path / "store")
        service = KnowledgeRepositoryService(repo)

        result = service.import_from_directory(SAMPLES_DIR)

        assert result.imported_count == 5
        assert repo.count() == 5

    def test_missing_directory_is_reported_not_raised(self, tmp_path: Path) -> None:
        service = KnowledgeRepositoryService(InMemoryKnowledgeRepository())

        result = service.import_from_directory(tmp_path / "does-not-exist")

        assert result.imported_count == 0
        assert result.skipped_count == 1
        assert not result.is_fully_successful

    def test_malformed_json_file_is_skipped_not_raised(self, tmp_path: Path) -> None:
        directory = tmp_path / "mixed"
        directory.mkdir()
        (directory / "bad.json").write_text("{not valid json", encoding="utf-8")
        service = KnowledgeRepositoryService(InMemoryKnowledgeRepository())

        result = service.import_from_directory(directory)

        assert result.imported_count == 0
        assert result.skipped_count == 1
        assert "bad.json" in result.skipped[0].source_path

    def test_duplicate_across_two_import_calls_is_skipped_not_raised(self) -> None:
        service = KnowledgeRepositoryService(InMemoryKnowledgeRepository())
        service.import_from_directory(SAMPLES_DIR)

        second_result = service.import_from_directory(SAMPLES_DIR)

        assert second_result.imported_count == 0
        assert second_result.skipped_count == 5

    def test_one_bad_file_does_not_block_the_rest_of_the_directory(
        self, tmp_path: Path, one_cko: CanonicalKnowledgeObject
    ) -> None:
        directory = tmp_path / "mixed"
        directory.mkdir()
        (directory / "good.json").write_text(one_cko.model_dump_json(), encoding="utf-8")
        (directory / "bad.json").write_text("not json at all", encoding="utf-8")
        service = KnowledgeRepositoryService(InMemoryKnowledgeRepository())

        result = service.import_from_directory(directory)

        assert result.imported_count == 1
        assert result.skipped_count == 1


class TestExportToDirectory:
    def test_exports_every_stored_cko(
        self, tmp_path: Path, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        repo = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            repo.save(cko)
        service = KnowledgeRepositoryService(repo)
        export_dir = tmp_path / "export"

        count = service.export_to_directory(export_dir)

        assert count == 5
        exported_files = list(export_dir.glob("*.json"))
        assert len(exported_files) == 5

    def test_export_creates_the_directory_if_missing(
        self, tmp_path: Path, one_cko: CanonicalKnowledgeObject
    ) -> None:
        repo = InMemoryKnowledgeRepository()
        repo.save(one_cko)
        service = KnowledgeRepositoryService(repo)
        export_dir = tmp_path / "nested" / "export"

        service.export_to_directory(export_dir)

        assert export_dir.exists()

    def test_exported_files_are_bare_cko_json_not_cko_records(
        self, tmp_path: Path, one_cko: CanonicalKnowledgeObject
    ) -> None:
        import json

        repo = InMemoryKnowledgeRepository()
        repo.save(one_cko)
        service = KnowledgeRepositoryService(repo)
        export_dir = tmp_path / "export"

        service.export_to_directory(export_dir)

        raw = json.loads((export_dir / f"{one_cko.cko_id}.json").read_text(encoding="utf-8"))
        assert "cko_id" not in raw  # not a CKORecord wrapper
        assert raw["metadata"]["id"] == one_cko.cko_id  # a bare CKO dump


class TestRoundTrip:
    def test_export_then_import_preserves_every_cko(
        self, tmp_path: Path, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        source_repo = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            source_repo.save(cko)
        export_dir = tmp_path / "export"
        KnowledgeRepositoryService(source_repo).export_to_directory(export_dir)

        target_repo = InMemoryKnowledgeRepository()
        result = KnowledgeRepositoryService(target_repo).import_from_directory(export_dir)

        assert result.imported_count == 5
        assert target_repo.count() == 5
        assert {c.cko_id for c in target_repo.list()} == {c.cko_id for c in sample_ckos}

    def test_exported_files_are_readable_by_the_existing_cko_repository(
        self, tmp_path: Path, sample_ckos: list[CanonicalKnowledgeObject]
    ) -> None:
        from app.knowledge.objects.factory import CKORepository

        source_repo = InMemoryKnowledgeRepository()
        for cko in sample_ckos:
            source_repo.save(cko)
        export_dir = tmp_path / "export"
        KnowledgeRepositoryService(source_repo).export_to_directory(export_dir)

        legacy_repo = CKORepository.from_directory(export_dir)

        assert len(legacy_repo) == 5
