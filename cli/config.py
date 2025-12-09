"""
CLI Configuration
Owner: Dev (Coder Agent)

Configuration management for CLI.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional
import json
import os


@dataclass
class CLIConfig:
    """CLI configuration."""
    api_url: str = "http://localhost:8000"
    api_key: Optional[str] = None
    profile: str = "default"
    timeout: int = 30
    output_format: str = "text"  # text, json, yaml
    color: bool = True
    verbose: bool = False

    # Connection settings
    verify_ssl: bool = True
    proxy: Optional[str] = None

    # Default values
    default_workflow_timeout: int = 300
    default_page_size: int = 20

    def to_dict(self) -> Dict[str, Any]:
        return {
            "api_url": self.api_url,
            "api_key": self.api_key,
            "profile": self.profile,
            "timeout": self.timeout,
            "output_format": self.output_format,
            "color": self.color,
            "verbose": self.verbose,
            "verify_ssl": self.verify_ssl,
            "proxy": self.proxy,
            "default_workflow_timeout": self.default_workflow_timeout,
            "default_page_size": self.default_page_size,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CLIConfig":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


def get_config_dir() -> Path:
    """Get configuration directory."""
    # Check XDG_CONFIG_HOME first
    xdg_config = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config:
        config_dir = Path(xdg_config) / "agent-suite"
    else:
        # Default to ~/.config/agent-suite or ~/.agent-suite
        home = Path.home()
        config_dir = home / ".config" / "agent-suite"
        if not config_dir.parent.exists():
            config_dir = home / ".agent-suite"

    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


def get_config_path(profile: str = "default") -> Path:
    """Get configuration file path for a profile."""
    config_dir = get_config_dir()
    if profile == "default":
        return config_dir / "config.json"
    return config_dir / f"config.{profile}.json"


def load_config(
    config_path: Optional[str] = None,
    profile: str = "default",
) -> CLIConfig:
    """Load configuration from file."""
    if config_path:
        path = Path(config_path)
    else:
        path = get_config_path(profile)

    config = CLIConfig(profile=profile)

    if path.exists():
        try:
            with open(path) as f:
                data = json.load(f)
                config = CLIConfig.from_dict(data)
                config.profile = profile
        except Exception as e:
            print(f"Warning: Could not load config from {path}: {e}")

    # Override with environment variables
    if os.environ.get("AGENT_API_URL"):
        config.api_url = os.environ["AGENT_API_URL"]
    if os.environ.get("AGENT_API_KEY"):
        config.api_key = os.environ["AGENT_API_KEY"]

    return config


def save_config(
    config: CLIConfig,
    config_path: Optional[str] = None,
) -> None:
    """Save configuration to file."""
    if config_path:
        path = Path(config_path)
    else:
        path = get_config_path(config.profile)

    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w") as f:
        json.dump(config.to_dict(), f, indent=2)


def list_profiles() -> list:
    """List available configuration profiles."""
    config_dir = get_config_dir()
    profiles = []

    for file in config_dir.glob("config*.json"):
        if file.name == "config.json":
            profiles.append("default")
        elif file.name.startswith("config.") and file.name.endswith(".json"):
            profile = file.name[7:-5]  # Remove "config." and ".json"
            profiles.append(profile)

    return profiles


def delete_profile(profile: str) -> bool:
    """Delete a configuration profile."""
    if profile == "default":
        return False

    path = get_config_path(profile)
    if path.exists():
        path.unlink()
        return True
    return False
