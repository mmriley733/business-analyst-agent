"""
Template Builder
Owner: Dev (Coder Agent)

Build workflows from templates with parameter substitution.
"""

import re
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
import logging

from .models import (
    WorkflowTemplate,
    TemplateStep,
    TemplateParameter,
    ParameterType,
)

logger = logging.getLogger(__name__)


class TemplateValidationError(Exception):
    """Template validation error."""
    pass


class TemplateBuilder:
    """
    Build workflow instances from templates.

    Features:
    - Parameter substitution
    - Validation
    - Default value handling
    - Workflow generation
    """

    def __init__(self):
        self._param_pattern = re.compile(r'\$\{([a-zA-Z_][a-zA-Z0-9_]*)\}')

    def validate_parameters(
        self,
        template: WorkflowTemplate,
        params: Dict[str, Any],
    ) -> tuple[bool, List[str]]:
        """
        Validate provided parameters against template.

        Args:
            template: Workflow template
            params: Provided parameters

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        for param in template.parameters:
            value = params.get(param.name)

            # Check required
            if param.required and value is None and param.default is None:
                errors.append(f"Missing required parameter: {param.name}")
                continue

            if value is None:
                continue

            # Validate type
            if param.param_type == ParameterType.NUMBER:
                if not isinstance(value, (int, float)):
                    errors.append(f"Parameter {param.name} must be a number")
            elif param.param_type == ParameterType.BOOLEAN:
                if not isinstance(value, bool):
                    errors.append(f"Parameter {param.name} must be a boolean")
            elif param.param_type == ParameterType.SELECT:
                if param.options and value not in param.options:
                    errors.append(
                        f"Parameter {param.name} must be one of: {param.options}"
                    )
            elif param.param_type == ParameterType.MULTISELECT:
                if not isinstance(value, list):
                    errors.append(f"Parameter {param.name} must be a list")
                elif param.options:
                    invalid = [v for v in value if v not in param.options]
                    if invalid:
                        errors.append(
                            f"Invalid options for {param.name}: {invalid}"
                        )
            elif param.param_type == ParameterType.JSON:
                if not isinstance(value, (dict, list)):
                    errors.append(f"Parameter {param.name} must be JSON")

            # Validate regex pattern
            if param.validation and isinstance(value, str):
                if not re.match(param.validation, value):
                    errors.append(
                        f"Parameter {param.name} does not match pattern: {param.validation}"
                    )

        return len(errors) == 0, errors

    def substitute_params(
        self,
        text: str,
        params: Dict[str, Any],
    ) -> str:
        """
        Substitute parameters in a string.

        Args:
            text: Text with ${param} placeholders
            params: Parameter values

        Returns:
            Text with substituted values
        """
        def replace_match(match):
            param_name = match.group(1)
            value = params.get(param_name, match.group(0))
            if isinstance(value, (dict, list)):
                import json
                return json.dumps(value)
            return str(value)

        return self._param_pattern.sub(replace_match, text)

    def substitute_in_config(
        self,
        config: Dict[str, Any],
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Recursively substitute parameters in a config dict.

        Args:
            config: Configuration dict
            params: Parameter values

        Returns:
            Config with substituted values
        """
        result = {}

        for key, value in config.items():
            if isinstance(value, str):
                result[key] = self.substitute_params(value, params)
            elif isinstance(value, dict):
                result[key] = self.substitute_in_config(value, params)
            elif isinstance(value, list):
                result[key] = [
                    self.substitute_in_config(item, params)
                    if isinstance(item, dict)
                    else self.substitute_params(item, params)
                    if isinstance(item, str)
                    else item
                    for item in value
                ]
            else:
                result[key] = value

        return result

    def build_workflow(
        self,
        template: WorkflowTemplate,
        params: Dict[str, Any],
        workflow_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Build a workflow instance from a template.

        Args:
            template: Workflow template
            params: Parameter values
            workflow_name: Optional custom workflow name

        Returns:
            Workflow definition dict
        """
        # Apply defaults
        effective_params = {}
        for param in template.parameters:
            if param.name in params:
                effective_params[param.name] = params[param.name]
            elif param.default is not None:
                effective_params[param.name] = param.default

        # Validate
        is_valid, errors = self.validate_parameters(template, effective_params)
        if not is_valid:
            raise TemplateValidationError(f"Invalid parameters: {errors}")

        # Build steps
        steps = []
        for step in template.steps:
            built_step = {
                "name": step.name,
                "step_type": step.step_type,
                "config": self.substitute_in_config(step.config, effective_params),
            }

            if step.description:
                built_step["description"] = self.substitute_params(
                    step.description,
                    effective_params,
                )

            if step.depends_on:
                built_step["depends_on"] = step.depends_on

            if step.condition:
                built_step["condition"] = self.substitute_params(
                    step.condition,
                    effective_params,
                )

            if step.timeout:
                built_step["timeout"] = step.timeout

            steps.append(built_step)

        # Build workflow
        workflow = {
            "id": str(uuid.uuid4()),
            "name": workflow_name or f"{template.name} - {datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            "description": template.description,
            "template_id": template.id,
            "template_version": template.version,
            "steps": steps,
            "parameters": effective_params,
            "created_at": datetime.utcnow().isoformat(),
            "metadata": {
                "template_name": template.name,
                "template_author": template.author,
                "category": template.category.value,
            },
        }

        return workflow

    def get_required_params(
        self,
        template: WorkflowTemplate,
    ) -> List[TemplateParameter]:
        """Get required parameters without defaults."""
        return [
            p for p in template.parameters
            if p.required and p.default is None
        ]

    def get_optional_params(
        self,
        template: WorkflowTemplate,
    ) -> List[TemplateParameter]:
        """Get optional parameters and those with defaults."""
        return [
            p for p in template.parameters
            if not p.required or p.default is not None
        ]

    def extract_param_references(
        self,
        template: WorkflowTemplate,
    ) -> Dict[str, List[str]]:
        """
        Extract which parameters are used in which steps.

        Returns:
            Dict mapping step name to list of parameter names used
        """
        result = {}

        for step in template.steps:
            params_used = set()

            # Check step config
            config_str = str(step.config)
            for match in self._param_pattern.finditer(config_str):
                params_used.add(match.group(1))

            # Check condition
            if step.condition:
                for match in self._param_pattern.finditer(step.condition):
                    params_used.add(match.group(1))

            result[step.name] = list(params_used)

        return result

    def preview_workflow(
        self,
        template: WorkflowTemplate,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Preview a workflow without full validation.

        Args:
            template: Workflow template
            params: Parameter values

        Returns:
            Preview of workflow structure
        """
        # Apply defaults
        effective_params = {}
        for param in template.parameters:
            if param.name in params:
                effective_params[param.name] = params[param.name]
            elif param.default is not None:
                effective_params[param.name] = param.default
            else:
                effective_params[param.name] = f"<{param.name}>"

        # Build preview
        steps = []
        for step in template.steps:
            steps.append({
                "name": step.name,
                "step_type": step.step_type,
                "config": self.substitute_in_config(step.config, effective_params),
                "depends_on": step.depends_on,
            })

        return {
            "template": template.name,
            "parameters": effective_params,
            "steps": steps,
            "step_count": len(steps),
        }
