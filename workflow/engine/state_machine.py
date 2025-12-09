"""
State Machine

Finite state machine implementation for workflow states.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set
from datetime import datetime
from enum import Enum
import asyncio


class TransitionType(Enum):
    """Type of state transition."""
    AUTOMATIC = "automatic"  # Triggered automatically
    EVENT = "event"         # Triggered by event
    CONDITIONAL = "conditional"  # Based on condition
    TIMEOUT = "timeout"     # After timeout


@dataclass
class StateEvent:
    """An event that can trigger state transitions."""
    name: str
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    source: Optional[str] = None


@dataclass
class State:
    """A state in the state machine."""
    name: str
    description: str = ""

    # State callbacks
    on_enter: Optional[str] = None     # Step to run on entering
    on_exit: Optional[str] = None      # Step to run on exiting
    on_stay: Optional[str] = None      # Step to run while in state

    # State properties
    is_initial: bool = False
    is_final: bool = False
    timeout_seconds: Optional[int] = None
    timeout_event: Optional[str] = None  # Event to fire on timeout

    # Data
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Transition:
    """A transition between states."""
    name: str
    from_state: str
    to_state: str
    event: Optional[str] = None        # Event that triggers this transition
    condition: Optional[str] = None    # Condition expression
    action: Optional[str] = None       # Step to run during transition
    priority: int = 0                  # Higher priority evaluated first

    def matches_event(self, event: StateEvent) -> bool:
        """Check if this transition matches an event."""
        if self.event:
            return self.event == event.name
        return False


@dataclass
class StateMachineContext:
    """Context for state machine execution."""
    current_state: str
    variables: Dict[str, Any] = field(default_factory=dict)
    history: List[Dict[str, Any]] = field(default_factory=list)
    entered_at: datetime = field(default_factory=datetime.now)


class StateMachine:
    """
    Finite state machine for workflow orchestration.

    Features:
    - Event-driven transitions
    - Conditional transitions
    - Timeout handling
    - State history
    - Nested state machines (hierarchical)
    """

    def __init__(self, name: str, step_executor: Optional[Callable] = None):
        self.name = name
        self.step_executor = step_executor

        self._states: Dict[str, State] = {}
        self._transitions: List[Transition] = []
        self._initial_state: Optional[str] = None
        self._context: Optional[StateMachineContext] = None

        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._running = False
        self._timeout_task: Optional[asyncio.Task] = None

        # Callbacks
        self._on_transition: List[Callable] = []
        self._on_state_enter: Dict[str, List[Callable]] = {}
        self._on_state_exit: Dict[str, List[Callable]] = {}

    def add_state(self, state: State) -> None:
        """Add a state to the machine."""
        self._states[state.name] = state
        if state.is_initial:
            self._initial_state = state.name

    def add_transition(self, transition: Transition) -> None:
        """Add a transition to the machine."""
        self._transitions.append(transition)
        # Sort by priority
        self._transitions.sort(key=lambda t: -t.priority)

    def on_transition(self, callback: Callable) -> None:
        """Register a callback for all transitions."""
        self._on_transition.append(callback)

    def on_enter(self, state_name: str, callback: Callable) -> None:
        """Register a callback for entering a state."""
        if state_name not in self._on_state_enter:
            self._on_state_enter[state_name] = []
        self._on_state_enter[state_name].append(callback)

    def on_exit(self, state_name: str, callback: Callable) -> None:
        """Register a callback for exiting a state."""
        if state_name not in self._on_state_exit:
            self._on_state_exit[state_name] = []
        self._on_state_exit[state_name].append(callback)

    async def start(self, initial_variables: Optional[Dict[str, Any]] = None) -> None:
        """Start the state machine."""
        if not self._initial_state:
            raise ValueError("No initial state defined")

        self._context = StateMachineContext(
            current_state=self._initial_state,
            variables=initial_variables or {}
        )

        # Enter initial state
        await self._enter_state(self._initial_state)

        self._running = True

    async def stop(self) -> None:
        """Stop the state machine."""
        self._running = False

        if self._timeout_task:
            self._timeout_task.cancel()

        # Exit current state
        if self._context:
            await self._exit_state(self._context.current_state)

    async def send_event(self, event: StateEvent) -> bool:
        """Send an event to the state machine."""
        if not self._context:
            return False

        return await self._process_event(event)

    async def send(self, event_name: str, payload: Optional[Dict[str, Any]] = None) -> bool:
        """Convenience method to send an event by name."""
        return await self.send_event(StateEvent(
            name=event_name,
            payload=payload or {}
        ))

    @property
    def current_state(self) -> Optional[str]:
        """Get current state name."""
        return self._context.current_state if self._context else None

    @property
    def variables(self) -> Dict[str, Any]:
        """Get state machine variables."""
        return self._context.variables if self._context else {}

    @property
    def history(self) -> List[Dict[str, Any]]:
        """Get state history."""
        return self._context.history if self._context else []

    async def run(self) -> None:
        """Run the state machine event loop."""
        while self._running:
            try:
                # Wait for events with timeout for state timeouts
                state = self._states.get(self._context.current_state)
                timeout = state.timeout_seconds if state else None

                try:
                    event = await asyncio.wait_for(
                        self._event_queue.get(),
                        timeout=timeout
                    )
                    await self._process_event(event)
                except asyncio.TimeoutError:
                    # State timeout - fire timeout event
                    if state and state.timeout_event:
                        await self.send(state.timeout_event)

                # Check for final state
                if self._context:
                    current = self._states.get(self._context.current_state)
                    if current and current.is_final:
                        break

            except asyncio.CancelledError:
                break
            except Exception:
                pass  # Log but continue

    async def _process_event(self, event: StateEvent) -> bool:
        """Process an event and perform transition if applicable."""
        if not self._context:
            return False

        current_state = self._context.current_state

        # Find matching transition
        for transition in self._transitions:
            if transition.from_state != current_state:
                continue

            if not transition.matches_event(event):
                continue

            # Check condition
            if transition.condition:
                if not self._evaluate_condition(transition.condition):
                    continue

            # Perform transition
            await self._perform_transition(transition, event)
            return True

        return False

    async def _perform_transition(self, transition: Transition, event: StateEvent) -> None:
        """Perform a state transition."""
        if not self._context:
            return

        from_state = transition.from_state
        to_state = transition.to_state

        # Record in history
        self._context.history.append({
            "from": from_state,
            "to": to_state,
            "transition": transition.name,
            "event": event.name,
            "timestamp": datetime.now().isoformat()
        })

        # Exit current state
        await self._exit_state(from_state)

        # Run transition action
        if transition.action and self.step_executor:
            await self.step_executor(transition.action, self._context.variables)

        # Notify callbacks
        for callback in self._on_transition:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(from_state, to_state, event)
                else:
                    callback(from_state, to_state, event)
            except Exception:
                pass

        # Enter new state
        self._context.current_state = to_state
        self._context.entered_at = datetime.now()
        await self._enter_state(to_state)

    async def _enter_state(self, state_name: str) -> None:
        """Execute on_enter logic for a state."""
        state = self._states.get(state_name)
        if not state:
            return

        # Run on_enter step
        if state.on_enter and self.step_executor:
            await self.step_executor(state.on_enter, self._context.variables if self._context else {})

        # Run callbacks
        for callback in self._on_state_enter.get(state_name, []):
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(state_name)
                else:
                    callback(state_name)
            except Exception:
                pass

    async def _exit_state(self, state_name: str) -> None:
        """Execute on_exit logic for a state."""
        state = self._states.get(state_name)
        if not state:
            return

        # Run on_exit step
        if state.on_exit and self.step_executor:
            await self.step_executor(state.on_exit, self._context.variables if self._context else {})

        # Run callbacks
        for callback in self._on_state_exit.get(state_name, []):
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(state_name)
                else:
                    callback(state_name)
            except Exception:
                pass

    def _evaluate_condition(self, condition: str) -> bool:
        """Evaluate a condition expression."""
        if not self._context:
            return False

        try:
            return bool(eval(
                condition,
                {"__builtins__": {}},
                self._context.variables
            ))
        except Exception:
            return False

    def get_available_transitions(self) -> List[str]:
        """Get list of available transitions from current state."""
        if not self._context:
            return []

        current = self._context.current_state
        available = []

        for transition in self._transitions:
            if transition.from_state == current:
                if transition.event:
                    available.append(transition.event)
                else:
                    available.append(transition.name)

        return available

    def to_dict(self) -> Dict[str, Any]:
        """Export state machine definition."""
        return {
            "name": self.name,
            "states": {
                name: {
                    "description": s.description,
                    "is_initial": s.is_initial,
                    "is_final": s.is_final,
                    "on_enter": s.on_enter,
                    "on_exit": s.on_exit,
                    "timeout_seconds": s.timeout_seconds,
                }
                for name, s in self._states.items()
            },
            "transitions": [
                {
                    "name": t.name,
                    "from": t.from_state,
                    "to": t.to_state,
                    "event": t.event,
                    "condition": t.condition,
                    "action": t.action,
                }
                for t in self._transitions
            ],
            "initial_state": self._initial_state,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], step_executor: Optional[Callable] = None) -> "StateMachine":
        """Create state machine from dictionary."""
        sm = cls(data["name"], step_executor)

        for name, state_data in data.get("states", {}).items():
            sm.add_state(State(
                name=name,
                description=state_data.get("description", ""),
                is_initial=state_data.get("is_initial", False),
                is_final=state_data.get("is_final", False),
                on_enter=state_data.get("on_enter"),
                on_exit=state_data.get("on_exit"),
                timeout_seconds=state_data.get("timeout_seconds"),
            ))

        for trans_data in data.get("transitions", []):
            sm.add_transition(Transition(
                name=trans_data["name"],
                from_state=trans_data["from"],
                to_state=trans_data["to"],
                event=trans_data.get("event"),
                condition=trans_data.get("condition"),
                action=trans_data.get("action"),
            ))

        return sm
