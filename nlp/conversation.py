"""
Conversation Manager

Multi-turn conversation handling and context management.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import uuid


class ConversationState(Enum):
    """State of a conversation."""
    ACTIVE = "active"
    WAITING_INPUT = "waiting_input"
    WAITING_CONFIRMATION = "waiting_confirmation"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class TurnType(Enum):
    """Type of conversation turn."""
    USER = "user"
    SYSTEM = "system"
    ERROR = "error"
    CLARIFICATION = "clarification"


@dataclass
class Turn:
    """A single turn in a conversation."""
    id: str
    turn_type: TurnType
    content: str

    # NLU results
    intent: Optional[str] = None
    entities: List[Dict[str, Any]] = field(default_factory=list)

    # Response data
    response_data: Optional[Any] = None

    # Timing
    timestamp: datetime = field(default_factory=datetime.now)
    processing_time_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.turn_type.value,
            "content": self.content,
            "intent": self.intent,
            "entities": self.entities,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class ConversationContext:
    """Context maintained across conversation turns."""
    # Current focus
    current_topic: Optional[str] = None
    current_metric: Optional[str] = None
    current_entity: Optional[str] = None

    # Time context
    time_frame: Optional[str] = None
    time_start: Optional[datetime] = None
    time_end: Optional[datetime] = None

    # Filters
    active_filters: Dict[str, Any] = field(default_factory=dict)

    # Referenced entities
    referenced_entities: List[Dict[str, Any]] = field(default_factory=list)

    # Preferences
    preferred_format: str = "text"
    language: str = "en"

    # Session data
    session_data: Dict[str, Any] = field(default_factory=dict)

    def update_from_turn(self, turn: Turn) -> None:
        """Update context from a turn."""
        # Extract entities and update context
        for entity in turn.entities:
            entity_type = entity.get("type")
            value = entity.get("value")

            if entity_type == "metric":
                self.current_metric = value
            elif entity_type == "time_period":
                self.time_frame = value
            elif entity_type in ("dimension", "entity"):
                self.current_entity = value

            # Keep track of all referenced entities
            self.referenced_entities.append(entity)
            if len(self.referenced_entities) > 20:
                self.referenced_entities = self.referenced_entities[-20:]

    def get_pronoun_reference(self, pronoun: str) -> Optional[str]:
        """Resolve pronoun to referenced entity."""
        pronouns_map = {
            "it": ["metric", "entity"],
            "they": ["entity", "dimension"],
            "that": ["metric", "entity"],
            "this": ["metric", "entity"],
        }

        if pronoun.lower() not in pronouns_map:
            return None

        target_types = pronouns_map[pronoun.lower()]

        # Find most recent matching entity
        for entity in reversed(self.referenced_entities):
            if entity.get("type") in target_types:
                return entity.get("value")

        return None


@dataclass
class Conversation:
    """A complete conversation session."""
    id: str
    user_id: Optional[str] = None

    # State
    state: ConversationState = ConversationState.ACTIVE

    # Context
    context: ConversationContext = field(default_factory=ConversationContext)

    # History
    turns: List[Turn] = field(default_factory=list)

    # Timestamps
    started_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    ended_at: Optional[datetime] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_turn(self, turn: Turn) -> None:
        """Add a turn to the conversation."""
        self.turns.append(turn)
        self.last_activity = datetime.now()
        self.context.update_from_turn(turn)

    def get_recent_turns(self, count: int = 5) -> List[Turn]:
        """Get recent turns."""
        return self.turns[-count:]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "state": self.state.value,
            "turns": [t.to_dict() for t in self.turns],
            "started_at": self.started_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
        }


class ConversationManager:
    """
    Manages multi-turn conversations.

    Features:
    - Context management
    - Turn handling
    - Reference resolution
    - Conversation history
    """

    def __init__(
        self,
        query_processor=None,
        intent_recognizer=None,
        response_generator=None,
        session_timeout_minutes: int = 30
    ):
        self.query_processor = query_processor
        self.intent_recognizer = intent_recognizer
        self.response_generator = response_generator
        self.session_timeout = timedelta(minutes=session_timeout_minutes)

        self._conversations: Dict[str, Conversation] = {}
        self._handlers: Dict[str, Callable] = {}

    def create_conversation(
        self,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Conversation:
        """Create a new conversation."""
        conversation = Conversation(
            id=str(uuid.uuid4()),
            user_id=user_id,
            metadata=metadata or {}
        )

        self._conversations[conversation.id] = conversation
        return conversation

    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """Get a conversation by ID."""
        conversation = self._conversations.get(conversation_id)

        if conversation:
            # Check if expired
            if datetime.now() - conversation.last_activity > self.session_timeout:
                conversation.state = ConversationState.ABANDONED
                conversation.ended_at = datetime.now()

        return conversation

    def get_or_create_conversation(
        self,
        user_id: str
    ) -> Conversation:
        """Get existing active conversation or create new one."""
        # Find active conversation for user
        for conv in self._conversations.values():
            if (conv.user_id == user_id and
                conv.state == ConversationState.ACTIVE and
                datetime.now() - conv.last_activity < self.session_timeout):
                return conv

        # Create new conversation
        return self.create_conversation(user_id)

    async def process_input(
        self,
        conversation_id: str,
        user_input: str
    ) -> Turn:
        """Process user input and generate response."""
        import time
        start_time = time.time()

        conversation = self.get_conversation(conversation_id)
        if not conversation:
            raise ValueError(f"Conversation not found: {conversation_id}")

        # Create user turn
        user_turn = Turn(
            id=str(uuid.uuid4()),
            turn_type=TurnType.USER,
            content=user_input
        )

        # Resolve references in input
        resolved_input = self._resolve_references(user_input, conversation.context)

        # Process with NLU
        if self.intent_recognizer:
            result = self.intent_recognizer.recognize(resolved_input)
            user_turn.intent = result.top_intent.name if result.top_intent else None
            user_turn.entities = [e.to_dict() for e in result.entities]

        # Add user turn
        conversation.add_turn(user_turn)

        # Generate response
        response_turn = await self._generate_response(
            conversation,
            user_turn,
            resolved_input
        )

        response_turn.processing_time_ms = (time.time() - start_time) * 1000

        # Add response turn
        conversation.add_turn(response_turn)

        return response_turn

    def _resolve_references(
        self,
        text: str,
        context: ConversationContext
    ) -> str:
        """Resolve pronouns and references in text."""
        # Common pronouns
        pronouns = ["it", "they", "that", "this", "those", "these"]

        resolved = text
        for pronoun in pronouns:
            pattern_word = r'\b' + pronoun + r'\b'
            import re
            if re.search(pattern_word, text, re.IGNORECASE):
                reference = context.get_pronoun_reference(pronoun)
                if reference:
                    resolved = re.sub(
                        pattern_word,
                        reference,
                        resolved,
                        flags=re.IGNORECASE
                    )

        return resolved

    async def _generate_response(
        self,
        conversation: Conversation,
        user_turn: Turn,
        resolved_input: str
    ) -> Turn:
        """Generate response for user turn."""
        # Check for special intents
        intent = user_turn.intent

        # Handle greetings
        if intent == "greeting":
            if self.response_generator:
                response = self.response_generator.generate_greeting()
                return Turn(
                    id=str(uuid.uuid4()),
                    turn_type=TurnType.SYSTEM,
                    content=response.text
                )

        # Handle help
        if intent == "help":
            return Turn(
                id=str(uuid.uuid4()),
                turn_type=TurnType.SYSTEM,
                content=self._get_help_text()
            )

        # Handle clarification needed
        if conversation.state == ConversationState.WAITING_INPUT:
            return await self._handle_clarification_response(
                conversation,
                user_turn
            )

        # Process query
        if self.query_processor:
            parsed = self.query_processor.process(resolved_input)

            # Check if clarification needed
            if self._needs_clarification(parsed):
                conversation.state = ConversationState.WAITING_INPUT
                return self._request_clarification(parsed)

            # Execute query and generate response
            response_data = await self._execute_query(parsed)
            response_text = self._format_response(parsed, response_data)

            return Turn(
                id=str(uuid.uuid4()),
                turn_type=TurnType.SYSTEM,
                content=response_text,
                response_data=response_data
            )

        # Default response
        return Turn(
            id=str(uuid.uuid4()),
            turn_type=TurnType.SYSTEM,
            content="I'm not sure how to help with that. Could you rephrase your question?"
        )

    def _needs_clarification(self, parsed) -> bool:
        """Check if parsed query needs clarification."""
        # Check for low confidence
        if parsed.intent_confidence < 0.5:
            return True

        # Check for ambiguous entities
        # (simplified - in production, would check against domain)

        return False

    def _request_clarification(self, parsed) -> Turn:
        """Request clarification from user."""
        if parsed.intent_confidence < 0.5:
            content = "I'm not sure what you're looking for. Could you be more specific?"
        else:
            content = "I need a bit more information to help you. What specifically would you like to know?"

        return Turn(
            id=str(uuid.uuid4()),
            turn_type=TurnType.CLARIFICATION,
            content=content
        )

    async def _handle_clarification_response(
        self,
        conversation: Conversation,
        turn: Turn
    ) -> Turn:
        """Handle response to clarification request."""
        conversation.state = ConversationState.ACTIVE

        # Re-process with additional context
        # In production, would combine with previous turn

        return Turn(
            id=str(uuid.uuid4()),
            turn_type=TurnType.SYSTEM,
            content="Thanks for clarifying. Let me look that up for you."
        )

    async def _execute_query(self, parsed) -> Any:
        """Execute a parsed query."""
        # In production, would execute against database
        # For now, return mock data
        return {
            "value": 12500,
            "previous": 11000,
            "change": 13.6,
        }

    def _format_response(self, parsed, data: Any) -> str:
        """Format query results as natural language."""
        if self.response_generator and data:
            if "value" in data:
                response = self.response_generator.generate_metric_response(
                    metric_name=parsed.entities[0].name if parsed.entities else "result",
                    value=data.get("value", 0),
                    previous_value=data.get("previous"),
                )
                return response.text

        return "Here are your results."

    def _get_help_text(self) -> str:
        """Get help text."""
        return """I can help you with:
