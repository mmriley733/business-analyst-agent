"""
Webhook Signature
Owner: Dev (Coder Agent)

HMAC signature generation and verification for webhooks.
"""

import hashlib
import hmac
import time
from typing import Optional


def sign_payload(
    payload: str,
    secret: str,
    timestamp: Optional[int] = None,
    algorithm: str = "sha256",
) -> tuple[str, int]:
    """
    Sign a webhook payload.

    Args:
        payload: JSON payload string
        secret: Webhook secret
        timestamp: Unix timestamp (defaults to now)
        algorithm: Hash algorithm (sha256 or sha1)

    Returns:
        Tuple of (signature, timestamp)
    """
    timestamp = timestamp or int(time.time())

    # Create signed payload
    signed_payload = f"{timestamp}.{payload}"

    # Generate HMAC
    if algorithm == "sha256":
        signature = hmac.new(
            secret.encode(),
            signed_payload.encode(),
            hashlib.sha256,
        ).hexdigest()
    elif algorithm == "sha1":
        signature = hmac.new(
            secret.encode(),
            signed_payload.encode(),
            hashlib.sha1,
        ).hexdigest()
    else:
        raise ValueError(f"Unsupported algorithm: {algorithm}")

    return f"v1={signature}", timestamp


def verify_signature(
    payload: str,
    signature: str,
    secret: str,
    timestamp: int,
    tolerance: int = 300,
    algorithm: str = "sha256",
) -> bool:
    """
    Verify a webhook signature.

    Args:
        payload: Received JSON payload string
        signature: Received signature header
        secret: Webhook secret
        timestamp: Received timestamp
        tolerance: Maximum age in seconds (default 5 minutes)
        algorithm: Hash algorithm

    Returns:
        True if signature is valid
    """
    # Check timestamp is within tolerance
    now = int(time.time())
    if abs(now - timestamp) > tolerance:
        return False

    # Extract signature value
    if signature.startswith("v1="):
        signature = signature[3:]

    # Compute expected signature
    expected, _ = sign_payload(payload, secret, timestamp, algorithm)
    expected = expected[3:]  # Remove v1= prefix

    # Constant-time comparison
    return hmac.compare_digest(signature, expected)


def generate_secret(length: int = 32) -> str:
    """
    Generate a webhook secret.

    Args:
        length: Secret length in bytes

    Returns:
        Hex-encoded secret string
    """
    import secrets
    return secrets.token_hex(length)


def create_signature_header(
    payload: str,
    secret: str,
) -> dict:
    """
    Create signature headers for a webhook request.

    Args:
        payload: JSON payload string
        secret: Webhook secret

    Returns:
        Dict of headers to add to request
    """
    signature, timestamp = sign_payload(payload, secret)

    return {
        "X-Webhook-Signature": signature,
        "X-Webhook-Timestamp": str(timestamp),
    }


def parse_signature_header(
    signature_header: str,
) -> tuple[str, str, Optional[int]]:
    """
    Parse a webhook signature header.

    Supports formats:
    - "v1=signature"
    - "t=timestamp,v1=signature"

    Returns:
        Tuple of (version, signature, timestamp)
    """
    if "," in signature_header:
        # Extended format with timestamp
        parts = {}
        for part in signature_header.split(","):
            key, value = part.split("=", 1)
            parts[key] = value

        return (
            "v1",
            parts.get("v1", ""),
            int(parts["t"]) if "t" in parts else None,
        )
    else:
        # Simple format
        if "=" in signature_header:
            version, sig = signature_header.split("=", 1)
            return version, sig, None
        return "v0", signature_header, None
