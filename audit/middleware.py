"""
Audit Middleware
Owner: Nova (SRE)

FastAPI middleware for automatic request auditing.
"""

import time
import uuid
from typing import Callable, Optional, Set
import logging

from .models import AuditEventType, AuditSeverity
from .service import AuditService

logger = logging.getLogger(__name__)


class AuditMiddleware:
    """
    FastAPI middleware for automatic audit logging.

    Logs all HTTP requests with configurable filtering.
    """

    def __init__(
        self,
        audit_service: AuditService,
        excluded_paths: Optional[Set[str]] = None,
        excluded_methods: Optional[Set[str]] = None,
        log_request_body: bool = False,
        log_response_body: bool = False,
        sensitive_headers: Optional[Set[str]] = None,
    ):
        self.audit_service = audit_service
        self.excluded_paths = excluded_paths or {
            "/health",
            "/metrics",
            "/docs",
            "/openapi.json",
            "/redoc",
        }
        self.excluded_methods = excluded_methods or {"OPTIONS"}
        self.log_request_body = log_request_body
        self.log_response_body = log_response_body
        self.sensitive_headers = sensitive_headers or {
            "authorization",
            "cookie",
            "x-api-key",
        }

    async def __call__(self, request, call_next):
        """Process request and log audit event."""
        # Check exclusions
        if request.url.path in self.excluded_paths:
            return await call_next(request)

        if request.method in self.excluded_methods:
            return await call_next(request)

        # Generate request ID
        request_id = str(uuid.uuid4())

        # Extract request info
        start_time = time.time()

        # Get user info from request state (set by auth middleware)
        user_id = getattr(request.state, "user_id", None)
        tenant_id = getattr(request.state, "tenant_id", None)
        session_id = getattr(request.state, "session_id", None)

        # Get client info
        ip_address = self._get_client_ip(request)
        user_agent = request.headers.get("user-agent")

        # Build request details
        details = {
            "method": request.method,
            "path": request.url.path,
            "query_params": dict(request.query_params),
            "headers": self._filter_headers(dict(request.headers)),
        }

        if self.log_request_body:
            try:
                body = await request.body()
                if body:
                    details["request_body_size"] = len(body)
            except Exception:
                pass

        # Process request
        try:
            response = await call_next(request)
            duration_ms = (time.time() - start_time) * 1000

            # Determine event type based on response
            if response.status_code >= 500:
                event_type = AuditEventType.CUSTOM
                severity = AuditSeverity.ERROR
                status = "failure"
            elif response.status_code >= 400:
                event_type = AuditEventType.CUSTOM
                severity = AuditSeverity.WARNING
                status = "failure"
            else:
                event_type = self._get_event_type(request.method, request.url.path)
                severity = AuditSeverity.INFO
                status = "success"

            # Add response details
            details["status_code"] = response.status_code
            details["duration_ms"] = round(duration_ms, 2)

            if self.log_response_body:
                # Note: This would require response body interception
                pass

            # Log audit event
            await self.audit_service.log(
                event_type=event_type,
                action=f"{request.method} {request.url.path}",
                actor_id=user_id,
                actor_type="user" if user_id else "anonymous",
                resource_type=self._extract_resource_type(request.url.path),
                resource_id=self._extract_resource_id(request.url.path),
                details=details,
                severity=severity,
                tenant_id=tenant_id,
                ip_address=ip_address,
                user_agent=user_agent,
                session_id=session_id,
                request_id=request_id,
                status=status,
            )

            return response

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000

            # Log error event
            await self.audit_service.log(
                event_type=AuditEventType.CUSTOM,
                action=f"{request.method} {request.url.path}",
                actor_id=user_id,
                actor_type="user" if user_id else "anonymous",
                resource_type=self._extract_resource_type(request.url.path),
                resource_id=self._extract_resource_id(request.url.path),
                details={
                    **details,
                    "duration_ms": round(duration_ms, 2),
                    "error_type": type(e).__name__,
                },
                severity=AuditSeverity.ERROR,
                tenant_id=tenant_id,
                ip_address=ip_address,
                user_agent=user_agent,
                session_id=session_id,
                request_id=request_id,
                status="failure",
                error_message=str(e),
            )
            raise

    def _get_client_ip(self, request) -> str:
        """Extract client IP address."""
        # Check X-Forwarded-For header
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        # Check X-Real-IP header
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        # Fall back to client host
        return request.client.host if request.client else "unknown"

    def _filter_headers(self, headers: dict) -> dict:
        """Filter sensitive headers."""
        return {
            k: "***REDACTED***" if k.lower() in self.sensitive_headers else v
            for k, v in headers.items()
        }

    def _get_event_type(self, method: str, path: str) -> AuditEventType:
        """Determine audit event type from request."""
        # Map common paths to event types
        path_lower = path.lower()

        if "/auth" in path_lower or "/login" in path_lower:
            if method == "POST":
                return AuditEventType.AUTH_LOGIN
            return AuditEventType.CUSTOM

        if "/logout" in path_lower:
            return AuditEventType.AUTH_LOGOUT

        if "/users" in path_lower:
            if method == "POST":
                return AuditEventType.USER_CREATED
            elif method in ("PUT", "PATCH"):
                return AuditEventType.USER_UPDATED
            elif method == "DELETE":
                return AuditEventType.USER_DELETED

        if "/workflows" in path_lower:
            if method == "POST":
                return AuditEventType.WORKFLOW_CREATED
            elif method in ("PUT", "PATCH"):
                return AuditEventType.WORKFLOW_UPDATED
            elif method == "DELETE":
                return AuditEventType.WORKFLOW_DELETED

        if "/executions" in path_lower:
            if method == "POST":
                return AuditEventType.EXECUTION_STARTED

        if "/secrets" in path_lower:
            if method == "POST":
                return AuditEventType.SECRET_CREATED
            elif method == "GET":
                return AuditEventType.SECRET_ACCESSED
            elif method in ("PUT", "PATCH"):
                return AuditEventType.SECRET_UPDATED
            elif method == "DELETE":
                return AuditEventType.SECRET_DELETED

        return AuditEventType.CUSTOM

    def _extract_resource_type(self, path: str) -> Optional[str]:
        """Extract resource type from path."""
        parts = [p for p in path.split("/") if p]
        if parts:
            # First non-empty segment is typically the resource type
            resource = parts[0].rstrip("s")  # Remove trailing 's'
            return resource
        return None

    def _extract_resource_id(self, path: str) -> Optional[str]:
        """Extract resource ID from path."""
        parts = [p for p in path.split("/") if p]
        if len(parts) >= 2:
            # Second segment is typically the resource ID
            potential_id = parts[1]
            # Check if it looks like an ID (UUID or numeric)
            if self._is_valid_id(potential_id):
                return potential_id
        return None

    def _is_valid_id(self, value: str) -> bool:
        """Check if value looks like an ID."""
        # Check for UUID format
        try:
            uuid.UUID(value)
            return True
        except ValueError:
            pass

        # Check for numeric ID
        if value.isdigit():
            return True

        return False


