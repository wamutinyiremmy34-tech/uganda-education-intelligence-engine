"""
Per-item JSON/schema validation for the Bulk JSON Import Engine.

Deliberately does not touch ``app.acquisition.validation.validator``
(``UploadValidator``): that validator is hardwired to ``DocumentFormat``
(PDF/DOCX/TXT/Markdown) and has no JSON concept at all — extending it here
would blur the intentional separation between "a raw document that needs
extraction" and "an already-structured CKO JSON file". This module knows
nothing about ZIPs or multipart uploads either; it only ever sees raw
bytes, so it's independently unit-testable.
"""

from __future__ import annotations

import json

from pydantic import ValidationError

from app.knowledge.bulk_import.exceptions import BulkImportItemError
from app.knowledge.schemas.cko import CanonicalKnowledgeObject


def parse_and_validate_cko(raw_bytes: bytes) -> CanonicalKnowledgeObject:
    """
    Parse *raw_bytes* as UTF-8 JSON and validate it against the CKO schema.

    Raises:
        BulkImportItemError: for non-UTF-8 bytes, malformed JSON, or JSON
            that fails ``CanonicalKnowledgeObject`` schema validation —
            always a per-item problem the caller should record and skip,
            never raised to abort a whole run.
    """
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BulkImportItemError(f"File is not valid UTF-8: {exc}") from exc

    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise BulkImportItemError(f"Malformed JSON: {exc}") from exc

    try:
        return CanonicalKnowledgeObject.model_validate(raw)
    except ValidationError as exc:
        raise BulkImportItemError(f"Failed CKO schema validation: {exc}") from exc
