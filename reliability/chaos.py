"""
Chaos Engineering

Controlled fault injection for testing system resilience,
including network, resource, and application-level chaos.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Awaitable
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import random
import uuid


class ChaosType(Enum):
    """Types of chaos experiments."""
    NETWORK_LATENCY = "network_latency"
    NETWORK_PARTITION = "network_partition"
    NETWORK_PACKET_LOSS = "network_packet_loss"
    CPU_STRESS = "cpu_stress"
    MEMORY_STRESS = "memory_stress"
    DISK_STRESS = "disk_stress"
    PROCESS_KILL = "process_kill"
    SERVICE_UNAVAILABLE = "service_unavailable"
    RESPONSE_CORRUPTION = "response_corruption"
    CLOCK_SKEW = "clock_skew"


class ExperimentState(Enum):
    """Experiment states."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    ABORTED = "aborted"
    ROLLED_BACK = "rolled_back"


@dataclass
class SteadyStateHypothesis:
    """Steady state hypothesis for validation."""
    name: str
    description: str
    probes: List[Dict[str, Any]]  # List of probe configurations
    tolerance: float = 0.95  # Success threshold

    async def validate(
        self,
        probe_executor: Callable[[Dict[str, Any]], Awaitable[bool]]
    ) -> Dict[str, Any]:
        """Validate steady state hypothesis."""
        results = []
        for probe in self.probes:
            try:
                success = await probe_executor(probe)
                results.append({"probe": probe["name"], "success": success})
            except Exception as e:
                results.append({"probe": probe.get("name", "unknown"), "success": False, "error": str(e)})

        success_rate = sum(1 for r in results if r["success"]) / len(results) if results else 0

        return {
            "hypothesis": self.name,
            "valid": success_rate >= self.tolerance,
            "success_rate": success_rate,
            "tolerance": self.tolerance,
            "probe_results": results
        }


@dataclass
class ChaosAction:
    """Individual chaos action."""
    id: str
    chaos_type: ChaosType
    target: str  # Service, host, or resource identifier
    parameters: Dict[str, Any] = field(default_factory=dict)
    duration: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "chaos_type": self.chaos_type.value,
            "target": self.target,
            "parameters": self.parameters,
            "duration_seconds": self.duration.total_seconds(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None
        }


@dataclass
class ChaosExperiment:
    """Chaos experiment definition."""
    id: str
    name: str
    description: str
    steady_state_hypothesis: SteadyStateHypothesis
    actions: List[ChaosAction]
    rollback_actions: List[Dict[str, Any]] = field(default_factory=list)
    state: ExperimentState = ExperimentState.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    results: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    dry_run: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "state": self.state.value,
            "actions": [a.to_dict() for a in self.actions],
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "results": self.results,
            "tags": self.tags
        }


class FaultInjector:
    """Inject faults into systems."""

    def __init__(self):
        self.active_faults: Dict[str, ChaosAction] = {}
        self._injection_tasks: Dict[str, asyncio.Task] = {}

    async def inject(
        self,
        action: ChaosAction,
        executor: Callable[[ChaosAction], Awaitable[None]]
    ) -> str:
        """Inject a fault."""
        action.started_at = datetime.now()
        self.active_faults[action.id] = action

        # Execute fault injection
        await executor(action)

        # Schedule automatic recovery
        if action.duration:
            self._injection_tasks[action.id] = asyncio.create_task(
                self._schedule_recovery(action, executor)
            )

        return action.id

    async def _schedule_recovery(
        self,
        action: ChaosAction,
        executor: Callable[[ChaosAction], Awaitable[None]]
    ) -> None:
        """Schedule automatic fault recovery."""
        await asyncio.sleep(action.duration.total_seconds())
        await self.recover(action.id, executor)

    async def recover(
        self,
        action_id: str,
        executor: Callable[[ChaosAction], Awaitable[None]]
    ) -> None:
        """Recover from injected fault."""
        if action_id in self.active_faults:
            action = self.active_faults[action_id]
            action.ended_at = datetime.now()

            # Cancel scheduled recovery if exists
            if action_id in self._injection_tasks:
                self._injection_tasks[action_id].cancel()
                del self._injection_tasks[action_id]

            # Execute recovery (implementation would reverse the fault)
            del self.active_faults[action_id]

    async def recover_all(
        self,
        executor: Callable[[ChaosAction], Awaitable[None]]
    ) -> None:
        """Recover from all active faults."""
        for action_id in list(self.active_faults.keys()):
            await self.recover(action_id, executor)

    def get_active_faults(self) -> List[ChaosAction]:
        """Get all active faults."""
        return list(self.active_faults.values())


