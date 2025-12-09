"""
Intent Recognition

ML-based intent classification and entity extraction.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple, Set
from datetime import datetime
from enum import Enum
import re
import math


class IntentCategory(Enum):
    """High-level intent categories."""
    QUERY = "query"          # Data queries
    ACTION = "action"        # CRUD operations
    NAVIGATION = "navigation"  # Navigate UI
    SYSTEM = "system"        # System commands
    CONVERSATION = "conversation"  # Conversational
    UNKNOWN = "unknown"


@dataclass
class Intent:
    """A recognized intent."""
    name: str
    category: IntentCategory
    confidence: float
    parameters: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category.value,
            "confidence": self.confidence,
            "parameters": self.parameters,
        }


@dataclass
class Entity:
    """An extracted entity."""
    type: str
    value: str
    start: int
    end: int
    confidence: float = 1.0
    resolved_value: Optional[Any] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "value": self.value,
            "start": self.start,
            "end": self.end,
            "confidence": self.confidence,
            "resolved_value": self.resolved_value,
        }


@dataclass
class RecognitionResult:
    """Result of intent recognition."""
    text: str
    intents: List[Intent]
    entities: List[Entity]
    top_intent: Optional[Intent] = None
    confidence: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "intents": [i.to_dict() for i in self.intents],
            "entities": [e.to_dict() for e in self.entities],
            "top_intent": self.top_intent.to_dict() if self.top_intent else None,
            "confidence": self.confidence,
        }


class IntentRecognizer:
    """
    Recognizes intents and extracts entities from text.

    Uses pattern matching and simple ML techniques for
    intent classification and entity extraction.
    """

    def __init__(self):
        self._intents: Dict[str, Dict] = {}
        self._entity_patterns: Dict[str, List[re.Pattern]] = {}
        self._training_data: List[Tuple[str, str]] = []
        self._word_vectors: Dict[str, List[float]] = {}

        self._setup_default_intents()
        self._setup_entity_patterns()

    def _setup_default_intents(self) -> None:
        """Set up default intent patterns."""
        self._intents = {
            # Query intents
            "get_metrics": {
                "category": IntentCategory.QUERY,
                "patterns": [
                    r"show\s+(?:me\s+)?(\w+)",
                    r"what\s+(?:is|are)\s+(?:the\s+)?(\w+)",
                    r"get\s+(\w+)",
                    r"display\s+(\w+)",
                ],
                "examples": [
                    "show me sales",
                    "what are the metrics",
                    "get revenue",
                ],
            },
            "aggregate_data": {
                "category": IntentCategory.QUERY,
                "patterns": [
                    r"(?:total|sum|count|average)\s+(?:of\s+)?(\w+)",
                    r"how\s+many\s+(\w+)",
                    r"how\s+much\s+(\w+)",
                ],
                "examples": [
                    "total sales",
                    "how many orders",
                    "average revenue",
                ],
            },
            "compare_data": {
                "category": IntentCategory.QUERY,
                "patterns": [
                    r"compare\s+(\w+)\s+(?:to|with|and|vs)\s+(\w+)",
                    r"(\w+)\s+vs\s+(\w+)",
                    r"difference\s+between\s+(\w+)\s+and\s+(\w+)",
                ],
                "examples": [
                    "compare revenue to last month",
                    "sales vs budget",
                ],
            },
            "filter_data": {
                "category": IntentCategory.QUERY,
                "patterns": [
                    r"filter\s+(?:by\s+)?(\w+)",
                    r"only\s+show\s+(\w+)",
                    r"where\s+(\w+)\s+(?:is|=|equals)",
                ],
                "examples": [
                    "filter by region",
                    "only show active users",
                ],
            },
            "trend_analysis": {
                "category": IntentCategory.QUERY,
                "patterns": [
                    r"(?:trend|growth|change)\s+(?:of|in)\s+(\w+)",
                    r"(\w+)\s+over\s+time",
                    r"how\s+(?:has|is)\s+(\w+)\s+(?:changed|trending)",
                ],
                "examples": [
                    "trend of sales",
                    "revenue over time",
                ],
            },
            # Action intents
            "create_report": {
                "category": IntentCategory.ACTION,
                "patterns": [
                    r"create\s+(?:a\s+)?report",
                    r"generate\s+(?:a\s+)?report",
                    r"build\s+(?:a\s+)?report",
                ],
                "examples": [
                    "create a sales report",
                    "generate monthly report",
                ],
            },
            "export_data": {
                "category": IntentCategory.ACTION,
                "patterns": [
                    r"export\s+(?:to\s+)?(?:csv|excel|pdf)?",
                    r"download\s+(?:as\s+)?(?:csv|excel|pdf)?",
                ],
                "examples": [
                    "export to excel",
                    "download as csv",
                ],
            },
            "schedule_task": {
                "category": IntentCategory.ACTION,
                "patterns": [
                    r"schedule\s+(?:a\s+)?(\w+)",
                    r"set\s+up\s+(?:a\s+)?(\w+)",
                    r"automate\s+(\w+)",
                ],
                "examples": [
                    "schedule daily report",
                    "set up automated export",
                ],
            },
            # Navigation intents
            "go_to_dashboard": {
                "category": IntentCategory.NAVIGATION,
                "patterns": [
                    r"go\s+to\s+(?:the\s+)?(\w+)\s+dashboard",
                    r"open\s+(?:the\s+)?(\w+)\s+dashboard",
                    r"show\s+(?:the\s+)?(\w+)\s+dashboard",
                ],
                "examples": [
                    "go to sales dashboard",
                    "open analytics dashboard",
                ],
            },
            # System intents
            "help": {
                "category": IntentCategory.SYSTEM,
                "patterns": [
                    r"^help$",
                    r"how\s+(?:do|can)\s+i",
                    r"what\s+can\s+(?:you|i)\s+do",
                ],
                "examples": [
                    "help",
                    "how can I create a report",
                ],
            },
            "settings": {
                "category": IntentCategory.SYSTEM,
                "patterns": [
                    r"(?:change|update|modify)\s+settings",
                    r"preferences",
                    r"configure\s+(\w+)",
                ],
                "examples": [
                    "change settings",
                    "update preferences",
                ],
            },
            # Conversational intents
            "greeting": {
                "category": IntentCategory.CONVERSATION,
                "patterns": [
                    r"^(?:hi|hello|hey|good\s+(?:morning|afternoon|evening))$",
                ],
                "examples": [
                    "hello",
                    "hi",
                    "good morning",
                ],
            },
            "thanks": {
                "category": IntentCategory.CONVERSATION,
                "patterns": [
                    r"^(?:thanks|thank\s+you|thx)$",
                ],
                "examples": [
                    "thanks",
                    "thank you",
                ],
            },
        }

    def _setup_entity_patterns(self) -> None:
        """Set up entity extraction patterns."""
        self._entity_patterns = {
            "date": [
                re.compile(r'\b(\d{4}-\d{2}-\d{2})\b'),
                re.compile(r'\b(\d{1,2}/\d{1,2}/\d{2,4})\b'),
                re.compile(r'\b(today|yesterday|tomorrow)\b', re.IGNORECASE),
                re.compile(r'\b(last|this|next)\s+(week|month|year|quarter)\b', re.IGNORECASE),
            ],
            "number": [
                re.compile(r'\b(\d+(?:\.\d+)?)\b'),
                re.compile(r'\$(\d+(?:,\d{3})*(?:\.\d{2})?)\b'),
            ],
            "percentage": [
                re.compile(r'(\d+(?:\.\d+)?)\s*%'),
            ],
            "time_period": [
                re.compile(r'\b(daily|weekly|monthly|quarterly|yearly)\b', re.IGNORECASE),
                re.compile(r'\blast\s+(\d+)\s+(days?|weeks?|months?|years?)\b', re.IGNORECASE),
            ],
            "comparison_operator": [
                re.compile(r'\b(greater|more|higher|above|over)\s+than\b', re.IGNORECASE),
                re.compile(r'\b(less|fewer|lower|below|under)\s+than\b', re.IGNORECASE),
                re.compile(r'\b(equal|equals|same\s+as)\b', re.IGNORECASE),
            ],
            "aggregation": [
                re.compile(r'\b(sum|total|count|average|avg|mean|max|min|median)\b', re.IGNORECASE),
            ],
            "format": [
                re.compile(r'\b(csv|excel|pdf|json|html)\b', re.IGNORECASE),
            ],
        }

    def recognize(self, text: str) -> RecognitionResult:
        """Recognize intents and entities from text."""
        text = text.strip()
        normalized = text.lower()

        # Extract entities
        entities = self._extract_entities(text)

        # Classify intents
        intents = self._classify_intents(normalized, entities)

        # Get top intent
        top_intent = intents[0] if intents else None

        return RecognitionResult(
            text=text,
            intents=intents,
            entities=entities,
            top_intent=top_intent,
            confidence=top_intent.confidence if top_intent else 0.0
        )

    def _classify_intents(
        self,
        text: str,
        entities: List[Entity]
    ) -> List[Intent]:
        """Classify text into intents."""
        intent_scores: Dict[str, float] = {}

        for intent_name, intent_data in self._intents.items():
            score = 0.0

            # Pattern matching
            for pattern in intent_data.get("patterns", []):
                if re.search(pattern, text, re.IGNORECASE):
                    score += 1.0

            # Example similarity (simplified)
            for example in intent_data.get("examples", []):
                similarity = self._text_similarity(text, example.lower())
                score += similarity * 0.5

            if score > 0:
                intent_scores[intent_name] = score

        # Normalize scores
        total = sum(intent_scores.values()) or 1
        intents = [
            Intent(
                name=name,
                category=self._intents[name]["category"],
                confidence=score / total,
                parameters=self._extract_intent_parameters(text, name)
            )
            for name, score in sorted(
                intent_scores.items(),
                key=lambda x: x[1],
                reverse=True
            )
        ]

        # Add fallback if no intents found
        if not intents:
            intents.append(Intent(
                name="unknown",
                category=IntentCategory.UNKNOWN,
                confidence=0.5
            ))

        return intents

    def _extract_entities(self, text: str) -> List[Entity]:
        """Extract entities from text."""
        entities = []

        for entity_type, patterns in self._entity_patterns.items():
            for pattern in patterns:
                for match in pattern.finditer(text):
                    entities.append(Entity(
                        type=entity_type,
                        value=match.group(0),
                        start=match.start(),
                        end=match.end(),
                        confidence=0.9
                    ))

        # Remove overlapping entities (keep highest confidence)
        entities = self._dedupe_entities(entities)

        return entities

    def _dedupe_entities(self, entities: List[Entity]) -> List[Entity]:
        """Remove overlapping entities."""
        if not entities:
            return entities

        # Sort by start position, then by confidence
        entities.sort(key=lambda e: (e.start, -e.confidence))

        result = []
        last_end = -1

        for entity in entities:
            if entity.start >= last_end:
                result.append(entity)
                last_end = entity.end

        return result

    def _extract_intent_parameters(
        self,
        text: str,
        intent_name: str
    ) -> Dict[str, Any]:
        """Extract parameters specific to an intent."""
        params = {}

        intent_data = self._intents.get(intent_name, {})
        for pattern in intent_data.get("patterns", []):
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                for i, group in enumerate(groups):
                    if group:
                        params[f"param_{i}"] = group

        return params

    def _text_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts."""
        # Simple word overlap similarity
        words1 = set(text1.split())
        words2 = set(text2.split())

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        return len(intersection) / len(union)

    def add_intent(
        self,
        name: str,
        category: IntentCategory,
        patterns: List[str],
        examples: Optional[List[str]] = None
    ) -> None:
        """Add a custom intent."""
        self._intents[name] = {
            "category": category,
            "patterns": patterns,
            "examples": examples or [],
        }

    def add_entity_pattern(
        self,
        entity_type: str,
        pattern: str
    ) -> None:
        """Add a custom entity pattern."""
        if entity_type not in self._entity_patterns:
            self._entity_patterns[entity_type] = []

        self._entity_patterns[entity_type].append(
            re.compile(pattern, re.IGNORECASE)
        )

    def train(self, examples: List[Tuple[str, str]]) -> None:
        """Train on labeled examples."""
        self._training_data.extend(examples)

        # Update word vectors (simplified)
        for text, intent in examples:
            words = text.lower().split()
            for word in words:
                if word not in self._word_vectors:
                    self._word_vectors[word] = [0.0] * len(self._intents)

                if intent in self._intents:
                    intent_idx = list(self._intents.keys()).index(intent)
                    self._word_vectors[word][intent_idx] += 1.0

    def get_suggestions(self, partial_text: str) -> List[str]:
        """Get autocomplete suggestions."""
        suggestions = []

        # Find matching examples
        for intent_name, intent_data in self._intents.items():
            for example in intent_data.get("examples", []):
                if example.lower().startswith(partial_text.lower()):
                    suggestions.append(example)

        return suggestions[:5]


# Global recognizer instance
intent_recognizer = IntentRecognizer()
