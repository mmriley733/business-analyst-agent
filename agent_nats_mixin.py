#!/usr/bin/env python3
"""
Agent NATS Mixin - Enhanced by Mercury

Provides NATS communication capabilities for the AI Agent Suite.
Enables all agents to participate in the turn-based coordination system.

Agent Team:
    - Betty (Project Manager) - Coordinates all agents
    - Max (Business Analyst) - Analyzes features
    - Gideon (Git Expert) - Manages version control
    - Vera (MCP Security) - Ensures AI system security
    - Sage (Python Security) - Scans for vulnerabilities
    - Stratos (CloudFormation) - Manages AWS infrastructure
    - Dev (Coder) - Implements code with TDD
    - Mercury (NATS) - Enables communication

Usage:
    from agent_nats_mixin import NATSEnabledAgent, with_nats_communication

    # Option 1: Inherit from NATSEnabledAgent
    class MyAgent(NATSEnabledAgent):
        def __init__(self):
            super().__init__(agent_id="my-agent", role=AgentRole.BACKEND)

    # Option 2: Use decorator
    @with_nats_communication("my-agent", AgentRole.BACKEND)
    class MyAgent:
        pass
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List, Callable
from functools import wraps
import json

from nats_agent_communication import (
    AgentCommunicator,
    AgentMessage,
    MessageType,
    MessagePriority,
    AgentRole,
    TurnResult
)


class NATSEnabledAgent:
    """
    Base class that adds NATS communication to any agent.

    Inherit from this class to give your agent the ability to:
    - Send/receive messages to/from other agents
    - Participate in the turn-based coordination system
    - Share work, flag blockers, and handoff tasks
    """

    def __init__(self, agent_id: str, role: AgentRole,
                 nats_server: str = "localhost:4222",
                 turn_interval: int = 1800,
                 auto_heartbeat: bool = True):
        """
        Initialize NATS-enabled agent.

        Args:
            agent_id: Unique identifier for this agent
            role: Agent's role in the system
            nats_server: NATS server address
            turn_interval: Seconds between turns (default: 30 min)
            auto_heartbeat: Send heartbeat on each turn
        """
        self._nats_agent_id = agent_id
        self._nats_role = role
        self._auto_heartbeat = auto_heartbeat
        self._communicator = AgentCommunicator(
            agent_id=agent_id,
            role=role,
            nats_server=nats_server,
            turn_interval=turn_interval
        )
        self._message_handlers: Dict[str, Callable] = {}

    # -------------------------------------------------------------------------
    # Message Sending
    # -------------------------------------------------------------------------

    def send_to_agent(self, recipient: str, message_type: MessageType,
                      subject: str, body: str,
                      priority: MessagePriority = MessagePriority.NORMAL,
                      metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Send a message to another agent."""
        return self._communicator.send_message(
            recipient=recipient,
            message_type=message_type,
            subject=subject,
            body=body,
            priority=priority,
            metadata=metadata
        )

    def request_work(self, recipient: str, task: str,
                     details: Dict[str, Any]) -> Optional[str]:
        """Request work from another agent."""
        return self._communicator.send_work_request(
            recipient=recipient,
            task=task,
            details=details
        )

    def report_blocker(self, recipient: str, blocker: str,
                       impact: str, help_needed: str) -> Optional[str]:
        """Report a blocker to another agent."""
        return self._communicator.send_blocker(
            recipient=recipient,
            blocker=blocker,
            impact=impact,
            help_needed=help_needed
        )

    def share_api_design(self, recipient: str, api_name: str,
                         endpoints: List[Dict[str, Any]],
                         notes: str = "") -> Optional[str]:
        """Share API design with another agent."""
        return self._communicator.send_api_design(
            recipient=recipient,
            api_name=api_name,
            endpoints=endpoints,
            notes=notes
        )

    def handoff_work(self, recipient: str, context: str,
                     files: List[str], next_steps: List[str]) -> Optional[str]:
        """Hand off work to another agent."""
        return self._communicator.send_handoff(
            recipient=recipient,
            context=context,
            files=files,
            next_steps=next_steps
        )

    def broadcast(self, subject: str, body: str,
                  message_type: MessageType = MessageType.COORDINATION) -> Optional[str]:
        """Broadcast a message to all agents."""
        return self._communicator.send_message(
            recipient="all",
            message_type=message_type,
            subject=subject,
            body=body
        )

    # -------------------------------------------------------------------------
    # Message Receiving
    # -------------------------------------------------------------------------

    def check_messages(self, count: int = 10) -> List[AgentMessage]:
        """Check for pending messages."""
        return self._communicator.receive_messages(count=count)

    def on_message(self, message_type: MessageType):
        """
        Decorator to register a message handler.

        Usage:
            @agent.on_message(MessageType.WORK_REQUEST)
            def handle_work_request(message: AgentMessage):
                print(f"Got work request: {message.subject}")
        """
        def decorator(func: Callable):
            self._message_handlers[message_type.value] = func
            self._communicator.register_handler(message_type, func)
            return func
        return decorator

    def register_message_handler(self, message_type: MessageType,
                                  handler: Callable[[AgentMessage], None]):
        """Register a handler for a message type."""
        self._message_handlers[message_type.value] = handler
        self._communicator.register_handler(message_type, handler)

    # -------------------------------------------------------------------------
    # Turn System
    # -------------------------------------------------------------------------

    def execute_turn(self) -> TurnResult:
        """Execute a single turn in the coordination system."""
        return self._communicator.execute_turn()

    def start_coordination(self):
        """Start participating in the turn-based coordination system."""
        self._communicator.start_turn_loop()

    def stop_coordination(self):
        """Stop participating in coordination."""
        self._communicator.stop_turn_loop()


