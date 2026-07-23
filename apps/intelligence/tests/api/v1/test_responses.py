"""
Tests for the standard v1 response envelopes: SuccessResponse, ErrorResponse,
PaginationResponse.
"""

from __future__ import annotations

from pydantic import BaseModel

from app.api.v1.responses import (
    ErrorDetail,
    ErrorResponse,
    PaginationMeta,
    PaginationResponse,
    SuccessResponse,
)
from app.core.errors import ErrorDetail as CoreErrorDetail
from app.core.errors import ErrorResponse as CoreErrorResponse


class _Payload(BaseModel):
    value: int


class TestSuccessResponse:
    def test_defaults_success_to_true(self) -> None:
        response = SuccessResponse[_Payload](data=_Payload(value=1))
        assert response.success is True
        assert response.data.value == 1

    def test_serialises_the_generic_payload(self) -> None:
        response = SuccessResponse[_Payload](data=_Payload(value=42))
        dumped = response.model_dump()
        assert dumped == {"success": True, "data": {"value": 42}}


class TestErrorResponse:
    def test_is_reexported_from_core_errors_not_redefined(self) -> None:
        # Guarantees the OpenAPI-documented shape and the shape
        # app.core.errors actually returns at runtime can never drift apart.
        assert ErrorResponse is CoreErrorResponse
        assert ErrorDetail is CoreErrorDetail

    def test_construction(self) -> None:
        error = ErrorResponse(error=ErrorDetail(code="http_501", message="Not implemented."))
        assert error.error.code == "http_501"


class TestPaginationMeta:
    def test_has_next_and_has_previous(self) -> None:
        meta = PaginationMeta(page=2, page_size=10, total_items=25, total_pages=3)
        assert meta.has_next is True
        assert meta.has_previous is True

    def test_first_page_has_no_previous(self) -> None:
        meta = PaginationMeta(page=1, page_size=10, total_items=25, total_pages=3)
        assert meta.has_previous is False

    def test_last_page_has_no_next(self) -> None:
        meta = PaginationMeta(page=3, page_size=10, total_items=25, total_pages=3)
        assert meta.has_next is False


class TestPaginationResponse:
    def test_construction(self) -> None:
        response = PaginationResponse[_Payload](
            data=[_Payload(value=1), _Payload(value=2)],
            pagination=PaginationMeta(page=1, page_size=2, total_items=2, total_pages=1),
        )
        assert response.success is True
        assert len(response.data) == 2
        assert response.pagination.total_items == 2
