"""
api.v1.schemas — public re-exports.
"""

from app.api.v1.schemas.admin import HealthResponseData, StatisticsResponseData
from app.api.v1.schemas.chat import (
    CBTGenerateRequest,
    CBTGenerateResponseData,
    ChatRequest,
    ChatResponseData,
    ChatStreamRequest,
    LessonRequest,
    LessonResponseData,
    QuestionRequest,
    QuestionResponseData,
    RevisionRequest,
    RevisionResponseData,
)
from app.api.v1.schemas.evaluation import EvaluationRequest, EvaluationResponseData
from app.api.v1.schemas.knowledge import (
    KnowledgeDetailResponseData,
    KnowledgeListItem,
    KnowledgeProcessRequest,
    KnowledgeProcessResponseData,
    KnowledgeUploadResponseData,
)
from app.api.v1.schemas.search import (
    SearchRequest,
    SearchResponseData,
    SearchResultItem,
    SemanticSearchRequest,
)

__all__ = [
    "ChatRequest",
    "ChatResponseData",
    "ChatStreamRequest",
    "QuestionRequest",
    "QuestionResponseData",
    "CBTGenerateRequest",
    "CBTGenerateResponseData",
    "RevisionRequest",
    "RevisionResponseData",
    "LessonRequest",
    "LessonResponseData",
    "KnowledgeUploadResponseData",
    "KnowledgeProcessRequest",
    "KnowledgeProcessResponseData",
    "KnowledgeListItem",
    "KnowledgeDetailResponseData",
    "SearchRequest",
    "SemanticSearchRequest",
    "SearchResultItem",
    "SearchResponseData",
    "EvaluationRequest",
    "EvaluationResponseData",
    "HealthResponseData",
    "StatisticsResponseData",
]
