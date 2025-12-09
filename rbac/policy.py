"""
Policy Engine
Owner: Dev (Coder Agent)

Attribute-based access control policy evaluation.
"""

from typing import Any, Dict, List, Optional
import logging

from .models import (
    AccessPolicy,
    PolicyRule,
    PolicyEffect,
    ResourceType,
    Action,
)

logger = logging.getLogger(__name__)


class PolicyEngine:
    """
    Policy evaluation engine.

    Supports attribute-based access control (ABAC) with:
    - Multiple policies
    - Rule priorities
    - Condition evaluation
    - Default deny
    """

    def __init__(self):
        self._policies: Dict[str, AccessPolicy] = {}
        self._default_effect = PolicyEffect.DENY

    def add_policy(self, policy: AccessPolicy):
        """Add a policy to the engine."""
        self._policies[policy.id] = policy
        logger.info(f"Policy added: {policy.name}")

    def remove_policy(self, policy_id: str):
        """Remove a policy from the engine."""
        if policy_id in self._policies:
            del self._policies[policy_id]

    def get_policy(self, policy_id: str) -> Optional[AccessPolicy]:
        """Get a policy by ID."""
        return self._policies.get(policy_id)

    def list_policies(
        self,
        tenant_id: Optional[str] = None,
    ) -> List[AccessPolicy]:
        """List all policies."""
        policies = list(self._policies.values())
        if tenant_id:
            policies = [
                p for p in policies
                if p.tenant_id is None or p.tenant_id == tenant_id
            ]
        return policies

    def evaluate(
        self,
        resource_type: ResourceType,
        action: Action,
        context: Optional[Dict[str, Any]] = None,
        tenant_id: Optional[str] = None,
    ) -> PolicyEffect:
        """
        Evaluate all policies for an access request.

        Args:
            resource_type: Type of resource
            action: Requested action
            context: Additional context for condition evaluation
            tenant_id: Tenant context

        Returns:
            PolicyEffect (ALLOW or DENY)
        """
        context = context or {}

        # Collect all matching rules from all policies
        matching_rules: List[tuple[PolicyRule, PolicyEffect]] = []

        for policy in self._policies.values():
            if not policy.is_enabled:
                continue

            if tenant_id and policy.tenant_id and policy.tenant_id != tenant_id:
                continue

            effect = policy.evaluate(resource_type, action, context)
            if effect is not None:
                # Find the matching rule for priority
                for rule in policy.rules:
                    if rule.matches(resource_type, action, context):
                        matching_rules.append((rule, effect))
                        break

        if not matching_rules:
            return self._default_effect

        # Sort by priority (lower = higher priority)
        matching_rules.sort(key=lambda x: x[0].priority)

        # Apply deny-override: if any DENY, return DENY
        for rule, effect in matching_rules:
            if effect == PolicyEffect.DENY:
                logger.debug(
                    f"Access denied by policy rule (priority {rule.priority})"
                )
                return PolicyEffect.DENY

        # All matching rules are ALLOW
        return PolicyEffect.ALLOW

    def create_policy(
        self,
        name: str,
        rules: List[Dict[str, Any]],
        description: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> AccessPolicy:
        """
        Create a policy from a rule definition.

        Args:
            name: Policy name
            rules: List of rule definitions
            description: Policy description
            tenant_id: Tenant ID

        Returns:
            Created policy
        """
        import uuid

        policy_rules = []
        for rule_def in rules:
            policy_rules.append(PolicyRule(
                effect=PolicyEffect(rule_def.get("effect", "deny")),
                actions=[Action(a) for a in rule_def.get("actions", [])],
                resources=[ResourceType(r) for r in rule_def.get("resources", [])],
                conditions=rule_def.get("conditions", {}),
                priority=rule_def.get("priority", 100),
            ))

        policy = AccessPolicy(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            rules=policy_rules,
            tenant_id=tenant_id,
        )

        self.add_policy(policy)
        return policy

    def can_access(
        self,
        resource_type: ResourceType,
        action: Action,
        context: Optional[Dict[str, Any]] = None,
        tenant_id: Optional[str] = None,
    ) -> bool:
        """
        Check if access is allowed.

        Args:
            resource_type: Type of resource
            action: Requested action
            context: Additional context
            tenant_id: Tenant context

        Returns:
            True if access is allowed
        """
        result = self.evaluate(resource_type, action, context, tenant_id)
        return result == PolicyEffect.ALLOW

    def explain(
        self,
        resource_type: ResourceType,
        action: Action,
        context: Optional[Dict[str, Any]] = None,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Explain the policy decision.

        Returns detailed information about why access was
        granted or denied.
        """
        context = context or {}
        explanations = []

        for policy in self._policies.values():
            if not policy.is_enabled:
                continue

            if tenant_id and policy.tenant_id and policy.tenant_id != tenant_id:
                continue

            for rule in policy.rules:
                if rule.matches(resource_type, action, context):
                    explanations.append({
                        "policy": policy.name,
                        "rule_priority": rule.priority,
                        "effect": rule.effect.value,
                        "matched_actions": [a.value for a in rule.actions],
                        "matched_resources": [r.value for r in rule.resources],
                        "conditions": rule.conditions,
                    })

        final_effect = self.evaluate(resource_type, action, context, tenant_id)

        return {
            "decision": final_effect.value,
            "resource_type": resource_type.value,
            "action": action.value,
            "context": context,
            "matching_rules": explanations,
            "rule_count": len(explanations),
        }


# Predefined policies

def create_default_policies(engine: PolicyEngine):
    """Create default access policies."""

    # Admin policy - allow all for admins
    engine.create_policy(
        name="Admin Access",
        description="Full access for administrators",
        rules=[
            {
                "effect": "allow",
                "actions": ["*"],
                "resources": ["workflow", "execution", "agent", "task", "secret", "webhook", "template"],
                "conditions": {"role": {"in": ["admin", "superadmin"]}},
                "priority": 10,
            },
        ],
    )

    # Developer policy
    engine.create_policy(
        name="Developer Access",
        description="Development access for developers",
        rules=[
            {
                "effect": "allow",
                "actions": ["create", "read", "update", "delete", "execute"],
                "resources": ["workflow", "execution", "template"],
                "conditions": {"role": "developer"},
                "priority": 20,
            },
            {
                "effect": "allow",
                "actions": ["read"],
                "resources": ["agent", "task"],
                "conditions": {"role": "developer"},
                "priority": 20,
            },
        ],
    )

    # Operator policy
    engine.create_policy(
        name="Operator Access",
        description="Operational access for operators",
        rules=[
            {
                "effect": "allow",
                "actions": ["read", "execute"],
                "resources": ["workflow"],
                "conditions": {"role": "operator"},
                "priority": 30,
            },
            {
                "effect": "allow",
                "actions": ["read", "manage"],
                "resources": ["execution"],
                "conditions": {"role": "operator"},
                "priority": 30,
            },
        ],
    )

    # Viewer policy
    engine.create_policy(
        name="Viewer Access",
        description="Read-only access for viewers",
        rules=[
            {
                "effect": "allow",
                "actions": ["read"],
                "resources": ["workflow", "execution", "agent"],
                "conditions": {"role": "viewer"},
                "priority": 40,
            },
        ],
    )

    # Deny secrets access by default
    engine.create_policy(
        name="Secrets Protection",
        description="Protect secrets by default",
        rules=[
            {
                "effect": "deny",
                "actions": ["*"],
                "resources": ["secret"],
                "conditions": {"role": {"ne": "admin"}},
                "priority": 5,
            },
        ],
    )