def with_nats_communication(agent_id: str, role: AgentRole,
                            nats_server: str = "localhost:4222",
                            turn_interval: int = 1800):
    """
    Decorator to add NATS communication to an existing agent class.

    Usage:
        @with_nats_communication("my-agent", AgentRole.BACKEND)
        class MyExistingAgent:
            def do_work(self):
                # Can now use self.send_to_agent(), etc.
                self.send_to_agent("frontend", MessageType.STATUS_UPDATE,
                                   "Work Done", "Completed the task")
    """
    def decorator(cls):
        original_init = cls.__init__ if hasattr(cls, '__init__') else lambda self: None

        @wraps(original_init)
        def new_init(self, *args, **kwargs):
            # Initialize NATS mixin
            self._nats_agent_id = agent_id
            self._nats_role = role
            self._communicator = AgentCommunicator(
                agent_id=agent_id,
                role=role,
                nats_server=nats_server,
                turn_interval=turn_interval
            )
            self._message_handlers = {}

            # Call original init
            original_init(self, *args, **kwargs)

        cls.__init__ = new_init

        # Add NATS methods to the class
        cls.send_to_agent = NATSEnabledAgent.send_to_agent
        cls.request_work = NATSEnabledAgent.request_work
        cls.report_blocker = NATSEnabledAgent.report_blocker
        cls.share_api_design = NATSEnabledAgent.share_api_design
        cls.handoff_work = NATSEnabledAgent.handoff_work
        cls.broadcast = NATSEnabledAgent.broadcast
        cls.check_messages = NATSEnabledAgent.check_messages
        cls.on_message = NATSEnabledAgent.on_message
        cls.register_message_handler = NATSEnabledAgent.register_message_handler
        cls.execute_turn = NATSEnabledAgent.execute_turn
        cls.start_coordination = NATSEnabledAgent.start_coordination
        cls.stop_coordination = NATSEnabledAgent.stop_coordination

        return cls

    return decorator


# =============================================================================
# AGENT IDENTIFIERS (Standard IDs for all agents)
# =============================================================================

AGENT_IDS = {
    "betty": "betty-pm",           # Project Manager
    "max": "max-ba",               # Business Analyst
    "gideon": "gideon-git",        # Git Expert
    "vera": "vera-mcp-security",   # MCP Security
    "sage": "sage-python-security", # Python Web Security
    "stratos": "stratos-cfn",      # CloudFormation Expert
    "mercury": "mercury-nats",     # NATS Communications
    "dev": "dev-coder",            # Coder (TDD)
}


