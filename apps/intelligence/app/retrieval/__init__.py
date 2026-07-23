"""
app.retrieval — the UEIE Retrieval Layer.

Student question -> embedding generation -> vector similarity search ->
top-k Canonical Knowledge Objects. No LLM is called anywhere in this
package, no answers are generated — see ``README.md`` for the full
architecture.

Usage::

    from app.retrieval import RetrievalService, RetrievalQuery
    from app.retrieval.embeddings import SentenceTransformerEmbeddingProvider
    from app.retrieval.vectorstore import ChromaVectorStore
    from app.knowledge.repository import InMemoryKnowledgeRepository

    service = RetrievalService(
        embedding_provider=SentenceTransformerEmbeddingProvider(),
        vector_store=ChromaVectorStore("datasets/chroma"),
        knowledge_repository=InMemoryKnowledgeRepository(),
    )
    service.index_many(ckos)
    result = service.retrieve(RetrievalQuery(text="What is a fraction?", top_k=3))
"""

from app.retrieval.models.models import (
    EmbeddingResult,
    RetrievalQuery,
    RetrievalResult,
    RetrievedItem,
    VectorDocument,
    VectorSearchMatch,
)
from app.retrieval.retriever.retriever import Retriever
from app.retrieval.services.retrieval_service import (
    DEFAULT_COLLECTION_NAME,
    RetrievalService,
    cko_to_metadata,
)

__all__ = [
    "RetrievalService",
    "Retriever",
    "RetrievalQuery",
    "RetrievalResult",
    "RetrievedItem",
    "EmbeddingResult",
    "VectorDocument",
    "VectorSearchMatch",
    "DEFAULT_COLLECTION_NAME",
    "cko_to_metadata",
]