class NetworkChaos:
    """Network-level chaos injection."""

    def __init__(self):
        self.active_rules: Dict[str, Dict[str, Any]] = {}

    async def add_latency(
        self,
        target: str,
        latency_ms: int,
        jitter_ms: int = 0,
        correlation: float = 0.0
    ) -> str:
        """Add network latency."""
        rule_id = f"latency-{uuid.uuid4().hex[:8]}"
        self.active_rules[rule_id] = {
            "type": "latency",
            "target": target,
            "latency_ms": latency_ms,
            "jitter_ms": jitter_ms,
            "correlation": correlation,
            "created_at": datetime.now().isoformat()
        }

        # In real implementation, would use tc/iptables/ebpf
        # tc qdisc add dev eth0 root netem delay {latency_ms}ms {jitter_ms}ms

        return rule_id

    async def add_packet_loss(
        self,
        target: str,
        loss_percent: float,
        correlation: float = 0.0
    ) -> str:
        """Add packet loss."""
        rule_id = f"loss-{uuid.uuid4().hex[:8]}"
        self.active_rules[rule_id] = {
            "type": "packet_loss",
            "target": target,
            "loss_percent": loss_percent,
            "correlation": correlation,
            "created_at": datetime.now().isoformat()
        }

        # tc qdisc add dev eth0 root netem loss {loss_percent}%

        return rule_id

    async def add_bandwidth_limit(
        self,
        target: str,
        rate_kbps: int
    ) -> str:
        """Limit bandwidth."""
        rule_id = f"bandwidth-{uuid.uuid4().hex[:8]}"
        self.active_rules[rule_id] = {
            "type": "bandwidth",
            "target": target,
            "rate_kbps": rate_kbps,
            "created_at": datetime.now().isoformat()
        }

        # tc qdisc add dev eth0 root tbf rate {rate_kbps}kbit

        return rule_id

    async def create_partition(
        self,
        from_target: str,
        to_target: str,
        direction: str = "both"  # both, ingress, egress
    ) -> str:
        """Create network partition."""
        rule_id = f"partition-{uuid.uuid4().hex[:8]}"
        self.active_rules[rule_id] = {
            "type": "partition",
            "from": from_target,
            "to": to_target,
            "direction": direction,
            "created_at": datetime.now().isoformat()
        }

        # iptables -A OUTPUT -d {to_target} -j DROP

        return rule_id

    async def remove_rule(self, rule_id: str) -> None:
        """Remove chaos rule."""
        if rule_id in self.active_rules:
            rule = self.active_rules[rule_id]
            # Reverse the rule
            del self.active_rules[rule_id]

    async def remove_all_rules(self) -> None:
        """Remove all chaos rules."""
        for rule_id in list(self.active_rules.keys()):
            await self.remove_rule(rule_id)

    def simulate_latency(self, base_latency_ms: int, jitter_ms: int = 0) -> int:
        """Simulate network latency (for testing)."""
        if jitter_ms > 0:
            return base_latency_ms + random.randint(-jitter_ms, jitter_ms)
        return base_latency_ms

    def should_drop_packet(self, loss_percent: float) -> bool:
        """Determine if packet should be dropped (for testing)."""
        return random.random() * 100 < loss_percent


