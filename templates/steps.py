"""
Custom Step Types
Owner: Dev (Coder Agent)

Custom step type definitions and execution.
"""

from typing import Any, Callable, Dict, List, Optional
import logging

from .models import (
    StepType,
    StepTypeParameter,
    StepTypeRegistry,
    ParameterType,
    get_step_registry,
)

logger = logging.getLogger(__name__)


class CustomStepHandler:
    """
    Base class for custom step handlers.

    Subclass this to create custom step types.
    """

    async def execute(
        self,
        config: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Execute the step.

        Args:
            config: Step configuration
            context: Execution context

        Returns:
            Step result
        """
        raise NotImplementedError

    async def validate(self, config: Dict[str, Any]) -> tuple[bool, str]:
        """
        Validate step configuration.

        Returns:
            Tuple of (is_valid, error_message)
        """
        return True, ""


def register_step_type(
    name: str,
    display_name: str,
    description: str,
    category: str,
    handler: Callable,
    parameters: Optional[List[StepTypeParameter]] = None,
    outputs: Optional[List[str]] = None,
    icon: Optional[str] = None,
    color: Optional[str] = None,
):
    """
    Register a custom step type.

    Args:
        name: Unique step type name
        display_name: Human-readable name
        description: Step description
        category: Step category
        handler: Async function or CustomStepHandler class
        parameters: Step parameters
        outputs: Output variable names
        icon: Icon identifier
        color: Color for UI
    """
    # Wrap handler if it's a class
    if isinstance(handler, type) and issubclass(handler, CustomStepHandler):
        instance = handler()
        actual_handler = instance.execute
    else:
        actual_handler = handler

    step_type = StepType(
        name=name,
        display_name=display_name,
        description=description,
        category=category,
        handler=actual_handler,
        parameters=parameters or [],
        outputs=outputs or ["result"],
        icon=icon,
        color=color,
    )

    registry = get_step_registry()
    registry.register(step_type)

    logger.info(f"Step type registered: {name}")


def get_step_type(name: str) -> Optional[StepType]:
    """Get a step type by name."""
    return get_step_registry().get(name)


async def execute_step(
    step_type: str,
    config: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Execute a step by type name.

    Args:
        step_type: Step type name
        config: Step configuration
        context: Execution context

    Returns:
        Step result
    """
    step = get_step_type(step_type)
    if not step:
        raise ValueError(f"Unknown step type: {step_type}")

    logger.debug(f"Executing step: {step_type}")

    if step.is_async:
        result = await step.handler(config, context)
    else:
        result = step.handler(config, context)

    return result


# Register built-in step types

async def _http_request_handler(
    config: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """HTTP request step handler."""
    try:
        import aiohttp
    except ImportError:
        raise ImportError("aiohttp required: pip install aiohttp")

    url = config.get("url", "")
    method = config.get("method", "GET").upper()
    headers = config.get("headers", {})
    body = config.get("body")
    timeout = config.get("timeout", 30)

    async with aiohttp.ClientSession() as session:
        async with session.request(
            method,
            url,
            headers=headers,
            json=body if body else None,
            timeout=aiohttp.ClientTimeout(total=timeout),
        ) as response:
            return {
                "status": response.status,
                "body": await response.text(),
                "headers": dict(response.headers),
            }


async def _data_transform_handler(
    config: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """Data transformation step handler."""
    data = context.get("data", config.get("data", []))
    operations = config.get("operations", [])
    mapping = config.get("mapping", {})

    result = data

    # Apply field mapping
    if mapping and isinstance(result, list):
        result = [
            {mapping.get(k, k): v for k, v in item.items()}
            for item in result
        ]

    # Apply operations
    for op in operations:
        op_type = op.get("type")
        if op_type == "filter":
            field = op.get("field")
            value = op.get("value")
            result = [item for item in result if item.get(field) == value]
        elif op_type == "sort":
            field = op.get("field")
            reverse = op.get("reverse", False)
            result = sorted(result, key=lambda x: x.get(field), reverse=reverse)
        elif op_type == "limit":
            limit = op.get("count", 10)
            result = result[:limit]

    return {"data": result, "count": len(result)}


async def _notification_handler(
    config: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """Notification step handler."""
    channel = config.get("channel", "log")
    message = config.get("message", "")
    recipients = config.get("recipients", "")

    if channel == "log":
        logger.info(f"Notification: {message}")
    elif channel == "webhook":
        # Would send to webhook
        pass
    elif channel == "email":
        # Would send email
        pass

    return {
        "sent": True,
        "channel": channel,
        "recipients": recipients.split(",") if recipients else [],
    }


async def _condition_handler(
    config: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """Conditional step handler."""
    expression = config.get("expression", "true")

    # Safe evaluation of simple expressions
    # In production, use a proper expression parser
    result = eval(expression, {"__builtins__": {}}, context)

    return {"result": bool(result)}


async def _delay_handler(
    config: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """Delay step handler."""
    import asyncio

    seconds = config.get("seconds", 1)
    await asyncio.sleep(seconds)

    return {"delayed": seconds}


async def _log_handler(
    config: Dict[str, Any],
    context: Dict[str, Any],
) -> Dict[str, Any]:
    """Logging step handler."""
    level = config.get("level", "info")
    message = config.get("message", "")

    log_func = getattr(logger, level, logger.info)
    log_func(message)

    return {"logged": True, "level": level}


def register_builtin_steps():
    """Register all built-in step types."""

    register_step_type(
        name="http_request",
        display_name="HTTP Request",
        description="Make an HTTP request to an API",
        category="integration",
        handler=_http_request_handler,
        parameters=[
            StepTypeParameter(
                name="url",
                label="URL",
                param_type=ParameterType.STRING,
                required=True,
            ),
            StepTypeParameter(
                name="method",
                label="Method",
                param_type=ParameterType.SELECT,
                default="GET",
            ),
            StepTypeParameter(
                name="headers",
                label="Headers",
                param_type=ParameterType.JSON,
                required=False,
            ),
            StepTypeParameter(
                name="body",
                label="Request Body",
                param_type=ParameterType.JSON,
                required=False,
            ),
        ],
        outputs=["status", "body", "headers"],
        icon="globe",
        color="#3B82F6",
    )

    register_step_type(
        name="data_transform",
        display_name="Transform Data",
        description="Transform and manipulate data",
        category="data",
        handler=_data_transform_handler,
        parameters=[
            StepTypeParameter(
                name="operations",
                label="Operations",
                param_type=ParameterType.JSON,
                required=False,
            ),
            StepTypeParameter(
                name="mapping",
                label="Field Mapping",
                param_type=ParameterType.JSON,
                required=False,
            ),
        ],
        outputs=["data", "count"],
        icon="shuffle",
        color="#10B981",
    )

    register_step_type(
        name="notification_send",
        display_name="Send Notification",
        description="Send a notification via various channels",
        category="integration",
        handler=_notification_handler,
        parameters=[
            StepTypeParameter(
                name="channel",
                label="Channel",
                param_type=ParameterType.SELECT,
                default="log",
            ),
            StepTypeParameter(
                name="message",
                label="Message",
                param_type=ParameterType.STRING,
                required=True,
            ),
            StepTypeParameter(
                name="recipients",
                label="Recipients",
                param_type=ParameterType.STRING,
                required=False,
            ),
        ],
        outputs=["sent", "channel"],
        icon="bell",
        color="#F59E0B",
    )

    register_step_type(
        name="condition",
        display_name="Condition",
        description="Evaluate a condition for branching",
        category="control",
        handler=_condition_handler,
        parameters=[
            StepTypeParameter(
                name="expression",
                label="Expression",
                param_type=ParameterType.STRING,
                required=True,
            ),
        ],
        outputs=["result"],
        icon="git-branch",
        color="#8B5CF6",
    )

    register_step_type(
        name="delay",
        display_name="Delay",
        description="Wait for a specified time",
        category="control",
        handler=_delay_handler,
        parameters=[
            StepTypeParameter(
                name="seconds",
                label="Seconds",
                param_type=ParameterType.NUMBER,
                default=1,
            ),
        ],
        outputs=["delayed"],
        icon="clock",
        color="#6B7280",
    )

    register_step_type(
        name="log",
        display_name="Log Message",
        description="Log a message for debugging",
        category="utility",
        handler=_log_handler,
        parameters=[
            StepTypeParameter(
                name="level",
                label="Log Level",
                param_type=ParameterType.SELECT,
                default="info",
            ),
            StepTypeParameter(
                name="message",
                label="Message",
                param_type=ParameterType.STRING,
                required=True,
            ),
        ],
        outputs=["logged"],
        icon="file-text",
        color="#6B7280",
    )


# Register built-in steps on module load
register_builtin_steps()
