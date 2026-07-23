"""Tests for AcquisitionStatisticsBuilder / AcquisitionService.get_statistics()."""

from __future__ import annotations

from pathlib import Path

from app.acquisition.models.lifecycle import LifecycleState
from app.acquisition.reports.statistics import AcquisitionStatisticsBuilder
from app.acquisition.services.acquisition_service import AcquisitionService


class TestAcquisitionStatisticsBuilder:
    def test_no_jobs_yields_zeroed_statistics(self) -> None:
        stats = AcquisitionStatisticsBuilder().build([])

        assert stats.documents_processed == 0
        assert stats.ckos_generated == 0
        assert stats.subjects_detected == {}
        assert stats.failed_documents == []


class TestAcquisitionServiceStatistics:
    def test_documents_processed_and_ckos_generated_after_ingestion(
        self, mathematics_syllabus_file: Path, english_syllabus_file: Path
    ) -> None:
        service = AcquisitionService()
        service.ingest_files([mathematics_syllabus_file, english_syllabus_file])

        stats = service.get_statistics()

        assert stats.documents_processed == 2
        assert stats.ckos_generated >= 2

    def test_subjects_and_classes_are_detected(
        self, mathematics_syllabus_file: Path, english_syllabus_file: Path
    ) -> None:
        service = AcquisitionService()
        service.ingest_files([mathematics_syllabus_file, english_syllabus_file])

        stats = service.get_statistics()

        assert "mathematics" in stats.subjects_detected
        assert "english" in stats.subjects_detected
        assert sum(stats.classes_detected.values()) == stats.ckos_generated

    def test_quality_distribution_reflects_every_scored_job(
        self, mathematics_syllabus_file: Path, english_syllabus_file: Path
    ) -> None:
        service = AcquisitionService()
        service.ingest_files([mathematics_syllabus_file, english_syllabus_file])

        stats = service.get_statistics()

        assert stats.quality_distribution.total == 2

    def test_failed_documents_are_reported(self, empty_file: Path) -> None:
        service = AcquisitionService()
        service.ingest_file(empty_file)

        stats = service.get_statistics()

        assert len(stats.failed_documents) == 1
        assert stats.failed_documents[0].status == LifecycleState.UPLOADED.value
        assert any("empty" in e.lower() for e in stats.failed_documents[0].errors)

    def test_exact_duplicate_file_groups_are_reported(
        self, mathematics_syllabus_file: Path, tmp_path: Path
    ) -> None:
        service = AcquisitionService()
        duplicate_path = tmp_path / "duplicate.txt"
        duplicate_path.write_text(mathematics_syllabus_file.read_text(encoding="utf-8"), encoding="utf-8")
        service.ingest_files([mathematics_syllabus_file, duplicate_path])

        stats = service.get_statistics()

        assert stats.exact_duplicate_file_groups == 1

    def test_embedded_count_reflects_only_embedded_jobs(self, mathematics_syllabus_file: Path) -> None:
        service = AcquisitionService()
        job = service.ingest_file(mathematics_syllabus_file)

        before = service.get_statistics()
        assert before.embedded_count == 0
        assert before.not_yet_embedded_count == before.ckos_generated

        service.approve_job(job.job_id)
        service.mark_embedded(job.job_id)

        after = service.get_statistics()
        assert after.embedded_count == after.ckos_generated
        assert after.not_yet_embedded_count == 0
