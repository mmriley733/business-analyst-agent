"""
Natural Language Interface

Natural language query processing and intent recognition.
"""

from .query_processor import (
    QueryProcessor,
    ParsedQuery,
    QueryIntent,
    QueryContext,
)

from .intent_recognition import (
    IntentRecognizer,
    Intent,
    IntentCategory,
    Entity,
)

from .response_generator import (
    ResponseGenerator,
    Response,
    ResponseType,
    ResponseFormatter,
)

from .conversation import (
    ConversationManager,
    ConversationState,
    Turn,
    ConversationContext,
)

__all__ = [
    # Query Processing
    "QueryProcessor",
    "ParsedQuery",
    "QueryIntent",
    "QueryContext",
    # Intent Recognition
    "IntentRecognizer",
    "Intent",
    "IntentCategory",
    "Entity",
    # Response Generation
    "ResponseGenerator",
    "Response",
    "ResponseType",
    "ResponseFormatter",
    # Conversation
    "ConversationManager",
    "ConversationState",
    "Turn",
    "ConversationContext",
]
