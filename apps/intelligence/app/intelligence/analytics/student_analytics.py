"""StudentProgressAnalyzer — aggregate progress statistics across a set of StudentProfiles."""

from __future__ import annotations

from app.intelligence.analytics.models import StudentProgressMetrics
from app.intelligence.models.mastery import MasteryBand
from app.intelligence.student_model.models import StudentProfile


class StudentProgressAnalyzer:
    def analyze(self, profiles: list[StudentProfile]) -> StudentProgressMetrics:
        if not profiles:
            return StudentProgressMetrics()

        all_masteries = [
            mastery
            for profile in profiles
            for subject_progress in profile.subject_progress
            for mastery in subject_progress.topic_masteries
        ]
        if not all_masteries:
            return StudentProgressMetrics(total_students=len(profiles))

        band_distribution: dict[MasteryBand, int] = {}
        weak_count = 0
        for mastery in all_masteries:
            band_distribution[mastery.band] = band_distribution.get(mastery.band, 0) + 1
            if mastery.is_weak:
                weak_count += 1

        average_mastery = sum(mastery.mastery_level for mastery in all_masteries) / len(all_masteries)

        return StudentProgressMetrics(
            total_students=len(profiles),
            average_mastery_overall=average_mastery,
            weak_topic_count=weak_count,
            mastery_band_distribution=band_distribution,
        )
