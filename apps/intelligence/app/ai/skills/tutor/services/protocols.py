"""
RetrievalProvider — the narrow, structural interface TutorService actually
needs from the Retrieval Layer: just ``retrieve(query) -> RetrievalResult``.

``RetrievalService`` (``app.retrieval.services.retrieval_service``) already
satisfies this by structure — no inheritance needed. Depending on this
Protocol rather than the concrete class is Interface Segregation: the
tutor flow only ever retrieves, never indexes, so TutorService shouldn't
depend on ``RetrievalService``'s full indexing surface
(``index_cko``/``reindex_cko``/``remove_cko``/``count``). Tests can supply
either a real ``RetrievalService`` or a lightweight test double —
whichever satisfies this shape is accepted, exactly as "Do not bypass
Retrieval" requires: the real ``retrieve()`` call always happens, only its
concrete provider is left to dependency injection.
"""

from __future__ import annotations

from typing import Protocol

from app.retrieval.models.models import RetrievalQuery, RetrievalResult


class RetrievalProvider(Protocol):
    def retrieve(self, query: RetrievalQuery) -> RetrievalResult: ...
