"""Tests for BaseRecommendationProvider — ABC contract only, no concrete implementation exists."""

from __future__ import annotations

import pytest

from app.domain.learning import LearningObjective
from app.learning.models.models import SessionContext
from app.learning.recommendations.base import BaseRecommendationProvider


class _StubRecommendationProvider(BaseRecommendationProvider):
    """Minimal concrete stub used only to prove the ABC contract is usable."""

    def recommend(self, context: SessionContext, *, limit: int = 3) -> list[LearningObjective]:
        return [LearningObjective(code="OBJ-STUB", description="Not a real recommendation.")][:limit]


class TestBaseRecommendationProvider:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseRecommendationProvider()  # type: ignore[abstract]

    def test_stub_subclass_satisfies_the_contract(self) -> None:
        provider = _StubRecommendationProvider()

        result = provider.recommend(SessionContext(), limit=1)

        assert len(result) == 1
        assert result[0].code == "OBJ-STUB"