class ResourceChaos:
    """Resource-level chaos injection."""

    def __init__(self):
        self.active_stressors: Dict[str, Dict[str, Any]] = {}
        self._stress_tasks: Dict[str, asyncio.Task] = {}

    async def stress_cpu(
        self,
        target: str,
        cores: int,
        load_percent: int = 100,
        duration_seconds: int = 60
    ) -> str:
        """Stress CPU."""
        stress_id = f"cpu-{uuid.uuid4().hex[:8]}"
        self.active_stressors[stress_id] = {
            "type": "cpu",
            "target": target,
            "cores": cores,
            "load_percent": load_percent,
            "duration_seconds": duration_seconds,
            "started_at": datetime.now().isoformat()
        }

        # stress-ng --cpu {cores} --cpu-load {load_percent} --timeout {duration_seconds}s

        # Schedule automatic cleanup
        self._stress_tasks[stress_id] = asyncio.create_task(
            self._cleanup_after(stress_id, duration_seconds)
        )

        return stress_id

    async def stress_memory(
        self,
        target: str,
        memory_mb: int,
        duration_seconds: int = 60
    ) -> str:
        """Stress memory."""
        stress_id = f"memory-{uuid.uuid4().hex[:8]}"
        self.active_stressors[stress_id] = {
            "type": "memory",
            "target": target,
            "memory_mb": memory_mb,
            "duration_seconds": duration_seconds,
            "started_at": datetime.now().isoformat()
        }

        # stress-ng --vm 1 --vm-bytes {memory_mb}M --timeout {duration_seconds}s

        self._stress_tasks[stress_id] = asyncio.create_task(
            self._cleanup_after(stress_id, duration_seconds)
        )

        return stress_id

    async def stress_disk_io(
        self,
        target: str,
        workers: int = 4,
        duration_seconds: int = 60
    ) -> str:
        """Stress disk I/O."""
        stress_id = f"disk-{uuid.uuid4().hex[:8]}"
        self.active_stressors[stress_id] = {
            "type": "disk",
            "target": target,
            "workers": workers,
            "duration_seconds": duration_seconds,
            "started_at": datetime.now().isoformat()
        }

        # stress-ng --hdd {workers} --timeout {duration_seconds}s

        self._stress_tasks[stress_id] = asyncio.create_task(
            self._cleanup_after(stress_id, duration_seconds)
        )

        return stress_id

    async def fill_disk(
        self,
        target: str,
        path: str,
        size_mb: int
    ) -> str:
        """Fill disk space."""
        stress_id = f"diskfill-{uuid.uuid4().hex[:8]}"
        self.active_stressors[stress_id] = {
            "type": "disk_fill",
            "target": target,
            "path": path,
            "size_mb": size_mb,
            "started_at": datetime.now().isoformat()
        }

        # dd if=/dev/zero of={path}/chaos_fill bs=1M count={size_mb}

        return stress_id

    async def _cleanup_after(self, stress_id: str, seconds: int) -> None:
        """Cleanup stressor after duration."""
        await asyncio.sleep(seconds)
        if stress_id in self.active_stressors:
            del self.active_stressors[stress_id]

    async def stop_stressor(self, stress_id: str) -> None:
        """Stop a stressor."""
        if stress_id in self._stress_tasks:
            self._stress_tasks[stress_id].cancel()
            del self._stress_tasks[stress_id]

        if stress_id in self.active_stressors:
            stressor = self.active_stressors[stress_id]
            # Cleanup based on type
            if stressor["type"] == "disk_fill":
                # rm -f {path}/chaos_fill
                pass
            del self.active_stressors[stress_id]

    async def stop_all(self) -> None:
        """Stop all stressors."""
        for stress_id in list(self.active_stressors.keys()):
            await self.stop_stressor(stress_id)


