"""
Advanced Governance Framework Engine
Owner: Vera (Compliance Agent)

Comprehensive governance system for policy management, access control,
audit trails, decision tracking, and organizational compliance.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional, Callable
import hashlib
import json
import re


class PolicyType(Enum):
    """Types of governance policies."""
    ACCESS_CONTROL = "access_control"
    DATA_GOVERNANCE = "data_governance"
    SECURITY = "security"
    COMPLIANCE = "compliance"
    OPERATIONAL = "operational"
    FINANCIAL = "financial"
    ETHICAL = "ethical"


class PolicyStatus(Enum):
    """Policy lifecycle status."""
    DRAFT = "draft"
    REVIEW = "review"
    APPROVED = "approved"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    RETIRED = "retired"


class EnforcementLevel(Enum):
    """Policy enforcement levels."""
    ADVISORY = "advisory"  # Recommend but don't block
    WARNING = "warning"  # Warn but allow override
    STRICT = "strict"  # Block violations
    CRITICAL = "critical"  # Block and escalate


class DecisionType(Enum):
    """Types of governance decisions."""
    APPROVAL = "approval"
    REJECTION = "rejection"
    ESCALATION = "escalation"
    DELEGATION = "delegation"
    EXCEPTION = "exception"
    OVERRIDE = "override"


class AuditEventType(Enum):
    """Types of audit events."""
    POLICY_CREATED = "policy_created"
    POLICY_UPDATED = "policy_updated"
    POLICY_ACTIVATED = "policy_activated"
    POLICY_VIOLATION = "policy_violation"
    ACCESS_GRANTED = "access_granted"
    ACCESS_DENIED = "access_denied"
    DECISION_MADE = "decision_made"
    EXCEPTION_GRANTED = "exception_granted"
    ROLE_CHANGED = "role_changed"
    DATA_ACCESS = "data_access"


class RiskLevel(Enum):
    """Risk assessment levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class PolicyRule:
    """Individual rule within a policy."""
    rule_id: str
    name: str
    description: str
    condition: str  # Expression to evaluate
    action: str  # Action to take if condition matches
    enforcement_level: EnforcementLevel
    applies_to: list[str] = field(default_factory=list)  # Resource patterns
    exceptions: list[str] = field(default_factory=list)  # Exception patterns
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "name": self.name,
            "description": self.description,
            "condition": self.condition,
            "action": self.action,
            "enforcement_level": self.enforcement_level.value,
            "applies_to": self.applies_to,
            "exceptions": self.exceptions,
            "metadata": self.metadata,
        }


@dataclass
class Policy:
    """Governance policy definition."""
    policy_id: str
    name: str
    description: str
    policy_type: PolicyType
    version: str
    status: PolicyStatus
    owner: str
    rules: list[PolicyRule] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    effective_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    tags: list[str] = field(default_factory=list)
    parent_policy_id: Optional[str] = None  # For policy hierarchies
    approvers: list[str] = field(default_factory=list)
    approval_history: list[dict[str, Any]] = field(default_factory=list)

    def is_active(self) -> bool:
        """Check if policy is currently active."""
        if self.status != PolicyStatus.ACTIVE:
            return False
        now = datetime.now()
        if self.effective_date and now < self.effective_date:
            return False
        if self.expiry_date and now > self.expiry_date:
            return False
        return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "name": self.name,
            "description": self.description,
            "policy_type": self.policy_type.value,
            "version": self.version,
            "status": self.status.value,
            "owner": self.owner,
            "rules": [r.to_dict() for r in self.rules],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "effective_date": self.effective_date.isoformat() if self.effective_date else None,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "tags": self.tags,
            "parent_policy_id": self.parent_policy_id,
            "is_active": self.is_active(),
        }


@dataclass
class Role:
    """Governance role definition."""
    role_id: str
    name: str
    description: str
    permissions: list[str]
    inherits_from: list[str] = field(default_factory=list)
    constraints: dict[str, Any] = field(default_factory=dict)
    max_session_duration: int = 3600  # seconds
    require_mfa: bool = False
    allowed_resources: list[str] = field(default_factory=list)
    denied_resources: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "role_id": self.role_id,
            "name": self.name,
            "description": self.description,
            "permissions": self.permissions,
            "inherits_from": self.inherits_from,
            "constraints": self.constraints,
            "max_session_duration": self.max_session_duration,
            "require_mfa": self.require_mfa,
            "allowed_resources": self.allowed_resources,
            "denied_resources": self.denied_resources,
        }


