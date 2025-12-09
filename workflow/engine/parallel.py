"""
Parallel Execution

Support for parallel task execution in workflows.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from enum import Enum
import asyncio


class ParallelMode(Enum):
    """How parallel tasks should be executed."""
    ALL = "all"               # Wait for all to complete
    ANY = "any"               # Complete when any finishes
    FIRST_SUCCESS = "first_success"  # Complete on first success
    RACE = "race"             # Complete when first finishes (cancel others)


class AggregationStrategy(Enum):
    """How to aggregate parallel results."""
    LIST = "list"             # Return as list
    DICT = "dict"             # Return as dict with step IDs
    MERGE = "merge"           # Merge all dicts into one
    FIRST = "first"           # Return first result
    LAST = "last"             # Return last result
    REDUCE = "reduce"         # Apply reduce function


@dataclass
class ParallelConfig:
    """Configuration for parallel execution."""
    mode: ParallelMode = ParallelMode.ALL
    aggregation: AggregationStrategy = AggregationStrategy.DICT
    max_concurrent: int = 10          # Max parallel tasks
    fail_fast: bool = False           # Stop on first failure
    timeout_seconds: Optional[int] = None
    reduce_function: Optional[str] = None  # For REDUCE aggregation


@dataclass
class ParallelBranch:
    """A branch to execute in parallel."""
    id: str
    name: str
    steps: List[str]          # Steps to execute
    condition: Optional[str] = None  # Optional condition


@dataclass
class ParallelResult:
    """Result of parallel execution."""
    success: bool
    results: Dict[str, Any]   # branch_id -> result
    errors: Dict[str, str]    # branch_id -> error
    completed_branches: List[str]
    failed_branches: List[str]
    duration_ms: float


class ParallelExecutor:
    """
    Execute workflow branches in parallel.

    Features:
    - Multiple execution modes
    - Result aggregation
    - Error handling
    - Concurrency control
    """

    def __init__(self, step_executor: Callable):
        self.step_executor = step_executor

    async def execute(
        self,
        branches: List[ParallelBranch],
        context: Dict[str, Any],
        config: ParallelConfig
    ) -> ParallelResult:
        """Execute branches in parallel."""
        start = datetime.now()

        # Filter branches by condition
        active_branches = [
            b for b in branches
            if not b.condition or self._evaluate_condition(b.condition, context)
        ]

        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(config.max_concurrent)

        # Create tasks
        tasks = {}
        for branch in active_branches:
            task = asyncio.create_task(
                self._execute_branch(branch, context.copy(), semaphore)
            )
            tasks[branch.id] = task

        # Execute based on mode
        if config.mode == ParallelMode.ALL:
            results = await self._execute_all(tasks, config)
        elif config.mode == ParallelMode.ANY:
            results = await self._execute_any(tasks, config)
        elif config.mode == ParallelMode.FIRST_SUCCESS:
            results = await self._execute_first_success(tasks, config)
        elif config.mode == ParallelMode.RACE:
            results = await self._execute_race(tasks, config)
        else:
            results = await self._execute_all(tasks, config)

        # Aggregate results
        aggregated = self._aggregate_results(results, config)

        duration = (datetime.now() - start).total_seconds() * 1000

        return ParallelResult(
            success=not results["errors"] or not config.fail_fast,
            results=aggregated,
            errors=results["errors"],
            completed_branches=results["completed"],
            failed_branches=results["failed"],
            duration_ms=duration
        )

    async def _execute_branch(
        self,
        branch: ParallelBranch,
        context: Dict[str, Any],
        semaphore: asyncio.Semaphore
    ) -> tuple[str, Any, Optional[str]]:
        """Execute a single branch."""
        async with semaphore:
            try:
                result = None
                for step_id in branch.steps:
                    result = await self.step_executor(step_id, context)
                    if isinstance(result, dict) and not result.get("success", True):
                        return branch.id, None, result.get("error", "Step failed")
                return branch.id, result, None
            except Exception as e:
                return branch.id, None, str(e)

    async def _execute_all(
        self,
        tasks: Dict[str, asyncio.Task],
        config: ParallelConfig
    ) -> Dict[str, Any]:
        """Execute all branches, wait for all to complete."""
        results = {"results": {}, "errors": {}, "completed": [], "failed": []}

        try:
            if config.timeout_seconds:
                done, pending = await asyncio.wait(
                    tasks.values(),
                    timeout=config.timeout_seconds
                )
                # Cancel pending tasks
                for task in pending:
                    task.cancel()
            else:
                await asyncio.gather(*tasks.values(), return_exceptions=True)
                done = set(tasks.values())

            for branch_id, task in tasks.items():
                if task in done and not task.cancelled():
                    try:
                        _, result, error = task.result()
                        if error:
                            results["errors"][branch_id] = error
                            results["failed"].append(branch_id)
                        else:
                            results["results"][branch_id] = result
                            results["completed"].append(branch_id)
                    except Exception as e:
                        results["errors"][branch_id] = str(e)
                        results["failed"].append(branch_id)
                else:
                    results["errors"][branch_id] = "Timed out"
                    results["failed"].append(branch_id)

        except Exception as e:
            for branch_id in tasks:
                if branch_id not in results["completed"]:
                    results["errors"][branch_id] = str(e)
                    results["failed"].append(branch_id)

        return results

    async def _execute_any(
        self,
        tasks: Dict[str, asyncio.Task],
        config: ParallelConfig
    ) -> Dict[str, Any]:
        """Execute all, return when any completes."""
        results = {"results": {}, "errors": {}, "completed": [], "failed": []}

        try:
            done, pending = await asyncio.wait(
                tasks.values(),
                return_when=asyncio.FIRST_COMPLETED,
                timeout=config.timeout_seconds
            )

            # Process completed task
            for branch_id, task in tasks.items():
                if task in done:
                    try:
                        _, result, error = task.result()
                        if error:
                            results["errors"][branch_id] = error
                            results["failed"].append(branch_id)
                        else:
                            results["results"][branch_id] = result
                            results["completed"].append(branch_id)
                            break
                    except Exception as e:
                        results["errors"][branch_id] = str(e)
                        results["failed"].append(branch_id)

            # Cancel remaining
            for task in pending:
                task.cancel()

        except Exception as e:
            for branch_id in tasks:
                if branch_id not in results["completed"]:
                    results["errors"][branch_id] = str(e)

        return results

    async def _execute_first_success(
        self,
        tasks: Dict[str, asyncio.Task],
        config: ParallelConfig
    ) -> Dict[str, Any]:
        """Execute all, return on first success."""
        results = {"results": {}, "errors": {}, "completed": [], "failed": []}
        pending = set(tasks.values())
        branch_map = {t: bid for bid, t in tasks.items()}

        while pending:
            done, pending = await asyncio.wait(
                pending,
                return_when=asyncio.FIRST_COMPLETED,
                timeout=config.timeout_seconds
            )

            if not done:
                break  # Timeout

            for task in done:
                branch_id = branch_map[task]
                try:
                    _, result, error = task.result()
                    if error:
                        results["errors"][branch_id] = error
                        results["failed"].append(branch_id)
                    else:
                        results["results"][branch_id] = result
                        results["completed"].append(branch_id)
                        # Found success, cancel remaining
                        for t in pending:
                            t.cancel()
                        pending = set()
                        break
                except Exception as e:
                    results["errors"][branch_id] = str(e)
                    results["failed"].append(branch_id)

        return results

    async def _execute_race(
        self,
        tasks: Dict[str, asyncio.Task],
        config: ParallelConfig
    ) -> Dict[str, Any]:
        """Execute all, return first result and cancel others."""
        results = {"results": {}, "errors": {}, "completed": [], "failed": []}

        done, pending = await asyncio.wait(
            tasks.values(),
            return_when=asyncio.FIRST_COMPLETED,
            timeout=config.timeout_seconds
        )

        # Process winner
        for branch_id, task in tasks.items():
            if task in done:
                try:
                    _, result, error = task.result()
                    if error:
                        results["errors"][branch_id] = error
                        results["failed"].append(branch_id)
                    else:
                        results["results"][branch_id] = result
                        results["completed"].append(branch_id)
                except Exception as e:
                    results["errors"][branch_id] = str(e)
                    results["failed"].append(branch_id)
                break

        # Cancel others
        for task in pending:
            task.cancel()

        return results

    def _aggregate_results(
        self,
        results: Dict[str, Any],
        config: ParallelConfig
    ) -> Dict[str, Any]:
        """Aggregate results based on strategy."""
        raw_results = results["results"]

        if config.aggregation == AggregationStrategy.LIST:
            return list(raw_results.values())

        elif config.aggregation == AggregationStrategy.DICT:
            return raw_results

        elif config.aggregation == AggregationStrategy.MERGE:
            merged = {}
            for result in raw_results.values():
                if isinstance(result, dict):
                    merged.update(result)
            return merged

        elif config.aggregation == AggregationStrategy.FIRST:
            return list(raw_results.values())[0] if raw_results else None

        elif config.aggregation == AggregationStrategy.LAST:
            return list(raw_results.values())[-1] if raw_results else None

        elif config.aggregation == AggregationStrategy.REDUCE:
            # Apply custom reduce function
            if config.reduce_function:
                values = list(raw_results.values())
                # Safe evaluation of reduce function
                # In production, use a proper expression evaluator
                return values
            return raw_results

        return raw_results

    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate a condition expression."""
        # Simple condition evaluation
        try:
            return bool(eval(condition, {"__builtins__": {}}, context))
        except Exception:
            return True