class ChaosEngine:
    """
    Chaos engineering orchestration engine.

    Manages chaos experiments with safety controls,
    steady state validation, and automatic rollback.
    """

    def __init__(self):
        self.experiments: Dict[str, ChaosExperiment] = {}
        self.fault_injector = FaultInjector()
        self.network_chaos = NetworkChaos()
        self.resource_chaos = ResourceChaos()
        self._abort_flag = False
        self._experiment_tasks: Dict[str, asyncio.Task] = {}

    async def create_experiment(
        self,
        name: str,
        description: str,
        actions: List[ChaosAction],
        steady_state: SteadyStateHypothesis,
        tags: Optional[List[str]] = None,
        dry_run: bool = False
    ) -> ChaosExperiment:
        """Create a new chaos experiment."""
        experiment = ChaosExperiment(
            id=f"exp-{uuid.uuid4().hex[:8]}",
            name=name,
            description=description,
            steady_state_hypothesis=steady_state,
            actions=actions,
            tags=tags or [],
            dry_run=dry_run
        )
        self.experiments[experiment.id] = experiment
        return experiment

    async def run_experiment(
        self,
        experiment_id: str,
        probe_executor: Callable[[Dict[str, Any]], Awaitable[bool]],
        action_executor: Callable[[ChaosAction], Awaitable[None]]
    ) -> Dict[str, Any]:
        """Run a chaos experiment."""
        if experiment_id not in self.experiments:
            return {"error": "Experiment not found"}

        experiment = self.experiments[experiment_id]
        experiment.state = ExperimentState.RUNNING
        experiment.started_at = datetime.now()
        self._abort_flag = False

        results = {
            "experiment_id": experiment_id,
            "name": experiment.name,
            "started_at": experiment.started_at.isoformat(),
            "phases": []
        }

        try:
            # Phase 1: Validate steady state before
            before_validation = await experiment.steady_state_hypothesis.validate(probe_executor)
            results["phases"].append({
                "phase": "steady_state_before",
                "result": before_validation
            })

            if not before_validation["valid"]:
                experiment.state = ExperimentState.FAILED
                results["error"] = "Pre-experiment steady state validation failed"
                return results

            if self._abort_flag:
                raise Exception("Experiment aborted")

            # Phase 2: Execute chaos actions
            if not experiment.dry_run:
                for action in experiment.actions:
                    if self._abort_flag:
                        raise Exception("Experiment aborted")

                    await self.fault_injector.inject(action, action_executor)
                    results["phases"].append({
                        "phase": "action",
                        "action": action.to_dict()
                    })

                    # Wait for action duration
                    await asyncio.sleep(action.duration.total_seconds())

            # Phase 3: Validate steady state after
            after_validation = await experiment.steady_state_hypothesis.validate(probe_executor)
            results["phases"].append({
                "phase": "steady_state_after",
                "result": after_validation
            })

            # Determine success
            results["success"] = after_validation["valid"]
            experiment.state = ExperimentState.COMPLETED

        except Exception as e:
            results["error"] = str(e)
            experiment.state = ExperimentState.FAILED if not self._abort_flag else ExperimentState.ABORTED

            # Rollback
            await self._rollback_experiment(experiment, action_executor)
            results["phases"].append({"phase": "rollback", "status": "completed"})

        finally:
            # Always try to recover from active faults
            await self.fault_injector.recover_all(action_executor)

        experiment.completed_at = datetime.now()
        experiment.results = results
        results["completed_at"] = experiment.completed_at.isoformat()
        results["duration_seconds"] = (experiment.completed_at - experiment.started_at).total_seconds()

        return results

    async def abort_experiment(self, experiment_id: str) -> None:
        """Abort a running experiment."""
        self._abort_flag = True
        if experiment_id in self._experiment_tasks:
            self._experiment_tasks[experiment_id].cancel()

    async def _rollback_experiment(
        self,
        experiment: ChaosExperiment,
        executor: Callable[[ChaosAction], Awaitable[None]]
    ) -> None:
        """Rollback experiment actions."""
        # Recover from all active faults
        await self.fault_injector.recover_all(executor)
        await self.network_chaos.remove_all_rules()
        await self.resource_chaos.stop_all()

        experiment.state = ExperimentState.ROLLED_BACK

    def get_experiment_status(self, experiment_id: str) -> Dict[str, Any]:
        """Get experiment status."""
        if experiment_id not in self.experiments:
            return {"error": "Experiment not found"}

        experiment = self.experiments[experiment_id]
        return {
            "id": experiment.id,
            "name": experiment.name,
            "state": experiment.state.value,
            "started_at": experiment.started_at.isoformat() if experiment.started_at else None,
            "completed_at": experiment.completed_at.isoformat() if experiment.completed_at else None,
            "active_faults": len(self.fault_injector.get_active_faults())
        }

    def list_experiments(
        self,
        state: Optional[ExperimentState] = None,
        tags: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """List experiments."""
        experiments = list(self.experiments.values())

        if state:
            experiments = [e for e in experiments if e.state == state]

        if tags:
            experiments = [e for e in experiments if any(t in e.tags for t in tags)]

        return [e.to_dict() for e in experiments]

    # Pre-built experiment templates
    def create_latency_experiment(
        self,
        target_service: str,
        latency_ms: int = 500,
        duration_minutes: int = 5
    ) -> ChaosExperiment:
        """Create latency injection experiment."""
        action = ChaosAction(
            id=f"action-{uuid.uuid4().hex[:8]}",
            chaos_type=ChaosType.NETWORK_LATENCY,
            target=target_service,
            parameters={"latency_ms": latency_ms, "jitter_ms": latency_ms // 10},
            duration=timedelta(minutes=duration_minutes)
        )

        hypothesis = SteadyStateHypothesis(
            name="Service responds within SLA",
            description=f"Service {target_service} responds within acceptable latency",
            probes=[
                {
                    "name": "response_time_check",
                    "type": "http",
                    "target": target_service,
                    "timeout_ms": 5000
                }
            ]
        )

        return ChaosExperiment(
            id=f"exp-latency-{uuid.uuid4().hex[:8]}",
            name=f"Latency test: {target_service}",
            description=f"Inject {latency_ms}ms latency to {target_service}",
            steady_state_hypothesis=hypothesis,
            actions=[action],
            tags=["latency", "network", target_service]
        )

    def create_failure_experiment(
        self,
        target_service: str,
        duration_minutes: int = 5
    ) -> ChaosExperiment:
        """Create service failure experiment."""
        action = ChaosAction(
            id=f"action-{uuid.uuid4().hex[:8]}",
            chaos_type=ChaosType.SERVICE_UNAVAILABLE,
            target=target_service,
            parameters={},
            duration=timedelta(minutes=duration_minutes)
        )

        hypothesis = SteadyStateHypothesis(
            name="System handles service failure",
            description=f"System continues operating when {target_service} is unavailable",
            probes=[
                {
                    "name": "system_health_check",
                    "type": "http",
                    "target": "health_endpoint",
                    "expected_status": 200
                }
            ]
        )

        return ChaosExperiment(
            id=f"exp-failure-{uuid.uuid4().hex[:8]}",
            name=f"Failure test: {target_service}",
            description=f"Simulate {target_service} unavailability",
            steady_state_hypothesis=hypothesis,
            actions=[action],
            tags=["failure", "availability", target_service]
        )

    def create_resource_stress_experiment(
        self,
        target_host: str,
        cpu_cores: int = 2,
        memory_mb: int = 512,
        duration_minutes: int = 5
    ) -> ChaosExperiment:
        """Create resource stress experiment."""
        actions = [
            ChaosAction(
                id=f"action-cpu-{uuid.uuid4().hex[:8]}",
                chaos_type=ChaosType.CPU_STRESS,
                target=target_host,
                parameters={"cores": cpu_cores, "load_percent": 80},
                duration=timedelta(minutes=duration_minutes)
            ),
            ChaosAction(
                id=f"action-mem-{uuid.uuid4().hex[:8]}",
                chaos_type=ChaosType.MEMORY_STRESS,
                target=target_host,
                parameters={"memory_mb": memory_mb},
                duration=timedelta(minutes=duration_minutes)
            )
        ]

        hypothesis = SteadyStateHypothesis(
            name="System handles resource pressure",
            description=f"System remains stable under resource stress on {target_host}",
            probes=[
                {
                    "name": "service_availability",
                    "type": "http",
                    "target": "health_endpoint"
                },
                {
                    "name": "response_latency",
                    "type": "latency",
                    "max_ms": 2000
                }
            ]
        )

        return ChaosExperiment(
            id=f"exp-stress-{uuid.uuid4().hex[:8]}",
            name=f"Resource stress test: {target_host}",
            description=f"Stress CPU and memory on {target_host}",
            steady_state_hypothesis=hypothesis,
            actions=actions,
            tags=["resource", "stress", target_host]
        )