- Viewing metrics and KPIs (e.g., "Show me sales")
- Comparing data (e.g., "Compare revenue this month vs last month")
- Analyzing trends (e.g., "What's the trend in orders?")
- Filtering data (e.g., "Show orders for region North")
- Creating reports (e.g., "Generate a sales report")

Just ask a question in plain language!"""

    def register_handler(
        self,
        intent: str,
        handler: Callable
    ) -> None:
        """Register a handler for an intent."""
        self._handlers[intent] = handler

    def end_conversation(self, conversation_id: str) -> None:
        """End a conversation."""
        conversation = self._conversations.get(conversation_id)
        if conversation:
            conversation.state = ConversationState.COMPLETED
            conversation.ended_at = datetime.now()

    def get_history(
        self,
        user_id: str,
        limit: int = 10
    ) -> List[Conversation]:
        """Get conversation history for a user."""
        conversations = [
            conv for conv in self._conversations.values()
            if conv.user_id == user_id
        ]

        conversations.sort(key=lambda c: c.started_at, reverse=True)
        return conversations[:limit]

    def cleanup_old_conversations(
        self,
        max_age_hours: int = 24
    ) -> int:
        """Clean up old conversations."""
        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        removed = 0

        for conv_id in list(self._conversations.keys()):
            conv = self._conversations[conv_id]
            if conv.last_activity < cutoff:
                del self._conversations[conv_id]
                removed += 1

        return removed


# Global conversation manager
conversation_manager = ConversationManager()
