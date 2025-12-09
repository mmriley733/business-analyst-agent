"""
SDK Exceptions
Owner: Dev (Coder Agent)

Custom exceptions for the Python SDK.
"""

from typing import Any, Dict, Optional


class AgentSuiteError(Exception):
    """Base exception for Agent Suite SDK."""

    def __init__(
        self,
        message: str,
        code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(message)

    def __str__(self) -> str:
        if self.code:
            return f"[{self.code}] {self.message}"
        return self.message


class AuthenticationError(AgentSuiteError):
    """Authentication failed."""

    def __init__(
        self,
        message: str = "Authentication failed",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, code="AUTH_ERROR", details=details)


class AuthorizationError(AgentSuiteError):
    """Authorization failed."""

    def __init__(
        self,
        message: str = "Access denied",
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message, code="AUTHZ_ERROR", details=details)


class WorkflowError(AgentSuiteError):
    """Workflow-related error."""

    def __init__(
        self,
        message: str,
        workflow_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        details = details or {}
        if workflow_id:
            details["workflow_id"] = workflow_id
        super().__init__(message, code="WORKFLOW_ERROR", details=details)


class WorkflowNotFoundError(WorkflowError):
    """Workflow not found."""

    def __init__(self, workflow_id: str):
        super().__init__(
            f"Workflow not found: {workflow_id}",
            workflow_id=workflow_id,
        )


class WorkflowValidationError(WorkflowError):
    """Workflow validation failed."""

    def __init__(
        self,
        message: str,
        errors: Optional[list] = None,
    ):
        super().__init__(
            message,
            details={"validation_errors": errors or []},
        )


class ExecutionError(AgentSuiteError):
    """Execution-related error."""

    def __init__(
        self,
        message: str,
        execution_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        details = details or {}
        if execution_id:
            details["execution_id"] = execution_id
        super().__init__(message, code="EXECUTION_ERROR", details=details)


class ExecutionNotFoundError(ExecutionError):
    """Execution not found."""

    def __init__(self, execution_id: str):
        super().__init__(
            f"Execution not found: {execution_id}",
            execution_id=execution_id,
        )


class ExecutionFailedError(ExecutionError):
    """Execution failed."""

    def __init__(
        self,
        execution_id: str,
        error: str,
        step_id: Optional[str] = None,
    ):
        details = {"error": error}
        if step_id:
            details["step_id"] = step_id
        super().__init__(
            f"Execution failed: {error}",
            execution_id=execution_id,
            details=details,
        )


class ExecutionTimeoutError(ExecutionError):
    """Execution timed out."""

    def __init__(self, execution_id: str, timeout: int):
        super().__init__(
            f"Execution timed out after {timeout}s",
            execution_id=execution_id,
            details={"timeout": timeout},
        )


class RateLimitError(AgentSuiteError):
    """Rate limit exceeded."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: Optional[float] = None,
        limit: Optional[int] = None,
        remaining: Optional[int] = None,
    ):
        details = {}
        if retry_after is not None:
            details["retry_after"] = retry_after
        if limit is not None:
            details["limit"] = limit
        if remaining is not None:
            details["remaining"] = remaining

        super().__init__(message, code="RATE_LIMIT", details=details)
        self.retry_after = retry_after


class QuotaExceededError(AgentSuiteError):
    """Usage quota exceeded."""

    def __init__(
        self,
        resource_type: str,
        limit: int,
        used: int,
        reset_at: Optional[str] = None,
    ):
        message = f"Quota exceeded for {resource_type}: {used}/{limit}"
        super().__init__(
            message,
            code="QUOTA_EXCEEDED",
            details={
                "resource_type": resource_type,
                "limit": limit,
                "used": used,
                "reset_at": reset_at,
            },
        )


class APIError(AgentSuiteError):
    """Generic API error."""

    def __init__(
        self,
        status_code: int,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message,
            code=f"API_ERROR_{status_code}",
            details={"status_code": status_code, **(details or {})},
        )
        self.status_code = status_code


class ConnectionError(AgentSuiteError):
    """Connection error."""

    def __init__(self, message: str = "Connection failed"):
        super().__init__(message, code="CONNECTION_ERROR")


class TimeoutError(AgentSuiteError):
    """Request timeout."""

    def __init__(self, message: str = "Request timed out"):
        super().__init__(message, code="TIMEOUT")


class ValidationError(AgentSuiteError):
    """Validation error."""

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        value: Any = None,
    ):
        details = {}
        if field:
            details["field"] = field
        if value is not None:
            details["value"] = value
        super().__init__(message, code="VALIDATION_ERROR", details=details)