# =============================================================================
# NATS-ENABLED AGENT IMPLEMENTATIONS
# =============================================================================

class NATSMaxAgent(NATSEnabledAgent):
    """
    Max - Business Analyst Agent with NATS communication.

    Shares analysis results with other agents and receives
    feature requests for analysis.
    """

    def __init__(self):
        super().__init__(
            agent_id=AGENT_IDS["max"],
            role=AgentRole.BUSINESS_ANALYST
        )
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup message handlers for BA-specific messages."""

        @self.on_message(MessageType.WORK_REQUEST)
        def handle_work_request(msg: AgentMessage):
            """Handle incoming analysis requests."""
            try:
                details = json.loads(msg.body)
                task = details.get("task", "analysis")
                print(f"[Max] Received {task} request from {msg.sender}")
            except json.JSONDecodeError:
                print(f"[Max] Invalid work request from {msg.sender}")

    def share_analysis(self, recipient: str, feature_name: str,
                       analysis: Dict[str, Any]) -> Optional[str]:
        """Share analysis results with another agent."""
        return self.send_to_agent(
            recipient=recipient,
            message_type=MessageType.WORK_RESPONSE,
            subject=f"Analysis Complete: {feature_name}",
            body=json.dumps(analysis, indent=2),
            metadata={"feature": feature_name, "type": "analysis"}
        )

    def request_security_review(self, feature_name: str,
                                 files: List[str]) -> Optional[str]:
        """Request Sage to review code for security issues."""
        return self.request_work(
            recipient=AGENT_IDS["sage"],
            task="security_review",
            details={"feature": feature_name, "files": files}
        )


class NATSBettyAgent(NATSEnabledAgent):
    """
    Betty - Project Manager Agent with NATS communication.

    Dispatches work to agents and tracks completion.
    """

    def __init__(self):
        super().__init__(
            agent_id=AGENT_IDS["betty"],
            role=AgentRole.PROJECT_MANAGER
        )
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup message handlers for PM-specific messages."""

        @self.on_message(MessageType.STATUS_UPDATE)
        def handle_status(msg: AgentMessage):
            """Handle status updates from working agents."""
            print(f"[Betty] Status from {msg.sender}: {msg.subject}")

        @self.on_message(MessageType.BLOCKER)
        def handle_blocker(msg: AgentMessage):
            """Handle blocker reports."""
            print(f"[Betty] BLOCKER from {msg.sender}: {msg.subject}")

        @self.on_message(MessageType.WORK_RESPONSE)
        def handle_completion(msg: AgentMessage):
            """Handle work completion notifications."""
            print(f"[Betty] Work completed by {msg.sender}: {msg.subject}")

    def dispatch_to_max(self, feature: str, context: Dict[str, Any]) -> Optional[str]:
        """Dispatch analysis work to Max."""
        return self.request_work(
            recipient=AGENT_IDS["max"],
            task=f"Analyze feature: {feature}",
            details=context
        )

    def dispatch_to_gideon(self, operation: str, details: Dict[str, Any]) -> Optional[str]:
        """Dispatch git work to Gideon."""
        return self.request_work(
            recipient=AGENT_IDS["gideon"],
            task=operation,
            details=details
        )

    def dispatch_to_stratos(self, template_type: str, params: Dict[str, Any]) -> Optional[str]:
        """Dispatch infrastructure work to Stratos."""
        return self.request_work(
            recipient=AGENT_IDS["stratos"],
            task=f"Generate {template_type} template",
            details=params
        )

    def request_security_audit(self, scope: str) -> Optional[str]:
        """Request security audit from Vera and Sage."""
        self.request_work(
            recipient=AGENT_IDS["vera"],
            task="MCP security audit",
            details={"scope": scope}
        )
        return self.request_work(
            recipient=AGENT_IDS["sage"],
            task="Python security scan",
            details={"scope": scope}
        )

    def broadcast_milestone(self, milestone: str, details: str) -> Optional[str]:
        """Broadcast milestone completion to all agents."""
        return self.broadcast(
            subject=f"Milestone Complete: {milestone}",
            body=details,
            message_type=MessageType.STATUS_UPDATE
        )