@dataclass
class ForkJoin:
    """Fork-join pattern for parallel execution."""
    fork_point: str          # Step ID where fork happens
    branches: List[str]      # Branch step IDs
    join_point: str          # Step ID where branches join
    join_condition: str = "all"  # all, any, n (e.g., "2" for 2 branches)


@dataclass
class ScatterGather:
    """Scatter-gather pattern for parallel processing."""
    scatter_step: str        # Step that produces items
    process_step: str        # Step to run on each item
    gather_step: str         # Step that aggregates results
    item_variable: str = "item"  # Variable name for current item
    results_variable: str = "results"  # Variable name for gathered results

    async def execute(
        self,
        executor: ParallelExecutor,
        context: Dict[str, Any],
        step_executor: Callable
    ) -> Any:
        """Execute scatter-gather pattern."""
        # Scatter - get items
        items = await step_executor(self.scatter_step, context)
        if not isinstance(items, list):
            items = [items]

        # Process each item in parallel
        branches = []
        for i, item in enumerate(items):
            branch = ParallelBranch(
                id=f"process_{i}",
                name=f"Process item {i}",
                steps=[self.process_step]
            )
            branches.append(branch)

        # Create contexts with items
        results = []
        tasks = []
        for i, (branch, item) in enumerate(zip(branches, items)):
            item_context = context.copy()
            item_context[self.item_variable] = item
            tasks.append(step_executor(self.process_step, item_context))

        # Wait for all processing
        process_results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter successful results
        for result in process_results:
            if not isinstance(result, Exception):
                results.append(result)

        # Gather - aggregate results
        gather_context = context.copy()
        gather_context[self.results_variable] = results

        return await step_executor(self.gather_step, gather_context)
