"""
Security Policies

Configurable security policies and enforcement engine.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import re


class PolicyAction(Enum):
    """Action to take when policy matches."""
    ALLOW = "allow"
    DENY = "deny"
    WARN = "warn"
    LOG = "log"


class PolicyViolationError(Exception):
    """Raised when a security policy is violated."""

    def __init__(self, policy_name: str, message: str):
        self.policy_name = policy_name
        self.message = message
        super().__init__(f"Policy '{policy_name}' violated: {message}")


@dataclass
class SecurityPolicy:
    """A security policy definition."""
    name: str
    description: str
    action: PolicyAction
    enabled: bool = True
    priority: int = 100  # Lower = higher priority

    # Conditions
    conditions: Dict[str, Any] = field(default_factory=dict)

    # Policy-specific settings
    settings: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "action": self.action.value,
            "enabled": self.enabled,
            "priority": self.priority,
            "conditions": self.conditions,
            "settings": self.settings,
        }


# Pre-defined security policies
DEFAULT_POLICIES = [
    # Password policy
    SecurityPolicy(
        name="password_complexity",
        description="Enforce password complexity requirements",
        action=PolicyAction.DENY,
        settings={
            "min_length": 12,
            "require_uppercase": True,
            "require_lowercase": True,
            "require_numbers": True,
            "require_special": True,
            "max_repeated_chars": 3,
        }
    ),

    # Rate limiting
    SecurityPolicy(
        name="api_rate_limit",
        description="Limit API requests per minute",
        action=PolicyAction.DENY,
        settings={
            "requests_per_minute": 100,
            "burst_limit": 20,
        }
    ),

    # Session policy
    SecurityPolicy(
        name="session_timeout",
        description="Force session timeout after inactivity",
        action=PolicyAction.DENY,
        settings={
            "idle_timeout_minutes": 30,
            "absolute_timeout_hours": 24,
        }
    ),

    # IP restrictions
    SecurityPolicy(
        name="ip_allowlist",
        description="Restrict access to allowed IP ranges",
        action=PolicyAction.DENY,
        enabled=False,  # Disabled by default
        settings={
            "allowed_ranges": [],
            "blocked_ranges": [],
        }
    ),

    # Data export policy
    SecurityPolicy(
        name="data_export_limit",
        description="Limit data export volume",
        action=PolicyAction.WARN,
        settings={
            "max_records_per_export": 10000,
            "max_exports_per_day": 10,
        }
    ),

    # Sensitive data policy
    SecurityPolicy(
        name="sensitive_data_masking",
        description="Mask sensitive data in logs and exports",
        action=PolicyAction.ALLOW,
        settings={
            "mask_patterns": [
                r"\b\d{16}\b",  # Credit cards
                r"\b\d{3}-\d{2}-\d{4}\b",  # SSN
                r"(?i)password\s*[:=]\s*\S+",  # Passwords
            ],
            "mask_replacement": "***MASKED***",
        }
    ),

    # File upload policy
    SecurityPolicy(
        name="file_upload",
        description="Control file upload restrictions",
        action=PolicyAction.DENY,
        settings={
            "max_file_size_mb": 50,
            "allowed_extensions": [".pdf", ".csv", ".xlsx", ".json", ".txt"],
            "blocked_extensions": [".exe", ".bat", ".sh", ".js"],
            "scan_for_malware": True,
        }
    ),

    # API key policy
    SecurityPolicy(
        name="api_key_rotation",
        description="Enforce API key rotation",
        action=PolicyAction.WARN,
        settings={
            "max_age_days": 90,
            "warn_before_days": 14,
        }
    ),

    # Content security
    SecurityPolicy(
        name="content_security",
        description="Prevent XSS and injection attacks",
        action=PolicyAction.DENY,
        settings={
            "sanitize_html": True,
            "block_scripts": True,
            "max_input_length": 10000,
        }
    ),
]


class PolicyEngine:
    """Evaluate and enforce security policies."""

    def __init__(self, redis_client=None):
        self.redis = redis_client
        self.policies: Dict[str, SecurityPolicy] = {}
        self._evaluators: Dict[str, Callable] = {}

        # Register default policies
        for policy in DEFAULT_POLICIES:
            self.register_policy(policy)

        # Register built-in evaluators
        self._register_builtin_evaluators()

    def register_policy(self, policy: SecurityPolicy) -> None:
        """Register a security policy."""
        self.policies[policy.name] = policy

    def register_evaluator(
        self,
        policy_name: str,
        evaluator: Callable[[SecurityPolicy, Dict[str, Any]], bool]
    ) -> None:
        """Register an evaluator function for a policy."""
        self._evaluators[policy_name] = evaluator

    async def evaluate(
        self,
        policy_name: str,
        context: Dict[str, Any]
    ) -> tuple[bool, Optional[str]]:
        """
        Evaluate a specific policy.

        Returns (allowed, message) tuple.
        """
        policy = self.policies.get(policy_name)
        if not policy or not policy.enabled:
            return True, None

        evaluator = self._evaluators.get(policy_name)
        if not evaluator:
            return True, None

        try:
            result = await evaluator(policy, context) if hasattr(evaluator, '__await__') else evaluator(policy, context)

            if not result:
                message = f"Policy '{policy_name}' check failed"
                if policy.action == PolicyAction.DENY:
                    raise PolicyViolationError(policy_name, message)
                return False, message

            return True, None

        except PolicyViolationError:
            raise
        except Exception as e:
            return False, str(e)

    async def evaluate_all(
        self,
        context: Dict[str, Any],
        policy_names: Optional[List[str]] = None
    ) -> Dict[str, tuple[bool, Optional[str]]]:
        """Evaluate multiple policies."""
        results = {}
        policies_to_check = policy_names or list(self.policies.keys())

        # Sort by priority
        sorted_policies = sorted(
            [(name, self.policies.get(name)) for name in policies_to_check if name in self.policies],
            key=lambda x: x[1].priority if x[1] else 999
        )

        for name, _ in sorted_policies:
            try:
                allowed, message = await self.evaluate(name, context)
                results[name] = (allowed, message)
            except PolicyViolationError as e:
                results[name] = (False, e.message)
                break  # Stop on first denial

        return results

    def _register_builtin_evaluators(self) -> None:
        """Register built-in policy evaluators."""

        # Password complexity
        def eval_password_complexity(policy: SecurityPolicy, ctx: Dict[str, Any]) -> bool:
            password = ctx.get("password", "")
            settings = policy.settings

            if len(password) < settings.get("min_length", 8):
                return False

            if settings.get("require_uppercase") and not re.search(r"[A-Z]", password):
                return False

            if settings.get("require_lowercase") and not re.search(r"[a-z]", password):
                return False

            if settings.get("require_numbers") and not re.search(r"\d", password):
                return False

            if settings.get("require_special") and not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
                return False

            max_repeated = settings.get("max_repeated_chars", 3)
            if re.search(r"(.)\1{" + str(max_repeated) + ",}", password):
                return False

            return True

        self._evaluators["password_complexity"] = eval_password_complexity

        # Rate limiting
        async def eval_rate_limit(policy: SecurityPolicy, ctx: Dict[str, Any]) -> bool:
            if not self.redis:
                return True

            identifier = ctx.get("client_id") or ctx.get("ip_address")
            if not identifier:
                return True

            settings = policy.settings
            key = f"rate_limit:{identifier}"

            current = await self.redis.incr(key)
            if current == 1:
                await self.redis.expire(key, 60)  # 1 minute window

            return current <= settings.get("requests_per_minute", 100)

        self._evaluators["api_rate_limit"] = eval_rate_limit

        # IP allowlist
        def eval_ip_allowlist(policy: SecurityPolicy, ctx: Dict[str, Any]) -> bool:
            ip = ctx.get("ip_address")
            if not ip:
                return True

            settings = policy.settings
            import ipaddress

            try:
                client_ip = ipaddress.ip_address(ip)

                # Check blocked ranges
                for blocked in settings.get("blocked_ranges", []):
                    if client_ip in ipaddress.ip_network(blocked, strict=False):
                        return False

                # If allowlist exists, check it
                allowed_ranges = settings.get("allowed_ranges", [])
                if allowed_ranges:
                    for allowed in allowed_ranges:
                        if client_ip in ipaddress.ip_network(allowed, strict=False):
                            return True
                    return False

                return True

            except ValueError:
                return False

        self._evaluators["ip_allowlist"] = eval_ip_allowlist

        # File upload
        def eval_file_upload(policy: SecurityPolicy, ctx: Dict[str, Any]) -> bool:
            filename = ctx.get("filename", "")
            filesize = ctx.get("filesize", 0)
            settings = policy.settings

            # Check size
            max_size = settings.get("max_file_size_mb", 50) * 1024 * 1024
            if filesize > max_size:
                return False

            # Check extension
            ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

            blocked = settings.get("blocked_extensions", [])
            if ext in blocked:
                return False

            allowed = settings.get("allowed_extensions", [])
            if allowed and ext not in allowed:
                return False

            return True

        self._evaluators["file_upload"] = eval_file_upload

        # Content security
        def eval_content_security(policy: SecurityPolicy, ctx: Dict[str, Any]) -> bool:
            content = ctx.get("content", "")
            settings = policy.settings

            # Check length
            max_length = settings.get("max_input_length", 10000)
            if len(content) > max_length:
                return False

            # Check for scripts
            if settings.get("block_scripts"):
                script_patterns = [
                    r"<script[^>]*>.*?</script>",
                    r"javascript:",
                    r"on\w+\s*=",
                ]
                for pattern in script_patterns:
                    if re.search(pattern, content, re.IGNORECASE | re.DOTALL):
                        return False

            return True

        self._evaluators["content_security"] = eval_content_security

    def mask_sensitive_data(self, data: str) -> str:
        """Mask sensitive data according to policy."""
        policy = self.policies.get("sensitive_data_masking")
        if not policy or not policy.enabled:
            return data

        settings = policy.settings
        patterns = settings.get("mask_patterns", [])
        replacement = settings.get("mask_replacement", "***MASKED***")

        result = data
        for pattern in patterns:
            result = re.sub(pattern, replacement, result)

        return result

    async def check_api_key_age(self, created_at: datetime) -> tuple[bool, Optional[str]]:
        """Check if API key needs rotation."""
        policy = self.policies.get("api_key_rotation")
        if not policy or not policy.enabled:
            return True, None

        settings = policy.settings
        max_age = timedelta(days=settings.get("max_age_days", 90))
        warn_before = timedelta(days=settings.get("warn_before_days", 14))

        age = datetime.now() - created_at

        if age > max_age:
            if policy.action == PolicyAction.DENY:
                raise PolicyViolationError(
                    "api_key_rotation",
                    f"API key expired (age: {age.days} days)"
                )
            return False, f"API key expired (age: {age.days} days)"

        if age > (max_age - warn_before):
            return True, f"API key will expire in {(max_age - age).days} days"

        return True, None


# Global policy engine
policy_engine = PolicyEngine()