class NATSGideonAgent(NATSEnabledAgent):
    """
    Gideon - Git Expert Agent with NATS communication.

    Receives commit/PR requests and shares repository status.
    """

    def __init__(self):
        super().__init__(
            agent_id=AGENT_IDS["gideon"],
            role=AgentRole.GIT_EXPERT
        )
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup message handlers for Git-specific messages."""

        @self.on_message(MessageType.WORK_REQUEST)
        def handle_git_request(msg: AgentMessage):
            """Handle git operation requests."""
            try:
                details = json.loads(msg.body)
                operation = details.get("task", "unknown")
                print(f"[Gideon] Git request from {msg.sender}: {operation}")
            except json.JSONDecodeError:
                pass

    def notify_commit(self, commit_hash: str, message: str,
                      files: List[str]) -> Optional[str]:
        """Notify Betty about a commit."""
        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.STATUS_UPDATE,
            subject=f"Commit: {commit_hash[:8]}",
            body=json.dumps({
                "commit": commit_hash,
                "message": message,
                "files": files
            })
        )

    def notify_pr_created(self, pr_number: int, title: str,
                          url: str) -> Optional[str]:
        """Notify Betty about a PR."""
        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.STATUS_UPDATE,
            subject=f"PR #{pr_number}: {title}",
            body=json.dumps({
                "pr_number": pr_number,
                "title": title,
                "url": url
            }),
            priority=MessagePriority.HIGH
        )

    def notify_release(self, version: str, changelog: str) -> Optional[str]:
        """Broadcast release to all agents."""
        return self.broadcast(
            subject=f"Release: v{version}",
            body=changelog,
            message_type=MessageType.STATUS_UPDATE
        )


class NATSVeraAgent(NATSEnabledAgent):
    """
    Vera - MCP Security Agent with NATS communication.

    Receives security review requests and reports findings.
    """

    def __init__(self):
        super().__init__(
            agent_id=AGENT_IDS["vera"],
            role=AgentRole.SECURITY
        )
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup message handlers for MCP security messages."""

        @self.on_message(MessageType.WORK_REQUEST)
        def handle_review_request(msg: AgentMessage):
            """Handle MCP security review requests."""
            print(f"[Vera] Security review request from {msg.sender}")

    def report_finding(self, severity: str, title: str,
                       details: Dict[str, Any]) -> Optional[str]:
        """Report a security finding to Betty."""
        priority = MessagePriority.URGENT if severity == "critical" else \
                   MessagePriority.HIGH if severity == "high" else \
                   MessagePriority.NORMAL

        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.BLOCKER if severity in ["critical", "high"] else MessageType.STATUS_UPDATE,
            subject=f"[MCP Security] {severity.upper()}: {title}",
            body=json.dumps({"severity": severity, "title": title, **details}),
            priority=priority
        )

    def report_posture_score(self, score: float,
                              recommendations: List[str]) -> Optional[str]:
        """Report security posture score to Betty."""
        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.STATUS_UPDATE,
            subject=f"Security Posture Score: {score}/100",
            body=json.dumps({
                "score": score,
                "recommendations": recommendations
            })
        )


