"""BaseStudentProfileRepository — abstract contract for storing StudentProfiles, plus an in-memory implementation."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.intelligence.student_model.models import StudentProfile


class StudentProfileError(Exception):
    """Base class for every error raised by a student profile repository."""


class StudentProfileNotFoundError(StudentProfileError):
    def __init__(self, student_id: str) -> None:
        self.student_id = student_id
        super().__init__(f"StudentProfile for student '{student_id}' was not found.")


class BaseStudentProfileRepository(ABC):
    """Abstract repository for storing and retrieving ``StudentProfile``s, one per student id."""

    @abstractmethod
    def get_by_student_id(self, student_id: str) -> StudentProfile | None:
        """Return the profile for *student_id*, or ``None`` if none exists yet."""
        ...

    @abstractmethod
    def save(self, profile: StudentProfile) -> StudentProfile:
        """Create or overwrite the profile for ``profile.student_id``."""
        ...

    @abstractmethod
    def list_all(self) -> list[StudentProfile]:
        """Return every stored profile."""
        ...


class InMemoryStudentProfileRepository(BaseStudentProfileRepository):
    """In-memory ``BaseStudentProfileRepository`` backed by a plain ``dict``."""

    def __init__(self) -> None:
        self._store: dict[str, StudentProfile] = {}

    def get_by_student_id(self, student_id: str) -> StudentProfile | None:
        return self._store.get(student_id)

    def save(self, profile: StudentProfile) -> StudentProfile:
        self._store[profile.student_id] = profile
        return profile

    def list_all(self) -> list[StudentProfile]:
        return list(self._store.values())