@dataclass
class Principal:
    """Entity that can be granted access."""
    principal_id: str
    principal_type: str  # user, service, group
    name: str
    roles: list[str] = field(default_factory=list)
    direct_permissions: list[str] = field(default_factory=list)
    attributes: dict[str, Any] = field(default_factory=dict)
    active: bool = True
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "principal_id": self.principal_id,
            "principal_type": self.principal_type,
            "name": self.name,
            "roles": self.roles,
            "direct_permissions": self.direct_permissions,
            "attributes": self.attributes,
            "active": self.active,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class AccessRequest:
    """Request for access to a resource."""
    request_id: str
    principal_id: str
    resource: str
    action: str
    context: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "principal_id": self.principal_id,
            "resource": self.resource,
            "action": self.action,
            "context": self.context,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class AccessDecision:
    """Result of an access evaluation."""
    request: AccessRequest
    allowed: bool
    reason: str
    matched_policies: list[str] = field(default_factory=list)
    matched_rules: list[str] = field(default_factory=list)
    enforcement_level: EnforcementLevel = EnforcementLevel.STRICT
    conditions: list[str] = field(default_factory=list)
    evaluated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "request": self.request.to_dict(),
            "allowed": self.allowed,
            "reason": self.reason,
            "matched_policies": self.matched_policies,
            "matched_rules": self.matched_rules,
            "enforcement_level": self.enforcement_level.value,
            "conditions": self.conditions,
            "evaluated_at": self.evaluated_at.isoformat(),
        }


@dataclass
class AuditEvent:
    """Audit trail event."""
    event_id: str
    event_type: AuditEventType
    timestamp: datetime = field(default_factory=datetime.now)
    principal_id: Optional[str] = None
    resource: Optional[str] = None
    action: str = ""
    outcome: str = ""
    details: dict[str, Any] = field(default_factory=dict)
    risk_level: RiskLevel = RiskLevel.LOW
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    correlation_id: Optional[str] = None
    hash: str = ""

    def __post_init__(self):
        if not self.hash:
            self.hash = self._compute_hash()

    def _compute_hash(self) -> str:
        """Compute integrity hash for the event."""
        content = json.dumps({
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "principal_id": self.principal_id,
            "resource": self.resource,
            "action": self.action,
            "outcome": self.outcome,
        }, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "principal_id": self.principal_id,
            "resource": self.resource,
            "action": self.action,
            "outcome": self.outcome,
            "details": self.details,
            "risk_level": self.risk_level.value,
            "ip_address": self.ip_address,
            "correlation_id": self.correlation_id,
            "hash": self.hash,
        }


@dataclass
class GovernanceDecision:
    """Formal governance decision record."""
    decision_id: str
    decision_type: DecisionType
    subject: str
    description: str
    decision_maker: str
    decision_date: datetime = field(default_factory=datetime.now)
    effective_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    rationale: str = ""
    conditions: list[str] = field(default_factory=list)
    related_policies: list[str] = field(default_factory=list)
    stakeholders: list[str] = field(default_factory=list)
    risk_assessment: Optional[RiskLevel] = None
    review_required: bool = False
    review_date: Optional[datetime] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "decision_type": self.decision_type.value,
            "subject": self.subject,
            "description": self.description,
            "decision_maker": self.decision_maker,
            "decision_date": self.decision_date.isoformat(),
            "effective_date": self.effective_date.isoformat() if self.effective_date else None,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "rationale": self.rationale,
            "conditions": self.conditions,
            "related_policies": self.related_policies,
            "stakeholders": self.stakeholders,
            "risk_assessment": self.risk_assessment.value if self.risk_assessment else None,
            "review_required": self.review_required,
            "review_date": self.review_date.isoformat() if self.review_date else None,
        }


@dataclass
class Exception:
    """Policy exception grant."""
    exception_id: str
    policy_id: str
    rule_id: Optional[str]
    principal_id: str
    resource_pattern: str
    reason: str
    granted_by: str
    granted_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    conditions: list[str] = field(default_factory=list)
    risk_accepted: RiskLevel = RiskLevel.LOW
    review_required: bool = True

    def is_valid(self) -> bool:
        """Check if exception is still valid."""
        if self.expires_at and datetime.now() > self.expires_at:
            return False
        return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "exception_id": self.exception_id,
            "policy_id": self.policy_id,
            "rule_id": self.rule_id,
            "principal_id": self.principal_id,
            "resource_pattern": self.resource_pattern,
            "reason": self.reason,
            "granted_by": self.granted_by,
            "granted_at": self.granted_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "conditions": self.conditions,
            "risk_accepted": self.risk_accepted.value,
            "is_valid": self.is_valid(),
        }