class NATSSageAgent(NATSEnabledAgent):
    """
    Sage - Python Web Security Agent with NATS communication.

    Scans Python code for vulnerabilities and reports findings.
    """

    def __init__(self):
        super().__init__(
            agent_id=AGENT_IDS["sage"],
            role=AgentRole.SECURITY
        )
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup message handlers for Python security messages."""

        @self.on_message(MessageType.WORK_REQUEST)
        def handle_scan_request(msg: AgentMessage):
            """Handle security scan requests."""
            print(f"[Sage] Scan request from {msg.sender}")

    def report_vulnerability(self, severity: str, vuln_type: str,
                              file: str, line: int,
                              details: Dict[str, Any]) -> Optional[str]:
        """Report a vulnerability to Betty."""
        priority = MessagePriority.URGENT if severity == "CRITICAL" else \
                   MessagePriority.HIGH if severity == "HIGH" else \
                   MessagePriority.NORMAL

        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.BLOCKER if severity in ["CRITICAL", "HIGH"] else MessageType.STATUS_UPDATE,
            subject=f"[Vulnerability] {severity}: {vuln_type}",
            body=json.dumps({
                "severity": severity,
                "type": vuln_type,
                "file": file,
                "line": line,
                **details
            }),
            priority=priority
        )

    def report_scan_complete(self, files_scanned: int,
                              findings: Dict[str, int]) -> Optional[str]:
        """Report scan completion to Betty."""
        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.WORK_RESPONSE,
            subject=f"Scan Complete: {files_scanned} files",
            body=json.dumps({
                "files_scanned": files_scanned,
                "findings": findings
            })
        )


class NATSStratosAgent(NATSEnabledAgent):
    """
    Stratos - CloudFormation Expert Agent with NATS communication.

    Generates infrastructure templates and reports deployment status.
    """

    def __init__(self):
        super().__init__(
            agent_id=AGENT_IDS["stratos"],
            role=AgentRole.INFRASTRUCTURE
        )
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup message handlers for CloudFormation messages."""

        @self.on_message(MessageType.WORK_REQUEST)
        def handle_infra_request(msg: AgentMessage):
            """Handle infrastructure requests."""
            try:
                details = json.loads(msg.body)
                task = details.get("task", "unknown")
                print(f"[Stratos] Infrastructure request from {msg.sender}: {task}")
            except json.JSONDecodeError:
                pass

    def report_template_generated(self, template_type: str,
                                   resources: List[str]) -> Optional[str]:
        """Report template generation to Betty."""
        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.WORK_RESPONSE,
            subject=f"Template Generated: {template_type}",
            body=json.dumps({
                "template_type": template_type,
                "resources": resources
            })
        )

    def report_cost_estimate(self, template_name: str,
                              monthly_cost: float,
                              breakdown: Dict[str, float]) -> Optional[str]:
        """Report cost estimate to Betty."""
        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.STATUS_UPDATE,
            subject=f"Cost Estimate: ${monthly_cost:.2f}/month",
            body=json.dumps({
                "template": template_name,
                "monthly_cost": monthly_cost,
                "yearly_cost": monthly_cost * 12,
                "breakdown": breakdown
            })
        )

    def report_deployment_status(self, stack_name: str, status: str,
                                  outputs: Dict[str, str]) -> Optional[str]:
        """Report deployment status to Betty."""
        priority = MessagePriority.URGENT if "FAILED" in status else \
                   MessagePriority.HIGH if "COMPLETE" in status else \
                   MessagePriority.NORMAL

        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.STATUS_UPDATE,
            subject=f"Stack {stack_name}: {status}",
            body=json.dumps({
                "stack_name": stack_name,
                "status": status,
                "outputs": outputs
            }),
            priority=priority
        )

    def request_security_review(self, template_path: str) -> Optional[str]:
        """Request Vera to review template for security issues."""
        return self.request_work(
            recipient=AGENT_IDS["vera"],
            task="Review CloudFormation template security",
            details={"template_path": template_path}
        )


