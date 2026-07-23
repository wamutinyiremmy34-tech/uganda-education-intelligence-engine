"""
Shared helper for API v1 route stubs.

This milestone implements the API *contract* only — every route below
raises ``501 Not Implemented`` via ``not_implemented()`` rather than
performing any business logic, calling an LLM, or invoking the
orchestrator/retrieval/knowledge layers built in earlier milestones. See
``app/api/v1/README.md`` for the disclosed wiring path a future milestone
will follow.
"""

from __future__ import annotations

from typing import Any, NoReturn

from fastapi import HTTPException, status

from app.api.v1.responses import ErrorResponse


def not_implemented(feature: str) -> NoReturn:
    """Raise a consistent 501 for a not-yet-implemented v1 route."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"{feature} is not implemented yet — this milestone defines the API contract only.",
    )


# Shared OpenAPI ``responses=`` entry documenting the 501 every stub route
# can return. Explicitly typed (rather than inferred) so mypy sees
# ``dict[str, Any]`` for the inner dict — matching what FastAPI's own
# ``responses=`` parameter expects — instead of narrowing to
# ``dict[str, object]`` from the mixed ``{"model": ..., "description": ...}``
# literal.
NOT_IMPLEMENTED_RESPONSES: dict[int | str, dict[str, Any]] = {
    501: {"model": ErrorResponse, "description": "Not implemented yet."}
}