class PolicyEngine:
    """Evaluate policies against requests."""

    def __init__(self):
        self.condition_evaluators: dict[str, Callable] = {}
        self._register_default_evaluators()

    def _register_default_evaluators(self) -> None:
        """Register default condition evaluators."""
        self.condition_evaluators["equals"] = lambda a, b: a == b
        self.condition_evaluators["not_equals"] = lambda a, b: a != b
        self.condition_evaluators["contains"] = lambda a, b: b in a
        self.condition_evaluators["starts_with"] = lambda a, b: str(a).startswith(str(b))
        self.condition_evaluators["ends_with"] = lambda a, b: str(a).endswith(str(b))
        self.condition_evaluators["regex_match"] = lambda a, b: bool(re.match(b, str(a)))
        self.condition_evaluators["greater_than"] = lambda a, b: float(a) > float(b)
        self.condition_evaluators["less_than"] = lambda a, b: float(a) < float(b)
        self.condition_evaluators["in_list"] = lambda a, b: a in b

    def evaluate_rule(
        self,
        rule: PolicyRule,
        request: AccessRequest,
        principal: Principal,
    ) -> tuple[bool, str]:
        """Evaluate a single rule against a request."""
        # Check if rule applies to this resource
        resource_matches = False
        for pattern in rule.applies_to:
            if self._match_pattern(pattern, request.resource):
                resource_matches = True
                break

        if not resource_matches and rule.applies_to:
            return True, "Rule does not apply to resource"

        # Check exceptions
        for exception in rule.exceptions:
            if self._match_pattern(exception, request.resource):
                return True, f"Exception matched: {exception}"

        # Evaluate condition
        try:
            condition_result = self._evaluate_condition(
                rule.condition, request, principal
            )
            if condition_result:
                return False, f"Rule violation: {rule.description}"
            return True, "Rule passed"
        except Exception as e:
            return True, f"Rule evaluation error: {str(e)}"

    def _match_pattern(self, pattern: str, value: str) -> bool:
        """Match a glob-like pattern against a value."""
        if pattern == "*":
            return True
        if "*" in pattern:
            regex = pattern.replace("*", ".*")
            return bool(re.match(f"^{regex}$", value))
        return pattern == value

    def _evaluate_condition(
        self,
        condition: str,
        request: AccessRequest,
        principal: Principal,
    ) -> bool:
        """Evaluate a condition expression."""
        # Simple condition parsing: "field operator value"
        parts = condition.split()
        if len(parts) < 3:
            return False

        field = parts[0]
        operator = parts[1]
        value = " ".join(parts[2:])

        # Get field value from request or principal
        actual_value = self._get_field_value(field, request, principal)

        # Evaluate
        evaluator = self.condition_evaluators.get(operator)
        if evaluator:
            return evaluator(actual_value, value)

        return False

    def _get_field_value(
        self,
        field: str,
        request: AccessRequest,
        principal: Principal,
    ) -> Any:
        """Get field value from request or principal."""
        if field.startswith("request."):
            attr = field[8:]
            if attr == "resource":
                return request.resource
            elif attr == "action":
                return request.action
            return request.context.get(attr)
        elif field.startswith("principal."):
            attr = field[10:]
            if attr == "type":
                return principal.principal_type
            return principal.attributes.get(attr)
        return None


class AccessController:
    """Control access based on policies and roles."""

    def __init__(self, policy_engine: PolicyEngine):
        self.policy_engine = policy_engine
        self.roles: dict[str, Role] = {}
        self.principals: dict[str, Principal] = {}

    def register_role(self, role: Role) -> None:
        """Register a role."""
        self.roles[role.role_id] = role

    def register_principal(self, principal: Principal) -> None:
        """Register a principal."""
        self.principals[principal.principal_id] = principal

    def get_effective_permissions(self, principal_id: str) -> set[str]:
        """Get all effective permissions for a principal."""
        principal = self.principals.get(principal_id)
        if not principal or not principal.active:
            return set()

        permissions = set(principal.direct_permissions)

        # Add permissions from roles
        for role_id in principal.roles:
            role = self.roles.get(role_id)
            if role:
                permissions.update(role.permissions)
                # Handle role inheritance
                for parent_id in role.inherits_from:
                    parent = self.roles.get(parent_id)
                    if parent:
                        permissions.update(parent.permissions)

        return permissions

    def check_permission(
        self,
        principal_id: str,
        permission: str,
    ) -> bool:
        """Check if principal has a specific permission."""
        permissions = self.get_effective_permissions(principal_id)

        # Check exact match
        if permission in permissions:
            return True

        # Check wildcard permissions
        permission_parts = permission.split(":")
        for perm in permissions:
            if "*" in perm:
                perm_parts = perm.split(":")
                if self._match_permission_pattern(perm_parts, permission_parts):
                    return True

        return False

    def _match_permission_pattern(
        self,
        pattern_parts: list[str],
        permission_parts: list[str],
    ) -> bool:
        """Match permission pattern with wildcards."""
        if len(pattern_parts) != len(permission_parts):
            return False

        for pattern, value in zip(pattern_parts, permission_parts):
            if pattern != "*" and pattern != value:
                return False

        return True


