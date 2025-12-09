"""
RBAC Decorators
Owner: Dev (Coder Agent)

FastAPI decorators for access control.
"""

from functools import wraps
from typing import Callable, List, Optional, Union

from fastapi import Depends, HTTPException, status

from .models import ResourceType, Action
from .service import RBACService

# Global RBAC service instance
_rbac_service: Optional[RBACService] = None


def set_rbac_service(service: RBACService):
    """Set the global RBAC service."""
    global _rbac_service
    _rbac_service = service


def get_rbac_service() -> RBACService:
    """Get the global RBAC service."""
    global _rbac_service
    if _rbac_service is None:
        _rbac_service = RBACService()
    return _rbac_service


def require_permission(
    resource_type: Union[ResourceType, str],
    action: Union[Action, str],
):
    """
    Decorator to require a specific permission.

    Usage:
        @app.get("/workflows")
        @require_permission(ResourceType.WORKFLOW, Action.READ)
        async def list_workflows(user: User = Depends(get_current_user)):
            return {"workflows": []}
    """
    if isinstance(resource_type, str):
        resource_type = ResourceType(resource_type)
    if isinstance(action, str):
        action = Action(action)

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get user from kwargs (injected by FastAPI)
            user = kwargs.get("user") or kwargs.get("current_user")
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )

            # Check access
            service = get_rbac_service()
            has_access = await service.check_access(
                user_id=user.id,
                resource_type=resource_type,
                action=action,
                tenant_id=getattr(user, "tenant_id", None),
            )

            if not has_access:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied: {resource_type.value}:{action.value}",
                )

            return await func(*args, **kwargs)

        return wrapper

    return decorator


def check_access(
    resource_type: Union[ResourceType, str],
    action: Union[Action, str],
    resource_id_param: Optional[str] = None,
):
    """
    Dependency to check access for a specific resource.

    Usage:
        @app.get("/workflows/{workflow_id}")
        async def get_workflow(
            workflow_id: str,
            _: None = Depends(check_access(
                ResourceType.WORKFLOW,
                Action.READ,
                resource_id_param="workflow_id"
            )),
            user: User = Depends(get_current_user),
        ):
            return {"workflow_id": workflow_id}
    """
    if isinstance(resource_type, str):
        resource_type = ResourceType(resource_type)
    if isinstance(action, str):
        action = Action(action)

    async def checker(
        user=None,
        **kwargs,
    ):
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )

        resource_id = None
        if resource_id_param and resource_id_param in kwargs:
            resource_id = kwargs[resource_id_param]

        service = get_rbac_service()
        has_access = await service.check_access(
            user_id=user.id,
            resource_type=resource_type,
            action=action,
            tenant_id=getattr(user, "tenant_id", None),
            resource_id=resource_id,
        )

        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {resource_type.value}:{action.value}",
            )

    return checker


class PermissionChecker:
    """
    Reusable permission checker dependency.

    Usage:
        workflow_read = PermissionChecker(ResourceType.WORKFLOW, Action.READ)

        @app.get("/workflows")
        async def list_workflows(
            user: User = Depends(get_current_user),
            _: None = Depends(workflow_read),
        ):
            return {"workflows": []}
    """

    def __init__(
        self,
        resource_type: ResourceType,
        action: Action,
    ):
        self.resource_type = resource_type
        self.action = action

    async def __call__(
        self,
        user=None,
    ):
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )

        service = get_rbac_service()
        has_access = await service.check_access(
            user_id=user.id,
            resource_type=self.resource_type,
            action=self.action,
            tenant_id=getattr(user, "tenant_id", None),
        )

        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {self.resource_type.value}:{self.action.value}",
            )


class ResourceAccessChecker:
    """
    Check access to a specific resource instance.

    Usage:
        @app.delete("/workflows/{workflow_id}")
        async def delete_workflow(
            workflow_id: str,
            user: User = Depends(get_current_user),
            _: None = Depends(
                ResourceAccessChecker(
                    ResourceType.WORKFLOW,
                    Action.DELETE,
                    "workflow_id"
                )
            ),
        ):
            return {"deleted": workflow_id}
    """

    def __init__(
        self,
        resource_type: ResourceType,
        action: Action,
        resource_id_param: str,
    ):
        self.resource_type = resource_type
        self.action = action
        self.resource_id_param = resource_id_param

    async def __call__(
        self,
        user=None,
        **kwargs,
    ):
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )

        resource_id = kwargs.get(self.resource_id_param)

        service = get_rbac_service()
        has_access = await service.check_access(
            user_id=user.id,
            resource_type=self.resource_type,
            action=self.action,
            tenant_id=getattr(user, "tenant_id", None),
            resource_id=resource_id,
        )

        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied to resource: {resource_id}",
            )
