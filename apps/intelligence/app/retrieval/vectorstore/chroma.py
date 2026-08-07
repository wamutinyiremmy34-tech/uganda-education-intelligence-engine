"""
ChromaVectorStore — a ChromaDB-backed BaseVectorStore.

Persisted locally via ``chromadb.PersistentClient`` — no external server
required. Collections are configured for cosine similarity
(``"hnsw:space": "cosine"``), and ``search()`` converts Chroma's returned
cosine *distance* into a similarity *score* via ``score = 1 - distance``
(valid specifically because every collection here is configured for the
cosine space).

Chroma's own ``add()``/``update()`` do **not** raise on duplicate/missing
ids — they silently no-op. Duplicate/not-found detection is therefore
implemented explicitly here, via a ``get()`` existence check before
delegating to Chroma, to honour the contract ``BaseVectorStore`` documents.

Persistence notes
-----------------
``chromadb.PersistentClient`` writes the SQLite index and HNSW segment
files to ``persist_directory`` (``/data/chroma`` in production — see
Dockerfile and ``.env.production.example``). The ``persist_directory``
**must** be backed by a persistent volume on Railway; without one, all
indexed vectors are lost on every redeploy/restart. The
``ChromaVectorStore.__init__`` method verifies the directory exists and is
writable at startup, and logs the number of existing collections so
operators can confirm a volume is correctly mounted (non-zero collections
after a fresh redeploy means the volume is intact).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb
from chromadb.errors import ChromaError

from app.retrieval.models.models import VectorDocument, VectorSearchMatch
from app.retrieval.vectorstore.base import BaseVectorStore
from app.retrieval.vectorstore.exceptions import (
    CollectionNotFoundError,
    DuplicateVectorError,
    VectorNotFoundError,
)
from app.utils.logging import get_logger

logger = get_logger(__name__)

_COSINE_SPACE_METADATA = {"hnsw:space": "cosine"}


class ChromaVectorStore(BaseVectorStore):
    """``BaseVectorStore`` implementation backed by a persistent ChromaDB client."""

    def __init__(self, persist_directory: Path | str) -> None:
        persist_path = Path(persist_directory)

        # ── Startup validation ────────────────────────────────────────────────
        # Verify the persist directory exists and is writable before handing
        # control to ChromaDB. A missing or read-only path means the volume
        # isn't mounted — fail loudly now rather than on the first write.
        try:
            persist_path.mkdir(parents=True, exist_ok=True)
            # Probe write access with a temporary file rather than just
            # checking the directory's permission bits, which can disagree
            # with effective permissions under some container user/group
            # configurations.
            probe = persist_path / ".write_probe"
            probe.touch()
            probe.unlink()
        except OSError as exc:
            raise RuntimeError(
                f"ChromaDB persist directory '{persist_path}' is not writable: {exc}. "
                "Ensure the path exists and is writable by the application user, "
                "and that a persistent volume is mounted at this path in production."
            ) from exc

        self._persist_directory = persist_path
        self._client = chromadb.PersistentClient(path=str(persist_path).replace("\\", "/"))

        # ── Recovery / warm-start logging ─────────────────────────────────────
        # Log how many collections already exist so operators can confirm the
        # volume is correctly mounted after a redeploy. Zero collections on a
        # system that should have data is a strong signal the volume is missing.
        try:
            existing = self._client.list_collections()
            collection_count = len(existing)
            collection_names = [c.name for c in existing]
        except ChromaError as exc:
            logger.warning(
                "chroma_vector_store.startup.list_collections_failed",
                persist_directory=str(persist_path),
                error=str(exc),
            )
            collection_count = 0
            collection_names = []

        logger.info(
            "chroma_vector_store.startup",
            persist_directory=str(persist_path),
            existing_collections=collection_count,
            collection_names=collection_names,
            message=(
                "ChromaDB initialised — persistent volume appears intact."
                if collection_count > 0
                else "ChromaDB initialised — no existing collections (fresh volume or first start)."
            ),
        )

    def create_collection(self, name: str) -> None:
        self._client.get_or_create_collection(name=name, metadata=_COSINE_SPACE_METADATA)

    def add_documents(self, collection_name: str, documents: list[VectorDocument]) -> None:
        if not documents:
            return
        collection = self._get_collection(collection_name)

        ids = [doc.id for doc in documents]
        existing = self._existing_ids(collection, ids)
        if existing:
            raise DuplicateVectorError(collection_name, existing)

        collection.add(
            ids=ids,
            embeddings=[doc.embedding for doc in documents],
            documents=[doc.text for doc in documents],
            metadatas=[_metadata_or_none(doc.metadata) for doc in documents],
        )

    def update_documents(self, collection_name: str, documents: list[VectorDocument]) -> None:
        if not documents:
            return
        collection = self._get_collection(collection_name)

        ids = [doc.id for doc in documents]
        existing = set(self._existing_ids(collection, ids))
        missing = [doc_id for doc_id in ids if doc_id not in existing]
        if missing:
            raise VectorNotFoundError(collection_name, missing)

        collection.update(
            ids=ids,
            embeddings=[doc.embedding for doc in documents],
            documents=[doc.text for doc in documents],
            metadatas=[_metadata_or_none(doc.metadata) for doc in documents],
        )

    def delete_documents(self, collection_name: str, ids: list[str]) -> None:
        if not ids:
            return
        collection = self._get_collection(collection_name)
        collection.delete(ids=ids)

    def search(
        self,
        collection_name: str,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[VectorSearchMatch]:
        collection = self._get_collection(collection_name)

        # ChromaDB raises if n_results > the number of items in the
        # collection. Cap top_k to the actual count so searches against
        # a freshly-created (empty or sparse) collection don't fail.
        actual_count = int(collection.count())
        if actual_count == 0:
            logger.debug(
                "chroma_vector_store.search.empty_collection",
                collection=collection_name,
            )
            return []
        capped_top_k = min(top_k, actual_count)

        result = collection.query(
            query_embeddings=[query_embedding],
            n_results=capped_top_k,
            where=_to_chroma_where(where),
        )

        ids = result["ids"][0] if result["ids"] else []
        documents = result["documents"][0] if result["documents"] else []
        metadatas = result["metadatas"][0] if result["metadatas"] else []
        distances = result["distances"][0] if result["distances"] else []

        return [
            VectorSearchMatch(id=doc_id, text=text, score=1.0 - distance, metadata=metadata or {})
            for doc_id, text, metadata, distance in zip(
                ids, documents, metadatas, distances, strict=True
            )
        ]

    def count(self, collection_name: str) -> int:
        return int(self._get_collection(collection_name).count())

    def get_ids(self, collection_name: str, ids: list[str]) -> set[str]:
        if not ids:
            return set()
        collection = self._get_collection(collection_name)
        return set(self._existing_ids(collection, ids))

    # ── Internals ────────────────────────────────────────────────────────────

    def _get_collection(self, name: str) -> Any:
        try:
            return self._client.get_collection(name=name)
        except ChromaError as exc:
            raise CollectionNotFoundError(name) from exc

    @staticmethod
    def _existing_ids(collection: Any, ids: list[str]) -> list[str]:
        if not ids:
            return []
        result = collection.get(ids=ids)
        return list(result["ids"])


def _metadata_or_none(metadata: dict[str, Any]) -> dict[str, Any] | None:
    """
    Chroma's ``add``/``update`` reject an empty (but non-``None``) metadata
    dict outright ("Expected metadata to be a non-empty dict"). A
    ``VectorDocument`` with no metadata set is entirely valid in this
    package's own model, so translate ``{}`` to ``None`` here rather than
    letting every caller need to know about this backend-specific quirk.
    """
    return dict(metadata) if metadata else None


def _to_chroma_where(where: dict[str, Any] | None) -> dict[str, Any] | None:
    """
    Translate a flat metadata-equality dict into Chroma's where-clause
    grammar, which requires exactly one top-level operator: a single
    key/value pair is passed through unchanged, but 2+ keys must be
    combined under ``{"$and": [...]}``.
    """
    if not where:
        return None
    if len(where) == 1:
        return dict(where)
    return {"$and": [{key: value} for key, value in where.items()]}
