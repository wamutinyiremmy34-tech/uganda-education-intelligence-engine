"""
Standard API v1 response envelopes: SuccessResponse, ErrorResponse,
PaginationResponse.

``ErrorResponse``/``ErrorDetail`` are re-exported from ``app.core.errors``
rather than redefined here — that module's global exception handlers are
what actually produce every error response in this service (v1 routes
included), so the *documented* OpenAPI schema and the *actual* runtime
shape must be the same model, not two independently-maintained ones that
could drift apart.
"""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

from app.core.errors import ErrorDetail, ErrorResponse

T = TypeVar("T")

__all__ = ["SuccessResponse", "ErrorResponse", "ErrorDetail", "PaginationMeta", "PaginationResponse"]


class SuccessResponse(BaseModel, Generic[T]):
    """
    Standard success envelope wrapping a typed data payload.

    Every v1 endpoint that returns data (rather than raising) wraps its
    payload in this envelope, so a caller can always check ``success``
    before reading ``data`` regardless of which endpoint it called.
    """

    success: bool = Field(default=True)
    data: T


class PaginationMeta(BaseModel):
    """Pagination bookkeeping for a paginated list endpoint."""

    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1)
    total_items: int = Field(..., ge=0)
    total_pages: int = Field(..., ge=0)

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages

    @property
    def has_previous(self) -> bool:
        return self.page > 1


class PaginationResponse(BaseModel, Generic[T]):
    """Standard paginated-list envelope."""

    success: bool = Field(default=True)
    data: list[T]
    pagination: PaginationMeta
