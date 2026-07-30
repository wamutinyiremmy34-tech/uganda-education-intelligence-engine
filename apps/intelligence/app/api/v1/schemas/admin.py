"""
Request/response schemas for GET /admin/health and GET /admin/statistics.

``HealthResponseData`` backs a genuinely working endpoint — reporting
service status is infrastructure, not business logic, and mirrors the
existing root-level ``GET /health``. ``StatisticsResponseData`` backs a
stub: real counts would require querying the Knowledge Repository, which
is out of scope for an API-contract-only milestone.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponseData(BaseModel):
    """Service health, mirroring the root-level ``/health`` endpoint's shape."""

    status: str
    version: str
    environment: str
    chroma_healthy: bool | None = Field(default=None, description="ChromaDB persist directory writable. Null when not checked by this endpoint.")


class StatisticsResponseData(BaseModel):
    """
    Placeholder service statistics.

    Every count defaults to zero — this milestone does not query the
    Knowledge Repository or any other store; wiring real aggregation in is
    a disclosed future step (see the package README).
    """

    total_ckos: int = Field(default=0, ge=0)
    total_curriculum_versions: int = Field(default=0, ge=0)