class AuditTrail:
    """Maintain immutable audit trail."""

    def __init__(self):
        self.events: list[AuditEvent] = []
        self.event_handlers: list[Callable[[AuditEvent], None]] = []

    def log_event(self, event: AuditEvent) -> None:
        """Log an audit event."""
        self.events.append(event)

        # Notify handlers
        for handler in self.event_handlers:
            try:
                handler(event)
            except Exception:
                pass  # Don't let handler errors affect logging

    def add_handler(self, handler: Callable[[AuditEvent], None]) -> None:
        """Add an event handler."""
        self.event_handlers.append(handler)

    def query_events(
        self,
        event_type: Optional[AuditEventType] = None,
        principal_id: Optional[str] = None,
        resource: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        risk_level: Optional[RiskLevel] = None,
    ) -> list[AuditEvent]:
        """Query audit events with filters."""
        results = self.events

        if event_type:
            results = [e for e in results if e.event_type == event_type]

        if principal_id:
            results = [e for e in results if e.principal_id == principal_id]

        if resource:
            results = [e for e in results if e.resource and resource in e.resource]

        if start_time:
            results = [e for e in results if e.timestamp >= start_time]

        if end_time:
            results = [e for e in results if e.timestamp <= end_time]

        if risk_level:
            results = [e for e in results if e.risk_level == risk_level]

        return results

    def get_activity_summary(
        self,
        days: int = 30,
    ) -> dict[str, Any]:
        """Get activity summary for period."""
        start = datetime.now() - timedelta(days=days)
        recent_events = [e for e in self.events if e.timestamp >= start]

        by_type: dict[str, int] = {}
        by_risk: dict[str, int] = {}
        by_principal: dict[str, int] = {}

        for event in recent_events:
            event_type = event.event_type.value
            by_type[event_type] = by_type.get(event_type, 0) + 1

            risk = event.risk_level.value
            by_risk[risk] = by_risk.get(risk, 0) + 1

            if event.principal_id:
                by_principal[event.principal_id] = by_principal.get(event.principal_id, 0) + 1

        return {
            "period_days": days,
            "total_events": len(recent_events),
            "by_event_type": by_type,
            "by_risk_level": by_risk,
            "top_principals": dict(
                sorted(by_principal.items(), key=lambda x: x[1], reverse=True)[:10]
            ),
        }

    def verify_integrity(self) -> tuple[bool, list[str]]:
        """Verify audit trail integrity."""
        errors = []

        for i, event in enumerate(self.events):
            expected_hash = event._compute_hash()
            if event.hash != expected_hash:
                errors.append(f"Event {event.event_id}: hash mismatch")

        return len(errors) == 0, errors


class DecisionRegistry:
    """Track and manage governance decisions."""

    def __init__(self):
        self.decisions: dict[str, GovernanceDecision] = {}

    def record_decision(self, decision: GovernanceDecision) -> None:
        """Record a governance decision."""
        self.decisions[decision.decision_id] = decision

    def get_decision(self, decision_id: str) -> Optional[GovernanceDecision]:
        """Get a decision by ID."""
        return self.decisions.get(decision_id)

    def find_decisions(
        self,
        decision_type: Optional[DecisionType] = None,
        decision_maker: Optional[str] = None,
        subject_contains: Optional[str] = None,
    ) -> list[GovernanceDecision]:
        """Find decisions matching criteria."""
        results = list(self.decisions.values())

        if decision_type:
            results = [d for d in results if d.decision_type == decision_type]

        if decision_maker:
            results = [d for d in results if d.decision_maker == decision_maker]

        if subject_contains:
            results = [d for d in results if subject_contains.lower() in d.subject.lower()]

        return results

    def get_pending_reviews(self) -> list[GovernanceDecision]:
        """Get decisions requiring review."""
        now = datetime.now()
        return [
            d for d in self.decisions.values()
            if d.review_required and d.review_date and d.review_date <= now
        ]


