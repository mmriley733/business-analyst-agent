"""
Secret Injector
Owner: Dev (Coder Agent)

Injects secrets into workflows and environments.
"""

import os
import re
from typing import Any, Dict, List, Optional
import logging

from .models import SecretReference
from .service import SecretsService

logger = logging.getLogger(__name__)


class SecretInjector:
    """
    Injects secrets into various contexts.

    Features:
    - Environment variable injection
    - File-based secret injection
    - Template variable replacement
    - Workflow context injection
    """

    def __init__(self, secrets_service: SecretsService):
        self.secrets_service = secrets_service

    async def inject_into_env(
        self,
        references: List[SecretReference],
        tenant_id: Optional[str] = None,
    ) -> Dict[str, str]:
        """
        Inject secrets into environment variables.

        Args:
            references: List of secret references
            tenant_id: Tenant ID for isolation

        Returns:
            Dict of env var name to value (for subprocess use)
        """
        env_vars = {}

        for ref in references:
            secret = await self.secrets_service.get_secret(
                ref.key,
                tenant_id=tenant_id,
            )

            if not secret:
                logger.warning(f"Secret not found: {ref.key}")
                continue

            # Determine env var name
            env_name = ref.env_var or ref.key.upper().replace("-", "_")
            env_vars[env_name] = secret.value

            # Also set in current process if needed
            os.environ[env_name] = secret.value

        return env_vars

    async def inject_into_files(
        self,
        references: List[SecretReference],
        tenant_id: Optional[str] = None,
    ) -> List[str]:
        """
        Inject secrets into files.

        Args:
            references: List of secret references with file paths
            tenant_id: Tenant ID for isolation

        Returns:
            List of created file paths
        """
        created_files = []

        for ref in references:
            if not ref.file_path:
                continue

            secret = await self.secrets_service.get_secret(
                ref.key,
                tenant_id=tenant_id,
            )

            if not secret:
                logger.warning(f"Secret not found: {ref.key}")
                continue

            # Ensure directory exists
            os.makedirs(os.path.dirname(ref.file_path) or ".", exist_ok=True)

            # Write secret to file
            with open(ref.file_path, "w") as f:
                f.write(secret.value)

            # Set restrictive permissions
            os.chmod(ref.file_path, 0o600)

            created_files.append(ref.file_path)
            logger.info(f"Secret written to file: {ref.file_path}")

        return created_files

    async def inject_into_template(
        self,
        template: str,
        tenant_id: Optional[str] = None,
        pattern: str = r"\$\{secrets\.([a-zA-Z0-9_-]+)\}",
    ) -> str:
        """
        Inject secrets into a template string.

        Replaces patterns like ${secrets.my-api-key} with actual values.

        Args:
            template: Template string with secret placeholders
            tenant_id: Tenant ID for isolation
            pattern: Regex pattern for secret references

        Returns:
            Template with secrets replaced
        """
        async def replace_match(match):
            key = match.group(1)
            secret = await self.secrets_service.get_secret(
                key,
                tenant_id=tenant_id,
            )
            if secret:
                return secret.value
            logger.warning(f"Secret not found for template: {key}")
            return match.group(0)  # Keep original if not found

        # Find all matches and replace
        result = template
        for match in re.finditer(pattern, template):
            key = match.group(1)
            secret = await self.secrets_service.get_secret(
                key,
                tenant_id=tenant_id,
            )
            if secret:
                result = result.replace(match.group(0), secret.value)
            else:
                logger.warning(f"Secret not found for template: {key}")

        return result

    async def inject_into_context(
        self,
        context: Dict[str, Any],
        references: List[SecretReference],
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Inject secrets into a workflow context.

        Args:
            context: Workflow context dictionary
            references: List of secret references
            tenant_id: Tenant ID for isolation

        Returns:
            Context with secrets added
        """
        secrets_dict = {}

        for ref in references:
            secret = await self.secrets_service.get_secret(
                ref.key,
                tenant_id=tenant_id,
            )

            if not secret:
                logger.warning(f"Secret not found: {ref.key}")
                continue

            # Use template_key if provided, otherwise use secret key
            key = ref.template_key or ref.key
            secrets_dict[key] = secret.value

        # Add secrets to context under 'secrets' key
        context["secrets"] = secrets_dict
        return context

    async def cleanup_files(self, file_paths: List[str]):
        """
        Securely delete secret files.

        Args:
            file_paths: List of file paths to delete
        """
        for path in file_paths:
            if os.path.exists(path):
                try:
                    # Overwrite with zeros before deleting
                    size = os.path.getsize(path)
                    with open(path, "wb") as f:
                        f.write(b"\x00" * size)
                    os.remove(path)
                    logger.info(f"Secret file cleaned up: {path}")
                except Exception as e:
                    logger.error(f"Failed to cleanup secret file {path}: {e}")

    async def create_env_file(
        self,
        references: List[SecretReference],
        output_path: str = ".env",
        tenant_id: Optional[str] = None,
    ) -> str:
        """
        Create an .env file with secrets.

        Args:
            references: List of secret references
            output_path: Path for the .env file
            tenant_id: Tenant ID for isolation

        Returns:
            Path to created .env file
        """
        lines = []

        for ref in references:
            secret = await self.secrets_service.get_secret(
                ref.key,
                tenant_id=tenant_id,
            )

            if not secret:
                logger.warning(f"Secret not found: {ref.key}")
                continue

            env_name = ref.env_var or ref.key.upper().replace("-", "_")
            # Escape special characters in value
            value = secret.value.replace("\\", "\\\\").replace('"', '\\"')
            lines.append(f'{env_name}="{value}"')

        content = "\n".join(lines) + "\n"

        with open(output_path, "w") as f:
            f.write(content)

        os.chmod(output_path, 0o600)

        logger.info(f"Created .env file: {output_path}")
        return output_path
