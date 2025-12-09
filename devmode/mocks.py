"""
Mock Services
Owner: Dev (Coder Agent)

Mock implementations for local development.
"""

import asyncio
import random
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class MockLLM:
    """
    Mock LLM for local development.

    Generates realistic-looking responses without calling actual LLM APIs.
    """

    # Template responses by task type
    RESPONSE_TEMPLATES = {
        "research": [
            "Based on my research, I found the following key points:\n"
            "1. {topic} has been growing rapidly in recent years\n"
            "2. Key players include major technology companies\n"
            "3. The market is expected to reach $X billion by 2025\n"
            "4. Main challenges include regulation and adoption\n"
            "5. Opportunities exist in emerging markets",

            "After analyzing the available data on {topic}:\n"
            "- Current state: Developing\n"
            "- Key trends: AI integration, automation\n"
            "- Risks: Competition, market saturation\n"
            "- Recommendations: Focus on differentiation",
        ],
        "write": [
            "# {topic}\n\n"
            "## Introduction\n"
            "This document provides an overview of {topic}.\n\n"
            "## Key Points\n"
            "- Point 1: Important consideration\n"
            "- Point 2: Critical factor\n"
            "- Point 3: Strategic recommendation\n\n"
            "## Conclusion\n"
            "In summary, {topic} represents a significant opportunity.",

            "## Summary Report\n\n"
            "{topic} analysis complete.\n\n"
            "### Findings\n"
            "The analysis reveals several important insights...\n\n"
            "### Recommendations\n"
            "Based on the findings, we recommend...",
        ],
        "code": [
            "```python\n"
            "def process_{topic}(data):\n"
            "    \"\"\"Process {topic} data.\"\"\"\n"
            "    result = []\n"
            "    for item in data:\n"
            "        processed = transform(item)\n"
            "        result.append(processed)\n"
            "    return result\n"
            "```",

            "```javascript\n"
            "async function handle{Topic}(request) {{\n"
            "  const data = await fetch(request.url);\n"
            "  const result = process(data);\n"
            "  return {{ success: true, data: result }};\n"
            "}}\n"
            "```",
        ],
        "review": [
            "## Code Review\n\n"
            "### Summary\n"
            "Overall, the code is well-structured.\n\n"
            "### Issues Found\n"
            "1. Minor: Variable naming could be improved\n"
            "2. Suggestion: Consider adding error handling\n\n"
            "### Approval Status\n"
            "Approved with minor suggestions.",
        ],
        "default": [
            "Task completed successfully.\n\n"
            "Results:\n"
            "- Processed input data\n"
            "- Generated output\n"
            "- Validated results\n\n"
            "No errors encountered.",
        ],
    }

    def __init__(self, latency_range: tuple = (0.1, 0.5)):
        self.latency_range = latency_range
        self._call_count = 0

    async def complete(
        self,
        prompt: str,
        model: str = "claude-3-sonnet",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> Dict[str, Any]:
        """Generate a mock completion."""
        self._call_count += 1

        # Simulate latency
        latency = random.uniform(*self.latency_range)
        await asyncio.sleep(latency)

        # Determine task type from prompt
        task_type = self._detect_task_type(prompt)
        topic = self._extract_topic(prompt)

        # Generate response
        templates = self.RESPONSE_TEMPLATES.get(
            task_type,
            self.RESPONSE_TEMPLATES["default"],
        )
        template = random.choice(templates)
        content = template.format(
            topic=topic,
            Topic=topic.title() if topic else "Data",
        )

        # Calculate mock token usage
        prompt_tokens = len(prompt.split())
        completion_tokens = len(content.split())

        return {
            "id": f"mock-{uuid.uuid4()}",
            "model": model,
            "content": content,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
            "latency_ms": latency * 1000,
        }

    def _detect_task_type(self, prompt: str) -> str:
        """Detect task type from prompt."""
        prompt_lower = prompt.lower()

        if any(w in prompt_lower for w in ["research", "analyze", "find", "investigate"]):
            return "research"
        if any(w in prompt_lower for w in ["write", "draft", "compose", "create document"]):
            return "write"
        if any(w in prompt_lower for w in ["code", "implement", "function", "program"]):
            return "code"
        if any(w in prompt_lower for w in ["review", "check", "validate", "inspect"]):
            return "review"

        return "default"

    def _extract_topic(self, prompt: str) -> str:
        """Extract topic from prompt."""
        # Simple heuristic: take first noun phrase after common verbs
        words = prompt.split()

        for i, word in enumerate(words):
            if word.lower() in ["about", "on", "for", "regarding", "concerning"]:
                if i + 1 < len(words):
                    # Take next few words as topic
                    return " ".join(words[i + 1:i + 4])

        # Fallback: use first few significant words
        return " ".join(w for w in words[:5] if len(w) > 3)


class MockAgent:
    """
    Mock agent for local development.

    Simulates agent behavior without actual LLM calls.
    """

    AGENT_BEHAVIORS = {
        "researcher": {
            "tasks": ["research", "analyze", "investigate"],
            "output_type": "report",
        },
        "writer": {
            "tasks": ["write", "draft", "compose"],
            "output_type": "document",
        },
        "coder": {
            "tasks": ["implement", "code", "develop"],
            "output_type": "code",
        },
        "reviewer": {
            "tasks": ["review", "check", "validate"],
            "output_type": "feedback",
        },
        "planner": {
            "tasks": ["plan", "design", "architect"],
            "output_type": "plan",
        },
        "executor": {
            "tasks": ["execute", "run", "perform"],
            "output_type": "result",
        },
    }

    def __init__(self, agent_type: str = "custom"):
        self.agent_type = agent_type
        self._llm = MockLLM()

    async def execute(self, task: str) -> Dict[str, Any]:
        """Execute a task."""
        behavior = self.AGENT_BEHAVIORS.get(
            self.agent_type,
            {"tasks": ["process"], "output_type": "result"},
        )

        # Generate response
        response = await self._llm.complete(task)

        return {
            "agent_type": self.agent_type,
            "task": task[:100],
            "output": response["content"],
            "output_type": behavior["output_type"],
            "token_usage": response["usage"],
            "execution_time_ms": response["latency_ms"],
        }


class MockStorage:
    """
    Mock storage for local development.

    In-memory storage with persistence simulation.
    """

    def __init__(self):
        self._data: Dict[str, Dict[str, Any]] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}

    async def get(self, collection: str, key: str) -> Optional[Any]:
        """Get a value."""
        if collection not in self._data:
            return None
        return self._data[collection].get(key)

    async def set(
        self,
        collection: str,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> None:
        """Set a value."""
        if collection not in self._data:
            self._data[collection] = {}
            self._metadata[collection] = {}

        self._data[collection][key] = value
        self._metadata[collection][key] = {
            "created_at": datetime.utcnow().isoformat(),
            "ttl": ttl,
        }

    async def delete(self, collection: str, key: str) -> bool:
        """Delete a value."""
        if collection in self._data and key in self._data[collection]:
            del self._data[collection][key]
            del self._metadata[collection][key]
            return True
        return False

    async def list(
        self,
        collection: str,
        prefix: Optional[str] = None,
    ) -> List[str]:
        """List keys in a collection."""
        if collection not in self._data:
            return []

        keys = list(self._data[collection].keys())

        if prefix:
            keys = [k for k in keys if k.startswith(prefix)]

        return keys

    async def query(
        self,
        collection: str,
        filter: Optional[Dict[str, Any]] = None,
    ) -> List[Any]:
        """Query values in a collection."""
        if collection not in self._data:
            return []

        values = list(self._data[collection].values())

        if filter:
            filtered = []
            for value in values:
                if isinstance(value, dict):
                    matches = all(
                        value.get(k) == v
                        for k, v in filter.items()
                    )
                    if matches:
                        filtered.append(value)
            return filtered

        return values

    def clear(self, collection: Optional[str] = None):
        """Clear storage."""
        if collection:
            self._data.pop(collection, None)
            self._metadata.pop(collection, None)
        else:
            self._data.clear()
            self._metadata.clear()

    def stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        return {
            "collections": len(self._data),
            "total_keys": sum(len(c) for c in self._data.values()),
            "collections_detail": {
                name: len(data)
                for name, data in self._data.items()
            },
        }


class MockWebhook:
    """
    Mock webhook for local development.

    Records webhook calls for testing.
    """

    def __init__(self):
        self._calls: List[Dict[str, Any]] = []

    async def send(
        self,
        url: str,
        event_type: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Send a mock webhook."""
        call = {
            "id": str(uuid.uuid4()),
            "url": url,
            "event_type": event_type,
            "payload": payload,
            "timestamp": datetime.utcnow().isoformat(),
            "status": "delivered",
        }
        self._calls.append(call)

        logger.info(f"Mock webhook sent to {url}: {event_type}")

        return call

    def get_calls(self, event_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get recorded webhook calls."""
        if event_type:
            return [c for c in self._calls if c["event_type"] == event_type]
        return self._calls

    def clear(self):
        """Clear recorded calls."""
        self._calls.clear()
