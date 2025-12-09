"""
Enhanced Workflow Engine

Conditional branching, parallel execution, error recovery, and state machines.
"""

from .executor import (
    WorkflowExecutor,
    ExecutionContext,
    ExecutionResult,
    ExecutionState,
)

from .branching import (
    ConditionalBranch,
    BranchCondition,
    BranchEvaluator,
    SwitchNode,
)

from .parallel import (
    ParallelExecutor,
    ParallelConfig,
    ForkJoin,
    ScatterGather,
)

from .recovery import (
    RecoveryStrategy,
    RetryPolicy,
    CircuitBreaker,
    Checkpoint,
    RecoveryManager,
)

from .state_machine import (
    StateMachine,
    State,
    Transition,
    StateEvent,
)

__all__ = [
    # Executor
    "WorkflowExecutor",
    "ExecutionContext",
    "ExecutionResult",
    "ExecutionState",
    # Branching
    "ConditionalBranch",
    "BranchCondition",
    "BranchEvaluator",
    "SwitchNode",
    # Parallel
    "ParallelExecutor",
    "ParallelConfig",
    "ForkJoin",
    "ScatterGather",
    # Recovery
    "RecoveryStrategy",
    "RetryPolicy",
    "CircuitBreaker",
    "Checkpoint",
    "RecoveryManager",
    # State Machine
    "StateMachine",
    "State",
    "Transition",
    "StateEvent",
]