class ExceptionManager:
    """Manage policy exceptions."""

    def __init__(self):
        self.exceptions: dict[str, Exception] = {}

    def grant_exception(self, exception: Exception) -> None:
        """Grant a policy exception."""
        self.exceptions[exception.exception_id] = exception

    def revoke_exception(self, exception_id: str) -> bool:
        """Revoke an exception."""
        if exception_id in self.exceptions:
            del self.exceptions[exception_id]
            return True
        return False

    def check_exception(
        self,
        policy_id: str,
        principal_id: str,
        resource: str,
    ) -> Optional[Exception]:
        """Check if an exception applies."""
        for exception in self.exceptions.values():
            if not exception.is_valid():
                continue

            if exception.policy_id != policy_id:
                continue

            if exception.principal_id != principal_id:
                continue

            # Check resource pattern
            if "*" in exception.resource_pattern:
                pattern = exception.resource_pattern.replace("*", ".*")
                if re.match(f"^{pattern}$", resource):
                    return exception
            elif exception.resource_pattern == resource:
                return exception

        return None

    def get_expiring_exceptions(self, days: int = 7) -> list[Exception]:
        """Get exceptions expiring soon."""
        cutoff = datetime.now() + timedelta(days=days)
        return [
            e for e in self.exceptions.values()
            if e.expires_at and e.expires_at <= cutoff and e.is_valid()
        ]


