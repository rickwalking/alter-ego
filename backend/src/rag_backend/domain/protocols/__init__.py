"""Domain protocols (interfaces) using Python's typing.Protocol.

These protocols define contracts that infrastructure implementations must fulfill.
Using Protocols instead of abstract classes allows for more flexible, decoupled design.
"""

from rag_backend.domain.protocols.ai import (
    Agent,
    DocumentProcessor,
    EmptyLLMResponseError,
    LlmCallTrace,
    LLMService,
)
from rag_backend.domain.protocols.carousel import (
    CarouselExportService,
    CarouselRefinementService,
    CoverImageEditor,
    EditingImageService,
    ExportConfig,
    ImageGenerationService,
    ImageStyleStrategy,
    PageDetailsTool,
    PageReadingTool,
    ResearchEnrichmentParams,
    ResearchTool,
    SlideLayoutStrategy,
    StrategyNotFoundError,
)
from rag_backend.domain.protocols.repositories import (
    CarouselRepository,
    ConversationRepository,
    DocumentRepository,
    MessageRepository,
    UserRepository,
)
from rag_backend.domain.protocols.social import PublishResult, SocialPublisher
from rag_backend.domain.protocols.vector import EmbeddingService, Retriever, VectorStore
from rag_backend.domain.protocols.workflow_timeout import StuckWorkflowAutoRejector

__all__ = [
    "Agent",
    "CarouselExportService",
    "CarouselRefinementService",
    "CarouselRepository",
    "ConversationRepository",
    "CoverImageEditor",
    "DocumentProcessor",
    "DocumentRepository",
    "EditingImageService",
    "EmbeddingService",
    "EmptyLLMResponseError",
    "ExportConfig",
    "ImageGenerationService",
    "ImageStyleStrategy",
    "LLMService",
    "LlmCallTrace",
    "MessageRepository",
    "PageDetailsTool",
    "PageReadingTool",
    "PublishResult",
    "ResearchEnrichmentParams",
    "ResearchTool",
    "Retriever",
    "SlideLayoutStrategy",
    "SocialPublisher",
    "StrategyNotFoundError",
    "StuckWorkflowAutoRejector",
    "UserRepository",
    "VectorStore",
]
