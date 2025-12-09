"""
Cache Invalidation

Strategies and patterns for cache invalidation.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Callable
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import re


class InvalidationType(Enum):
    """Types of cache invalidation."""
    TIME_BASED = "time_based"
    EVENT_BASED = "event_based"
    DEPENDENCY_BASED = "dependency_based"
    PATTERN_BASED = "pattern_based"
    MANUAL = "manual"


@dataclass
class InvalidationEvent:
    """An event that triggers invalidation."""
    event_type: str
    source: str
    keys: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    patterns: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class InvalidationRule:
    """A rule for cache invalidation."""
    id: str
    name: str
    invalidation_type: InvalidationType

    # Triggers
    event_types: List[str] = field(default_factory=list)
    schedule: Optional[str] = None  # Cron expression

    # Targets
    key_patterns: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)

    # Options
    enabled: bool = True
    cascade: bool = False  # Invalidate dependencies too
    delay_seconds: int = 0  # Delay before invalidation


class InvalidationStrategy(ABC):
    """Base class for invalidation strategies."""

    @abstractmethod
    async def should_invalidate(self, key: str, entry_metadata: Dict) -> bool:
        """Check if entry should be invalidated."""
        pass

    @abstractmethod
    async def get_keys_to_invalidate(self, event: InvalidationEvent) -> List[str]:
        """Get keys to invalidate for an event."""
        pass


class TimeBasedInvalidation(InvalidationStrategy):
    """
    Time-based cache invalidation.

    Invalidates entries based on TTL, max age, or scheduled times.
    """

    def __init__(
        self,
        default_ttl_seconds: int = 300,
        max_age_seconds: Optional[int] = None,
        stale_while_revalidate_seconds: int = 60
    ):
        self.default_ttl = timedelta(seconds=default_ttl_seconds)
        self.max_age = timedelta(seconds=max_age_seconds) if max_age_seconds else None
        self.stale_while_revalidate = timedelta(seconds=stale_while_revalidate_seconds)

    async def should_invalidate(self, key: str, entry_metadata: Dict) -> bool:
        now = datetime.now()

        # Check explicit expiry
        expires_at = entry_metadata.get("expires_at")
        if expires_at and now > expires_at:
            return True

        # Check max age
        created_at = entry_metadata.get("created_at")
        if created_at and self.max_age:
            if now - created_at > self.max_age:
                return True

        return False

    async def get_keys_to_invalidate(self, event: InvalidationEvent) -> List[str]:
        # Time-based doesn't respond to events
        return []

    def is_stale(self, entry_metadata: Dict) -> bool:
        """Check if entry is stale but usable."""
        expires_at = entry_metadata.get("expires_at")
        if not expires_at:
            return False

        now = datetime.now()
        if now > expires_at:
            # Beyond TTL, check if still in stale window
            stale_until = expires_at + self.stale_while_revalidate
            return now <= stale_until

        return False


class EventBasedInvalidation(InvalidationStrategy):
    """
    Event-based cache invalidation.

    Invalidates entries when specific events occur (e.g., data updates).
    """

    def __init__(self):
        self._event_handlers: Dict[str, List[Callable]] = {}
        self._key_mappings: Dict[str, Set[str]] = {}  # event_type -> keys

    def register_handler(
        self,
        event_type: str,
        handler: Callable[[InvalidationEvent], List[str]]
    ) -> None:
        """Register handler for event type."""
        if event_type not in self._event_handlers:
            self._event_handlers[event_type] = []
        self._event_handlers[event_type].append(handler)

    def register_key_mapping(self, event_type: str, keys: List[str]) -> None:
        """Register static key mapping for event type."""
        if event_type not in self._key_mappings:
            self._key_mappings[event_type] = set()
        self._key_mappings[event_type].update(keys)

    async def should_invalidate(self, key: str, entry_metadata: Dict) -> bool:
        # Event-based relies on explicit events
        return False

    async def get_keys_to_invalidate(self, event: InvalidationEvent) -> List[str]:
        keys = set()

        # Add explicitly specified keys
        keys.update(event.keys)

        # Add keys from static mappings
        mapped_keys = self._key_mappings.get(event.event_type, set())
        keys.update(mapped_keys)

        # Run handlers
        handlers = self._event_handlers.get(event.event_type, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    handler_keys = await handler(event)
                else:
                    handler_keys = handler(event)
                keys.update(handler_keys)
            except Exception:
                pass  # Continue with other handlers

        return list(keys)


class DependencyInvalidation(InvalidationStrategy):
    """
    Dependency-based cache invalidation.

    Tracks dependencies between cache entries and invalidates
    dependents when a dependency changes.
    """

    def __init__(self):
        # key -> set of keys that depend on it
        self._dependents: Dict[str, Set[str]] = {}
        # key -> set of keys it depends on
        self._dependencies: Dict[str, Set[str]] = {}

    def add_dependency(self, key: str, depends_on: str) -> None:
        """Add dependency relationship."""
        if key not in self._dependencies:
            self._dependencies[key] = set()
        self._dependencies[key].add(depends_on)

        if depends_on not in self._dependents:
            self._dependents[depends_on] = set()
        self._dependents[depends_on].add(key)

    def add_dependencies(self, key: str, depends_on: List[str]) -> None:
        """Add multiple dependencies."""
        for dep in depends_on:
            self.add_dependency(key, dep)

    def remove_key(self, key: str) -> None:
        """Remove a key and its relationships."""
        # Remove as dependent
        deps = self._dependencies.pop(key, set())
        for dep in deps:
            if dep in self._dependents:
                self._dependents[dep].discard(key)

        # Remove as dependency
        dependents = self._dependents.pop(key, set())
        for dependent in dependents:
            if dependent in self._dependencies:
                self._dependencies[dependent].discard(key)

    async def should_invalidate(self, key: str, entry_metadata: Dict) -> bool:
        # Dependency-based relies on explicit invalidation
        return False

    async def get_keys_to_invalidate(self, event: InvalidationEvent) -> List[str]:
        """Get all dependent keys for invalidated keys."""
        to_invalidate = set()

        # Process each invalidated key
        for key in event.keys:
            dependents = self._get_all_dependents(key)
            to_invalidate.update(dependents)

        return list(to_invalidate)

    def _get_all_dependents(self, key: str) -> Set[str]:
        """Get all transitive dependents of a key."""
        visited = set()
        to_process = {key}

        while to_process:
            current = to_process.pop()
            if current in visited:
                continue

            visited.add(current)
            dependents = self._dependents.get(current, set())
            to_process.update(dependents - visited)

        visited.discard(key)  # Don't include the key itself
        return visited

    def get_dependencies(self, key: str) -> List[str]:
        """Get direct dependencies of a key."""
        return list(self._dependencies.get(key, set()))

    def get_dependents(self, key: str) -> List[str]:
        """Get direct dependents of a key."""
        return list(self._dependents.get(key, set()))


class PatternInvalidation(InvalidationStrategy):
    """
    Pattern-based cache invalidation.

    Invalidates entries matching key patterns (glob or regex).
    """

    def __init__(self, cache_keys_provider: Optional[Callable[[], List[str]]] = None):
        self._keys_provider = cache_keys_provider

    async def should_invalidate(self, key: str, entry_metadata: Dict) -> bool:
        return False

    async def get_keys_to_invalidate(self, event: InvalidationEvent) -> List[str]:
        if not self._keys_provider:
            return []

        all_keys = self._keys_provider()
        matching_keys = set()

        for pattern in event.patterns:
            # Convert glob to regex if needed
            regex_pattern = self._glob_to_regex(pattern)

            try:
                compiled = re.compile(regex_pattern)
                for key in all_keys:
                    if compiled.match(key):
                        matching_keys.add(key)
            except re.error:
                pass

        return list(matching_keys)

    def _glob_to_regex(self, pattern: str) -> str:
        """Convert glob pattern to regex."""
        # Escape special regex chars except * and ?
        pattern = re.escape(pattern)
        # Convert glob wildcards to regex
        pattern = pattern.replace(r'\*', '.*')
        pattern = pattern.replace(r'\?', '.')
        return f'^{pattern}$'


class InvalidationManager:
    """
    Manages cache invalidation across strategies.

    Coordinates multiple invalidation strategies and provides
    a unified interface for cache invalidation.
    """

    def __init__(self, cache):
        self.cache = cache
        self._strategies: Dict[InvalidationType, InvalidationStrategy] = {}
        self._rules: Dict[str, InvalidationRule] = {}
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._running = False

        # Stats
        self._invalidations_by_type: Dict[str, int] = {}
        self._total_invalidations = 0

    def add_strategy(
        self,
        invalidation_type: InvalidationType,
        strategy: InvalidationStrategy
    ) -> None:
        """Add an invalidation strategy."""
        self._strategies[invalidation_type] = strategy

    def add_rule(self, rule: InvalidationRule) -> None:
        """Add an invalidation rule."""
        self._rules[rule.id] = rule

    async def start(self) -> None:
        """Start the invalidation manager."""
        self._running = True
        asyncio.create_task(self._process_events())

    async def stop(self) -> None:
        """Stop the invalidation manager."""
        self._running = False

    async def invalidate(self, keys: List[str]) -> int:
        """Manually invalidate keys."""
        count = 0
        for key in keys:
            if await self.cache.delete(key):
                count += 1

        self._invalidations_by_type["manual"] = (
            self._invalidations_by_type.get("manual", 0) + count
        )
        self._total_invalidations += count

        return count

    async def invalidate_by_tag(self, tag: str) -> int:
        """Invalidate all entries with a tag."""
        count = await self.cache.invalidate_by_tag(tag)

        self._invalidations_by_type["tag"] = (
            self._invalidations_by_type.get("tag", 0) + count
        )
        self._total_invalidations += count

        return count

    async def invalidate_by_pattern(self, pattern: str) -> int:
        """Invalidate entries matching pattern."""
        event = InvalidationEvent(
            event_type="pattern_invalidation",
            source="manual",
            patterns=[pattern]
        )

        strategy = self._strategies.get(InvalidationType.PATTERN_BASED)
        if strategy:
            keys = await strategy.get_keys_to_invalidate(event)
            return await self.invalidate(keys)

        return 0

    async def emit_event(self, event: InvalidationEvent) -> None:
        """Emit an invalidation event."""
        await self._event_queue.put(event)

    async def process_event(self, event: InvalidationEvent) -> int:
        """Process an invalidation event immediately."""
        all_keys = set()

        # Get matching rules
        matching_rules = self._get_matching_rules(event)

        for rule in matching_rules:
            if not rule.enabled:
                continue

            strategy = self._strategies.get(rule.invalidation_type)
            if strategy:
                keys = await strategy.get_keys_to_invalidate(event)
                all_keys.update(keys)

                # Handle cascading
                if rule.cascade:
                    dep_strategy = self._strategies.get(InvalidationType.DEPENDENCY_BASED)
                    if dep_strategy:
                        cascade_event = InvalidationEvent(
                            event_type=event.event_type,
                            source=event.source,
                            keys=list(keys)
                        )
                        cascade_keys = await dep_strategy.get_keys_to_invalidate(cascade_event)
                        all_keys.update(cascade_keys)

        # Also check strategies without rules
        for strategy in self._strategies.values():
            keys = await strategy.get_keys_to_invalidate(event)
            all_keys.update(keys)

        # Add explicitly specified keys and tags
        all_keys.update(event.keys)

        # Invalidate by tags
        for tag in event.tags:
            await self.invalidate_by_tag(tag)

        # Perform invalidation
        count = await self.invalidate(list(all_keys))

        return count

    async def _process_events(self) -> None:
        """Background event processor."""
        while self._running:
            try:
                event = await asyncio.wait_for(
                    self._event_queue.get(),
                    timeout=1.0
                )
                await self.process_event(event)
            except asyncio.TimeoutError:
                continue
            except Exception:
                pass

    def _get_matching_rules(self, event: InvalidationEvent) -> List[InvalidationRule]:
        """Get rules matching an event."""
        matching = []

        for rule in self._rules.values():
            if event.event_type in rule.event_types:
                matching.append(rule)

        return matching

    async def check_entry(self, key: str, metadata: Dict) -> bool:
        """Check if an entry should be invalidated."""
        for strategy in self._strategies.values():
            if await strategy.should_invalidate(key, metadata):
                return True
        return False

    def get_stats(self) -> Dict[str, Any]:
        """Get invalidation statistics."""
        return {
            "total_invalidations": self._total_invalidations,
            "by_type": self._invalidations_by_type,
            "rules_count": len(self._rules),
            "strategies_count": len(self._strategies),
        }


# Convenience function for common setup
def create_invalidation_manager(cache) -> InvalidationManager:
    """Create a configured invalidation manager."""
    manager = InvalidationManager(cache)

    # Add default strategies
    manager.add_strategy(
        InvalidationType.TIME_BASED,
        TimeBasedInvalidation(default_ttl_seconds=300)
    )
    manager.add_strategy(
        InvalidationType.EVENT_BASED,
        EventBasedInvalidation()
    )
    manager.add_strategy(
        InvalidationType.DEPENDENCY_BASED,
        DependencyInvalidation()
    )

    return manager