class NATSDevAgent(NATSEnabledAgent):
    """
    Dev - Coder Agent with NATS communication.

    Implements code following TDD practices and reports progress.
    """

    def __init__(self):
        super().__init__(
            agent_id=AGENT_IDS["dev"],
            role=AgentRole.BACKEND
        )
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup message handlers for Coder messages."""

        @self.on_message(MessageType.WORK_REQUEST)
        def handle_coding_request(msg: AgentMessage):
            """Handle coding task requests."""
            try:
                details = json.loads(msg.body)
                task = details.get("task", "coding")
                print(f"[Dev] Coding request from {msg.sender}: {task}")
            except json.JSONDecodeError:
                pass

    def report_work_claimed(self, work_stream_id: str, title: str) -> Optional[str]:
        """Report claiming a work stream to Betty."""
        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.STATUS_UPDATE,
            subject=f"Work Claimed: Phase {work_stream_id}",
            body=json.dumps({
                "work_stream_id": work_stream_id,
                "title": title,
                "status": "in_progress"
            })
        )

    def report_tdd_cycle(self, feature: str, phase: str,
                         test_file: str, code_file: str) -> Optional[str]:
        """Report TDD cycle progress to Betty."""
        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.STATUS_UPDATE,
            subject=f"TDD {phase.upper()}: {feature}",
            body=json.dumps({
                "feature": feature,
                "phase": phase,
                "test_file": test_file,
                "code_file": code_file
            })
        )

    def report_tests_passing(self, total: int, passed: int,
                              failed: int) -> Optional[str]:
        """Report test results to Betty."""
        status = "passing" if failed == 0 else "failing"
        priority = MessagePriority.NORMAL if failed == 0 else MessagePriority.HIGH

        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.STATUS_UPDATE,
            subject=f"Tests {status}: {passed}/{total} passed",
            body=json.dumps({
                "total": total,
                "passed": passed,
                "failed": failed,
                "status": status
            }),
            priority=priority
        )

    def report_work_complete(self, work_stream_id: str, title: str,
                              commit_hash: str, tests_written: int,
                              code_files: int) -> Optional[str]:
        """Report work completion to Betty."""
        return self.send_to_agent(
            recipient=AGENT_IDS["betty"],
            message_type=MessageType.WORK_RESPONSE,
            subject=f"Work Complete: Phase {work_stream_id}",
            body=json.dumps({
                "work_stream_id": work_stream_id,
                "title": title,
                "commit_hash": commit_hash,
                "tests_written": tests_written,
                "code_files": code_files,
                "tdd": True
            }),
            priority=MessagePriority.HIGH
        )

    def request_code_review(self, files: List[str],
                            commit_hash: str) -> Optional[str]:
        """Request code review from Gideon."""
        return self.request_work(
            recipient=AGENT_IDS["gideon"],
            task="Code review",
            details={
                "files": files,
                "commit": commit_hash
            }
        )

    def request_security_scan(self, files: List[str]) -> Optional[str]:
        """Request security scan from Sage."""
        return self.request_work(
            recipient=AGENT_IDS["sage"],
            task="Security scan new code",
            details={
                "files": files,
                "scan_type": "new_code"
            }
        )


# Backwards compatibility aliases
NATSBusinessAnalystAgent = NATSMaxAgent
NATSProjectManagerAgent = NATSBettyAgent
NATSGitExpertAgent = NATSGideonAgent
NATSSecurityAgent = NATSVeraAgent
NATSCoderAgent = NATSDevAgent


# =============================================================================
# DEMO
# =============================================================================

def demo():
    """Demonstrate NATS-enabled agents with their names."""
    print("\n## AI Agent Suite - NATS Communication Demo\n")
    print("Mercury is connecting all agents...\n")

    # Create agents
    print("### Initializing Agent Team...")
    betty = NATSBettyAgent()
    max_agent = NATSMaxAgent()
    gideon = NATSGideonAgent()
    vera = NATSVeraAgent()
    sage = NATSSageAgent()
    stratos = NATSStratosAgent()

    print("  ✓ Betty (Project Manager)")
    print("  ✓ Max (Business Analyst)")
    print("  ✓ Gideon (Git Expert)")
    print("  ✓ Vera (MCP Security)")
    print("  ✓ Sage (Python Security)")
    print("  ✓ Stratos (CloudFormation)")

    # Betty dispatches work to Max
    print("\n### Betty dispatches analysis work to Max...")
    msg_id = betty.dispatch_to_max(
        feature="User Authentication",
        context={
            "priority": "high",
            "deadline": "2024-01-15",
            "requirements": ["OAuth2", "JWT", "MFA support"]
        }
    )
    if msg_id:
        print(f"  ✓ Work dispatched (ID: {msg_id[:8]}...)")

    # Max shares analysis with Betty
    print("\n### Max shares analysis results with Betty...")
    msg_id = max_agent.share_analysis(
        recipient=AGENT_IDS["betty"],
        feature_name="User Authentication",
        analysis={
            "jtbd": "Users need to securely access their accounts",
            "kano_category": "must-be",
            "rice_score": 85,
            "recommendation": "Proceed with implementation"
        }
    )
    if msg_id:
        print(f"  ✓ Analysis shared (ID: {msg_id[:8]}...)")

    # Betty requests security audit from Vera and Sage
    print("\n### Betty requests security audit...")
    msg_id = betty.request_security_audit(scope="authentication module")
    if msg_id:
        print(f"  ✓ Security audit requested (ID: {msg_id[:8]}...)")

    # Vera reports security posture
    print("\n### Vera reports security posture score...")
    msg_id = vera.report_posture_score(
        score=78.5,
        recommendations=[
            "Enable MFA for all admin accounts",
            "Rotate API keys every 90 days",
            "Add rate limiting to auth endpoints"
        ]
    )
    if msg_id:
        print(f"  ✓ Posture score reported (ID: {msg_id[:8]}...)")

    # Sage reports vulnerability
    print("\n### Sage reports vulnerability finding...")
    msg_id = sage.report_vulnerability(
        severity="HIGH",
        vuln_type="SQL_INJECTION",
        file="src/auth/queries.py",
        line=45,
        details={
            "pattern": "f-string in SQL query",
            "remediation": "Use parameterized queries"
        }
    )
    if msg_id:
        print(f"  ✓ Vulnerability reported (ID: {msg_id[:8]}...)")

    # Stratos generates infrastructure
    print("\n### Betty asks Stratos for EKS infrastructure...")
    msg_id = betty.dispatch_to_stratos(
        template_type="eks",
        params={"environment": "production", "node_count": 3}
    )
    if msg_id:
        print(f"  ✓ Infrastructure request sent (ID: {msg_id[:8]}...)")

    # Stratos reports cost estimate
    print("\n### Stratos reports cost estimate...")
    msg_id = stratos.report_cost_estimate(
        template_name="production-eks-cluster",
        monthly_cost=450.00,
        breakdown={
            "EKS Cluster": 73.00,
            "EC2 Nodes (3x t3.large)": 182.21,
            "NAT Gateway": 32.85,
            "Load Balancer": 16.43,
            "Other": 145.51
        }
    )
    if msg_id:
        print(f"  ✓ Cost estimate shared (ID: {msg_id[:8]}...)")

    # Gideon notifies about release
    print("\n### Gideon broadcasts release notification...")
    msg_id = gideon.notify_release(
        version="2.1.0",
        changelog="## What's New\n- User authentication module\n- Security improvements\n- EKS deployment support"
    )
    if msg_id:
        print(f"  ✓ Release broadcast sent (ID: {msg_id[:8]}...)")

    # Betty broadcasts milestone
    print("\n### Betty broadcasts milestone completion...")
    msg_id = betty.broadcast_milestone(
        milestone="Phase 4.1 Complete",
        details="NATS integration successfully added to all agents!"
    )
    if msg_id:
        print(f"  ✓ Milestone broadcast (ID: {msg_id[:8]}...)")

    print("\n" + "="*60)
    print("### Demo Complete!")
    print("="*60)
    print("\nThe AI Agent Suite can now coordinate via NATS JetStream:")
    print("  - Betty coordinates and tracks all work")
    print("  - Max analyzes features and shares insights")
    print("  - Gideon manages version control and releases")
    print("  - Vera ensures MCP security compliance")
    print("  - Sage scans for Python vulnerabilities")
    print("  - Stratos manages AWS infrastructure")
    print("  - Mercury (NATS) enables all communication")
    print("\nUse 'python nats_agent_communication.py --replay' to view messages.")


if __name__ == "__main__":
    demo()
