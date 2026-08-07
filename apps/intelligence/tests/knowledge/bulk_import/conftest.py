"""
Shared fixtures for Bulk JSON Import Engine tests.

Reuses the bundled knowledge-layer sample fixtures
(``app/knowledge/objects/samples/*.json``) as raw, valid CKO JSON bytes —
the exact input shape this package's ``validation.parse_and_validate_cko``
expects — rather than hand-building a valid ``CanonicalKnowledgeObject``
from scratch (the schema is large; reusing an already-valid fixture is
both less brittle and closer to what a real bulk import would see).
"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest

from app.retrieval.vectorstore.chroma import ChromaVectorStore
from tests.retrieval.conftest import FakeEmbeddingProvider

SAMPLES_DIR = Path(__file__).parent.parent.parent.parent / "app" / "knowledge" / "objects" / "samples"
VALID_SAMPLE_PATH = SAMPLES_DIR / "mathematics_p5_fractions.json"
SECOND_VALID_SAMPLE_PATH = SAMPLES_DIR / "science_p5_photosynthesis.json"


@pytest.fixture()
def chroma_store(tmp_path: Path) -> ChromaVectorStore:
    return ChromaVectorStore(tmp_path / "chroma-store")


@pytest.fixture()
def fake_embedding_provider() -> FakeEmbeddingProvider:
    return FakeEmbeddingProvider()


@pytest.fixture()
def valid_cko_bytes() -> bytes:
    """Raw bytes of a real, valid bundled CKO sample."""
    return VALID_SAMPLE_PATH.read_bytes()


@pytest.fixture()
def second_valid_cko_bytes() -> bytes:
    """A second, different real valid bundled CKO sample."""
    return SECOND_VALID_SAMPLE_PATH.read_bytes()


@pytest.fixture()
def malformed_json_bytes() -> bytes:
    return b'{"metadata": {"id": "broken", ...'


@pytest.fixture()
def schema_invalid_json_bytes() -> bytes:
    """Well-formed JSON that fails CKO schema validation (missing every required field)."""
    return json.dumps({"foo": "bar"}).encode("utf-8")


def content_duplicate_bytes(base_bytes: bytes, new_cko_id: str) -> bytes:
    """
    Given valid CKO JSON bytes, return a variant with a different
    ``metadata.id`` but byte-identical ``knowledge_content``/``subject``/
    ``topic`` — i.e. a *content* duplicate under a different *identifier*,
    the case ``DuplicateIndex``'s content-hash checks (not its id check)
    must catch.
    """
    data = json.loads(base_bytes)
    data["metadata"]["id"] = new_cko_id
    return json.dumps(data).encode("utf-8")


def build_zip(entries: dict[str, bytes]) -> bytes:
    """Build an in-memory ZIP archive from {entry_name: raw_bytes}."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return buffer.getvalue()