class GovernanceFramework:
    """Main governance framework engine."""

    def __init__(self):
        self.policies: dict[str, Policy] = {}
        self.policy_engine = PolicyEngine()
        self.access_controller = AccessController(self.policy_engine)
        self.audit_trail = AuditTrail()
        self.decision_registry = DecisionRegistry()
        self.exception_manager = ExceptionManager()

    def register_policy(self, policy: Policy) -> None:
        """Register a policy."""
        self.policies[policy.policy_id] = policy

        self.audit_trail.log_event(AuditEvent(
            event_id=f"evt-{datetime.now().timestamp():.0f}",
            event_type=AuditEventType.POLICY_CREATED,
            action="register_policy",
            outcome="success",
            details={"policy_id": policy.policy_id, "name": policy.name},
        ))

    def activate_policy(self, policy_id: str) -> bool:
        """Activate a policy."""
        policy = self.policies.get(policy_id)
        if not policy:
            return False

        policy.status = PolicyStatus.ACTIVE
        policy.effective_date = datetime.now()
        policy.updated_at = datetime.now()

        self.audit_trail.log_event(AuditEvent(
            event_id=f"evt-{datetime.now().timestamp():.0f}",
            event_type=AuditEventType.POLICY_ACTIVATED,
            action="activate_policy",
            outcome="success",
            details={"policy_id": policy_id},
        ))

        return True

    def evaluate_access(self, request: AccessRequest) -> AccessDecision:
        """Evaluate an access request against all active policies."""
        principal = self.access_controller.principals.get(request.principal_id)
        if not principal or not principal.active:
            decision = AccessDecision(
                request=request,
                allowed=False,
                reason="Principal not found or inactive",
            )
            self._log_access_decision(decision)
            return decision

        matched_policies = []
        matched_rules = []
        violations = []
        highest_enforcement = EnforcementLevel.ADVISORY

        for policy in self.policies.values():
            if not policy.is_active():
                continue

            for rule in policy.rules:
                passed, reason = self.policy_engine.evaluate_rule(
                    rule, request, principal
                )

                if not passed:
                    # Check for exception
                    exception = self.exception_manager.check_exception(
                        policy.policy_id, request.principal_id, request.resource
                    )

                    if exception:
                        continue  # Exception applies, skip violation

                    matched_policies.append(policy.policy_id)
                    matched_rules.append(rule.rule_id)
                    violations.append(reason)

                    if rule.enforcement_level.value > highest_enforcement.value:
                        highest_enforcement = rule.enforcement_level

        # Determine outcome
        if violations:
            if highest_enforcement in [EnforcementLevel.STRICT, EnforcementLevel.CRITICAL]:
                decision = AccessDecision(
                    request=request,
                    allowed=False,
                    reason="; ".join(violations),
                    matched_policies=matched_policies,
                    matched_rules=matched_rules,
                    enforcement_level=highest_enforcement,
                )
            else:
                decision = AccessDecision(
                    request=request,
                    allowed=True,
                    reason=f"Allowed with warnings: {'; '.join(violations)}",
                    matched_policies=matched_policies,
                    matched_rules=matched_rules,
                    enforcement_level=highest_enforcement,
                )
        else:
            decision = AccessDecision(
                request=request,
                allowed=True,
                reason="Access granted",
            )

        self._log_access_decision(decision)
        return decision

    def _log_access_decision(self, decision: AccessDecision) -> None:
        """Log access decision to audit trail."""
        event_type = AuditEventType.ACCESS_GRANTED if decision.allowed else AuditEventType.ACCESS_DENIED
        risk_level = RiskLevel.LOW
        if not decision.allowed:
            risk_level = RiskLevel.HIGH if decision.enforcement_level == EnforcementLevel.CRITICAL else RiskLevel.MEDIUM

        self.audit_trail.log_event(AuditEvent(
            event_id=f"evt-{datetime.now().timestamp():.0f}",
            event_type=event_type,
            principal_id=decision.request.principal_id,
            resource=decision.request.resource,
            action=decision.request.action,
            outcome="allowed" if decision.allowed else "denied",
            risk_level=risk_level,
            details={
                "reason": decision.reason,
                "matched_policies": decision.matched_policies,
            },
        ))

    def get_compliance_report(self) -> dict[str, Any]:
        """Generate compliance report."""
        total_policies = len(self.policies)
        active_policies = len([p for p in self.policies.values() if p.is_active()])

        # Get audit summary
        audit_summary = self.audit_trail.get_activity_summary(30)

        # Get pending reviews
        pending_reviews = self.decision_registry.get_pending_reviews()

        # Get expiring exceptions
        expiring_exceptions = self.exception_manager.get_expiring_exceptions(7)

        # Calculate violation rate
        access_events = self.audit_trail.query_events(
            start_time=datetime.now() - timedelta(days=30)
        )
        denied_events = [e for e in access_events if e.event_type == AuditEventType.ACCESS_DENIED]
        violation_rate = len(denied_events) / len(access_events) if access_events else 0

        return {
            "generated_at": datetime.now().isoformat(),
            "policy_summary": {
                "total": total_policies,
                "active": active_policies,
                "by_type": self._count_by_type(),
            },
            "audit_summary": audit_summary,
            "violation_rate": violation_rate,
            "pending_reviews": [d.to_dict() for d in pending_reviews],
            "expiring_exceptions": [e.to_dict() for e in expiring_exceptions],
            "recommendations": self._generate_recommendations(),
        }

    def _count_by_type(self) -> dict[str, int]:
        """Count policies by type."""
        counts: dict[str, int] = {}
        for policy in self.policies.values():
            policy_type = policy.policy_type.value
            counts[policy_type] = counts.get(policy_type, 0) + 1
        return counts

    def _generate_recommendations(self) -> list[str]:
        """Generate governance recommendations."""
        recommendations = []

        # Check for deprecated policies
        deprecated = [p for p in self.policies.values() if p.status == PolicyStatus.DEPRECATED]
        if deprecated:
            recommendations.append(
                f"Review and retire {len(deprecated)} deprecated policies"
            )

        # Check for policies without owners
        unowned = [p for p in self.policies.values() if not p.owner]
        if unowned:
            recommendations.append(
                f"Assign owners to {len(unowned)} policies"
            )

        # Check for high-risk events
        high_risk = self.audit_trail.query_events(
            risk_level=RiskLevel.HIGH,
            start_time=datetime.now() - timedelta(days=7),
        )
        if len(high_risk) > 10:
            recommendations.append(
                f"Investigate {len(high_risk)} high-risk events from the past week"
            )

        return recommendations

    def export_framework(self) -> str:
        """Export entire framework configuration."""
        data = {
            "policies": [p.to_dict() for p in self.policies.values()],
            "roles": [r.to_dict() for r in self.access_controller.roles.values()],
            "principals": [p.to_dict() for p in self.access_controller.principals.values()],
            "exceptions": [e.to_dict() for e in self.exception_manager.exceptions.values()],
            "decisions": [d.to_dict() for d in self.decision_registry.decisions.values()],
            "exported_at": datetime.now().isoformat(),
        }
        return json.dumps(data, indent=2)


# Global instance
governance_framework = GovernanceFramework()