def create_audit_context_middleware(audit_service: AuditService):
    """
    Create middleware that adds audit context to requests.

    Usage:
        from fastapi import FastAPI
        from audit import AuditService, create_audit_context_middleware

        app = FastAPI()
        audit_service = AuditService()

        @app.middleware("http")
        async def audit_context(request, call_next):
            return await create_audit_context_middleware(audit_service)(request, call_next)
    """
    async def middleware(request, call_next):
        # Generate request ID if not present
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        request.state.request_id = request_id

        # Process request
        response = await call_next(request)

        # Add request ID to response
        response.headers["x-request-id"] = request_id

        return response

    return middleware


class AuditDecorator:
    """
    Decorator for auditing specific functions.

    Usage:
        audit_log = AuditDecorator(audit_service)

        @audit_log(
            event_type=AuditEventType.USER_CREATED,
            action="Create user"
        )
        async def create_user(user_data: dict):
            # Implementation
            pass
    """

    def __init__(self, audit_service: AuditService):
        self.audit_service = audit_service

    def __call__(
        self,
        event_type: AuditEventType,
        action: str,
        resource_type: Optional[str] = None,
        severity: AuditSeverity = AuditSeverity.INFO,
    ):
        def decorator(func: Callable):
            async def wrapper(*args, **kwargs):
                # Extract context from kwargs if available
                user_id = kwargs.get("user_id") or kwargs.get("actor_id")
                tenant_id = kwargs.get("tenant_id")
                resource_id = kwargs.get("resource_id") or kwargs.get("id")

                start_time = time.time()

                try:
                    result = await func(*args, **kwargs)
                    duration_ms = (time.time() - start_time) * 1000

                    # Log success
                    await self.audit_service.log(
                        event_type=event_type,
                        action=action,
                        actor_id=user_id,
                        resource_type=resource_type,
                        resource_id=resource_id,
                        details={
                            "function": func.__name__,
                            "duration_ms": round(duration_ms, 2),
                        },
                        severity=severity,
                        tenant_id=tenant_id,
                        status="success",
                    )

                    return result

                except Exception as e:
                    duration_ms = (time.time() - start_time) * 1000

                    # Log failure
                    await self.audit_service.log(
                        event_type=event_type,
                        action=action,
                        actor_id=user_id,
                        resource_type=resource_type,
                        resource_id=resource_id,
                        details={
                            "function": func.__name__,
                            "duration_ms": round(duration_ms, 2),
                            "error_type": type(e).__name__,
                        },
                        severity=AuditSeverity.ERROR,
                        tenant_id=tenant_id,
                        status="failure",
                        error_message=str(e),
                    )

                    raise

            return wrapper
        return decorator
