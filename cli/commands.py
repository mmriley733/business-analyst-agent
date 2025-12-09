"""
CLI Commands Module
Owner: Dev (Coder Agent)

Additional CLI command groups for imports.
"""

# Re-export command groups from main module
# This file provides convenient imports for other modules

workflow = "workflow"
agent = "agent"
execution = "execution"
config = "config"


# Additional utility functions for command development

def format_datetime(dt) -> str:
    """Format datetime for display."""
    if dt is None:
        return "N/A"
    if isinstance(dt, str):
        return dt
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_duration(seconds: float) -> str:
    """Format duration for display."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"


def format_status(status: str) -> str:
    """Format status with color if available."""
    colors = {
        "running": "\033[33m",  # Yellow
        "completed": "\033[32m",  # Green
        "failed": "\033[31m",  # Red
        "pending": "\033[36m",  # Cyan
        "cancelled": "\033[90m",  # Gray
    }
    reset = "\033[0m"

    color = colors.get(status.lower(), "")
    if color:
        return f"{color}{status}{reset}"
    return status


def format_size(bytes_count: int) -> str:
    """Format byte size for display."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if bytes_count < 1024:
            return f"{bytes_count:.1f} {unit}"
        bytes_count /= 1024
    return f"{bytes_count:.1f} PB"


def truncate(text: str, max_length: int = 50) -> str:
    """Truncate text with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def print_table(headers: list, rows: list, widths: list = None):
    """Print a simple table."""
    if not rows:
        print("No data")
        return

    # Calculate widths if not provided
    if not widths:
        widths = [len(h) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                if i < len(widths):
                    widths[i] = max(widths[i], len(str(cell)))

    # Print header
    header_line = " | ".join(
        str(h).ljust(widths[i]) for i, h in enumerate(headers)
    )
    print(header_line)
    print("-" * len(header_line))

    # Print rows
    for row in rows:
        row_line = " | ".join(
            str(cell).ljust(widths[i]) if i < len(widths) else str(cell)
            for i, cell in enumerate(row)
        )
        print(row_line)


def confirm(message: str, default: bool = False) -> bool:
    """Simple confirmation prompt."""
    suffix = " [Y/n] " if default else " [y/N] "
    response = input(message + suffix).strip().lower()

    if not response:
        return default
    return response in ("y", "yes")
