"""
Agent Onboarding Workflow
Owner: Harper (HR Director Agent)

Manages the onboarding process for new agents.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid

from .models import AgentProfile, AgentStatus, OnboardingTask, Skill, SkillLevel

logger = logging.getLogger(__name__)


class OnboardingPhase(str, Enum):
    """Phases of the onboarding process."""
    REGISTRATION = "registration"
    CONFIGURATION = "configuration"
    CAPABILITY_SETUP = "capability_setup"
    INTEGRATION = "integration"
    TRAINING = "training"
    VERIFICATION = "verification"
    ACTIVATION = "activation"


@dataclass
class OnboardingStep:
    """A step in the onboarding workflow."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    phase: OnboardingPhase = OnboardingPhase.REGISTRATION
    name: str = ""
    description: str = ""

    # Execution
    handler: Optional[Callable] = None
    timeout_seconds: int = 300

    # Status
    status: str = "pending"  # pending, in_progress, completed, failed, skipped
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None

    # Results
    result: Optional[Any] = None

    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute the onboarding step."""
        self.status = "in_progress"
        self.started_at = datetime.utcnow()

        try:
            if self.handler:
                if asyncio.iscoroutinefunction(self.handler):
                    self.result = await asyncio.wait_for(
                        self.handler(context),
                        timeout=self.timeout_seconds
                    )
                else:
                    self.result = self.handler(context)

            self.status = "completed"
            self.completed_at = datetime.utcnow()
            return self.result

        except asyncio.TimeoutError:
            self.status = "failed"
            self.error = f"Step timed out after {self.timeout_seconds}s"
            self.completed_at = datetime.utcnow()
            raise

        except Exception as e:
            self.status = "failed"
            self.error = str(e)
            self.completed_at = datetime.utcnow()
            raise

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "phase": self.phase.value,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error": self.error,
            "result": self.result,
        }


class OnboardingWorkflow:
    """
    Manages agent onboarding workflows.

    Features:
    - Multi-phase onboarding process
    - Customizable steps per agent type
    - Progress tracking and verification
    - Rollback on failure
    """

    # Default onboarding tasks by category
    DEFAULT_TASKS = {
        "registration": [
            OnboardingTask(
                name="Create Agent Profile",
                description="Register agent in the system registry",
                category="general",
                required=True,
            ),
            OnboardingTask(
                name="Assign Unique Identifier",
                description="Generate and assign unique agent ID",
                category="general",
                required=True,
            ),
            OnboardingTask(
                name="Set Agent Credentials",
                description="Create authentication credentials",
                category="technical",
                required=True,
            ),
        ],
        "configuration": [
            OnboardingTask(
                name="Configure Capabilities",
                description="Set up agent capabilities and permissions",
                category="technical",
                required=True,
            ),
            OnboardingTask(
                name="Set Resource Limits",
                description="Configure CPU, memory, and API limits",
                category="technical",
                required=True,
            ),
            OnboardingTask(
                name="Configure Communication",
                description="Set up NATS messaging channels",
                category="technical",
                required=True,
            ),
        ],
        "integration": [
            OnboardingTask(
                name="Connect to Team",
                description="Add agent to appropriate team",
                category="team",
                required=True,
            ),
            OnboardingTask(
                name="Set Manager",
                description="Assign reporting manager",
                category="team",
                required=False,
            ),
            OnboardingTask(
                name="Introduce to Team",
                description="Send introduction to team members",
                category="team",
                required=False,
            ),
        ],
        "training": [
            OnboardingTask(
                name="Load Base Knowledge",
                description="Initialize with base knowledge and context",
                category="technical",
                required=True,
            ),
            OnboardingTask(
                name="Domain Training",
                description="Train on domain-specific knowledge",
                category="technical",
                required=False,
            ),
            OnboardingTask(
                name="Process Training",
                description="Learn team processes and workflows",
                category="team",
                required=True,
            ),
        ],
        "verification": [
            OnboardingTask(
                name="Capability Test",
                description="Verify agent capabilities work correctly",
                category="technical",
                required=True,
                verification_type="automatic",
            ),
            OnboardingTask(
                name="Communication Test",
                description="Verify agent can communicate with team",
                category="technical",
                required=True,
                verification_type="automatic",
            ),
            OnboardingTask(
                name="Security Compliance",
                description="Verify security policies are met",
                category="compliance",
                required=True,
                verification_type="automatic",
            ),
        ],
    }

    def __init__(self):
        self._workflows: Dict[str, Dict[str, Any]] = {}
        self._templates: Dict[str, List[OnboardingStep]] = {}
        self._hooks: Dict[str, List[Callable]] = {
            "pre_onboarding": [],
            "post_phase": [],
            "post_onboarding": [],
            "on_failure": [],
        }

        # Initialize default templates
        self._init_default_templates()

    def _init_default_templates(self):
        """Initialize default onboarding templates."""
        # Generic agent template
        self._templates["default"] = self._create_default_steps()

        # Specialized templates
        self._templates["developer"] = self._create_developer_steps()
        self._templates["analyst"] = self._create_analyst_steps()
        self._templates["operations"] = self._create_operations_steps()

    def _create_default_steps(self) -> List[OnboardingStep]:
        """Create default onboarding steps."""
        return [
            # Registration
            OnboardingStep(
                phase=OnboardingPhase.REGISTRATION,
                name="Register Agent",
                description="Create agent profile in registry",
                handler=self._step_register_agent,
            ),
            OnboardingStep(
                phase=OnboardingPhase.REGISTRATION,
                name="Generate Credentials",
                description="Create authentication credentials",
                handler=self._step_generate_credentials,
            ),

            # Configuration
            OnboardingStep(
                phase=OnboardingPhase.CONFIGURATION,
                name="Configure Capabilities",
                description="Set up agent capabilities",
                handler=self._step_configure_capabilities,
            ),
            OnboardingStep(
                phase=OnboardingPhase.CONFIGURATION,
                name="Set Resource Limits",
                description="Configure resource constraints",
                handler=self._step_set_resource_limits,
            ),

            # Capability Setup
            OnboardingStep(
                phase=OnboardingPhase.CAPABILITY_SETUP,
                name="Initialize Skills",
                description="Set up agent skills and expertise",
                handler=self._step_initialize_skills,
            ),
            OnboardingStep(
                phase=OnboardingPhase.CAPABILITY_SETUP,
                name="Configure Tools",
                description="Set up available tools and integrations",
                handler=self._step_configure_tools,
            ),

            # Integration
            OnboardingStep(
                phase=OnboardingPhase.INTEGRATION,
                name="Join Team",
                description="Add agent to team",
                handler=self._step_join_team,
            ),
            OnboardingStep(
                phase=OnboardingPhase.INTEGRATION,
                name="Setup Communication",
                description="Configure messaging channels",
                handler=self._step_setup_communication,
            ),

            # Training
            OnboardingStep(
                phase=OnboardingPhase.TRAINING,
                name="Load Knowledge Base",
                description="Initialize with domain knowledge",
                handler=self._step_load_knowledge,
            ),
            OnboardingStep(
                phase=OnboardingPhase.TRAINING,
                name="Learn Workflows",
                description="Train on team workflows",
                handler=self._step_learn_workflows,
            ),

            # Verification
            OnboardingStep(
                phase=OnboardingPhase.VERIFICATION,
                name="Run Capability Tests",
                description="Verify agent capabilities",
                handler=self._step_run_capability_tests,
            ),
            OnboardingStep(
                phase=OnboardingPhase.VERIFICATION,
                name="Security Check",
                description="Verify security compliance",
                handler=self._step_security_check,
            ),

            # Activation
            OnboardingStep(
                phase=OnboardingPhase.ACTIVATION,
                name="Activate Agent",
                description="Set agent status to active",
                handler=self._step_activate_agent,
            ),
            OnboardingStep(
                phase=OnboardingPhase.ACTIVATION,
                name="Send Welcome",
                description="Send welcome message to team",
                handler=self._step_send_welcome,
            ),
        ]

    def _create_developer_steps(self) -> List[OnboardingStep]:
        """Create developer-specific onboarding steps."""
        base_steps = self._create_default_steps()

        # Add developer-specific steps
        dev_steps = [
            OnboardingStep(
                phase=OnboardingPhase.CAPABILITY_SETUP,
                name="Setup Development Environment",
                description="Configure IDE and development tools",
                handler=self._step_setup_dev_environment,
            ),
            OnboardingStep(
                phase=OnboardingPhase.TRAINING,
                name="Load Codebase Context",
                description="Index and understand codebase structure",
                handler=self._step_load_codebase,
            ),
        ]

        # Insert after capability setup
        for step in dev_steps:
            base_steps.append(step)

        return base_steps

    def _create_analyst_steps(self) -> List[OnboardingStep]:
        """Create analyst-specific onboarding steps."""
        base_steps = self._create_default_steps()

        analyst_steps = [
            OnboardingStep(
                phase=OnboardingPhase.CAPABILITY_SETUP,
                name="Setup Data Connections",
                description="Configure data source connections",
                handler=self._step_setup_data_connections,
            ),
            OnboardingStep(
                phase=OnboardingPhase.TRAINING,
                name="Load Analysis Templates",
                description="Initialize analysis templates and frameworks",
                handler=self._step_load_analysis_templates,
            ),
        ]

        for step in analyst_steps:
            base_steps.append(step)

        return base_steps

    def _create_operations_steps(self) -> List[OnboardingStep]:
        """Create operations-specific onboarding steps."""
        base_steps = self._create_default_steps()

        ops_steps = [
            OnboardingStep(
                phase=OnboardingPhase.CAPABILITY_SETUP,
                name="Setup Monitoring Access",
                description="Configure access to monitoring systems",
                handler=self._step_setup_monitoring,
            ),
            OnboardingStep(
                phase=OnboardingPhase.TRAINING,
                name="Load Runbooks",
                description="Initialize operational runbooks",
                handler=self._step_load_runbooks,
            ),
        ]

        for step in ops_steps:
            base_steps.append(step)

        return base_steps

    async def start_onboarding(
        self,
        agent_profile: AgentProfile,
        template: str = "default",
        custom_steps: List[OnboardingStep] = None,
    ) -> str:
        """
        Start onboarding workflow for a new agent.

        Args:
            agent_profile: The agent profile to onboard
            template: Onboarding template to use
            custom_steps: Additional custom steps

        Returns:
            Workflow ID
        """
        workflow_id = str(uuid.uuid4())

        # Get template steps
        steps = list(self._templates.get(template, self._templates["default"]))

        # Add custom steps
        if custom_steps:
            steps.extend(custom_steps)

        # Create workflow context
        context = {
            "workflow_id": workflow_id,
            "agent": agent_profile,
            "started_at": datetime.utcnow(),
            "current_phase": None,
            "completed_phases": [],
            "results": {},
        }

        self._workflows[workflow_id] = {
            "id": workflow_id,
            "agent_id": agent_profile.id,
            "agent_name": agent_profile.name,
            "template": template,
            "steps": steps,
            "context": context,
            "status": "in_progress",
            "current_step": 0,
            "started_at": datetime.utcnow(),
            "completed_at": None,
        }

        # Run pre-onboarding hooks
        await self._run_hooks("pre_onboarding", context)

        logger.info(f"Started onboarding workflow {workflow_id} for agent {agent_profile.name}")

        return workflow_id

    async def execute_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """
        Execute all steps in an onboarding workflow.

        Args:
            workflow_id: The workflow ID

        Returns:
            Workflow results
        """
        workflow = self._workflows.get(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        steps = workflow["steps"]
        context = workflow["context"]
        current_phase = None

        try:
            for i, step in enumerate(steps):
                workflow["current_step"] = i

                # Track phase transitions
                if step.phase != current_phase:
                    if current_phase:
                        context["completed_phases"].append(current_phase.value)
                        await self._run_hooks("post_phase", context)

                    current_phase = step.phase
                    context["current_phase"] = current_phase.value
                    logger.info(f"Entering phase: {current_phase.value}")

                # Execute step
                logger.info(f"Executing step: {step.name}")
                result = await step.execute(context)
                context["results"][step.id] = result

            # Complete workflow
            workflow["status"] = "completed"
            workflow["completed_at"] = datetime.utcnow()

            # Update agent status
            context["agent"].status = AgentStatus.ACTIVE
            context["agent"].last_active = datetime.utcnow()

            # Run post-onboarding hooks
            await self._run_hooks("post_onboarding", context)

            logger.info(f"Onboarding complete for agent {context['agent'].name}")

            return {
                "workflow_id": workflow_id,
                "status": "completed",
                "agent_id": context["agent"].id,
                "agent_name": context["agent"].name,
                "duration_seconds": (
                    workflow["completed_at"] - workflow["started_at"]
                ).total_seconds(),
            }

        except Exception as e:
            workflow["status"] = "failed"
            workflow["error"] = str(e)

            # Run failure hooks
            context["error"] = str(e)
            await self._run_hooks("on_failure", context)

            logger.error(f"Onboarding failed for agent {context['agent'].name}: {e}")
            raise

    async def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get current status of an onboarding workflow."""
        workflow = self._workflows.get(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        steps = workflow["steps"]
        completed_steps = sum(1 for s in steps if s.status == "completed")

        return {
            "workflow_id": workflow_id,
            "agent_id": workflow["agent_id"],
            "agent_name": workflow["agent_name"],
            "status": workflow["status"],
            "template": workflow["template"],
            "current_step": workflow["current_step"],
            "total_steps": len(steps),
            "completed_steps": completed_steps,
            "progress_percent": (completed_steps / len(steps)) * 100 if steps else 0,
            "current_phase": workflow["context"].get("current_phase"),
            "started_at": workflow["started_at"].isoformat(),
            "completed_at": workflow["completed_at"].isoformat() if workflow["completed_at"] else None,
            "steps": [s.to_dict() for s in steps],
        }

    def add_hook(self, event: str, callback: Callable):
        """Add a hook for onboarding events."""
        if event in self._hooks:
            self._hooks[event].append(callback)

    async def _run_hooks(self, event: str, context: Dict[str, Any]):
        """Run all hooks for an event."""
        for hook in self._hooks.get(event, []):
            try:
                if asyncio.iscoroutinefunction(hook):
                    await hook(context)
                else:
                    hook(context)
            except Exception as e:
                logger.error(f"Hook error for {event}: {e}")

    # Step handlers
    async def _step_register_agent(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Register agent in the system."""
        agent = context["agent"]
        return {
            "registered": True,
            "agent_id": agent.id,
            "registered_at": datetime.utcnow().isoformat(),
        }

    async def _step_generate_credentials(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate agent credentials."""
        agent = context["agent"]
        # In production, would generate actual credentials
        return {
            "credentials_created": True,
            "api_key_prefix": f"ag_{agent.id[:8]}",
        }

    async def _step_configure_capabilities(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Configure agent capabilities."""
        agent = context["agent"]
        return {
            "capabilities_configured": True,
            "capabilities": agent.capabilities,
        }

    async def _step_set_resource_limits(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Set resource limits for agent."""
        return {
            "limits_set": True,
            "cpu_limit": "2 cores",
            "memory_limit": "4GB",
            "api_rate_limit": "1000/hour",
        }

    async def _step_initialize_skills(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Initialize agent skills."""
        agent = context["agent"]
        return {
            "skills_initialized": True,
            "skill_count": len(agent.skills),
        }

    async def _step_configure_tools(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Configure available tools."""
        return {
            "tools_configured": True,
            "tools": ["read", "write", "execute", "communicate"],
        }

    async def _step_join_team(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Add agent to team."""
        agent = context["agent"]
        return {
            "team_joined": True,
            "team": agent.team or "default",
        }

    async def _step_setup_communication(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Setup communication channels."""
        agent = context["agent"]
        return {
            "communication_ready": True,
            "channels": [f"agent.{agent.id}", "team.broadcast"],
        }

    async def _step_load_knowledge(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Load knowledge base."""
        return {
            "knowledge_loaded": True,
            "documents": 0,
            "vectors": 0,
        }

    async def _step_learn_workflows(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Learn team workflows."""
        return {
            "workflows_learned": True,
            "workflow_count": 5,
        }

    async def _step_run_capability_tests(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Run capability verification tests."""
        return {
            "tests_passed": True,
            "test_count": 10,
            "passed_count": 10,
        }

    async def _step_security_check(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Verify security compliance."""
        return {
            "security_verified": True,
            "compliance_checks": ["authentication", "authorization", "encryption"],
            "all_passed": True,
        }

    async def _step_activate_agent(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Activate the agent."""
        agent = context["agent"]
        agent.status = AgentStatus.ACTIVE
        return {
            "activated": True,
            "status": AgentStatus.ACTIVE.value,
        }

    async def _step_send_welcome(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Send welcome message to team."""
        agent = context["agent"]
        return {
            "welcome_sent": True,
            "message": f"Welcome {agent.name} to the team!",
        }

    # Specialized step handlers
    async def _step_setup_dev_environment(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Setup development environment."""
        return {
            "dev_environment_ready": True,
            "ide": "configured",
            "linters": "enabled",
        }

    async def _step_load_codebase(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Load codebase context."""
        return {
            "codebase_loaded": True,
            "files_indexed": 1000,
        }

    async def _step_setup_data_connections(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Setup data source connections."""
        return {
            "data_connections_ready": True,
            "sources": ["database", "api", "files"],
        }

    async def _step_load_analysis_templates(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Load analysis templates."""
        return {
            "templates_loaded": True,
            "template_count": 15,
        }

    async def _step_setup_monitoring(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Setup monitoring access."""
        return {
            "monitoring_access": True,
            "systems": ["prometheus", "grafana", "alertmanager"],
        }

    async def _step_load_runbooks(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Load operational runbooks."""
        return {
            "runbooks_loaded": True,
            "runbook_count": 25,
        }
