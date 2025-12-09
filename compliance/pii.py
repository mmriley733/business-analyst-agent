"""
PII Detection
Owner: Dev (Coder Agent)

Detect and redact personally identifiable information.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Pattern, Tuple
import uuid

logger = logging.getLogger(__name__)


class PIIType(str, Enum):
    """Types of PII."""
    EMAIL = "email"
    PHONE = "phone"
    SSN = "ssn"
    CREDIT_CARD = "credit_card"
    IP_ADDRESS = "ip_address"
    NAME = "name"
    ADDRESS = "address"
    DATE_OF_BIRTH = "date_of_birth"
    PASSPORT = "passport"
    DRIVERS_LICENSE = "drivers_license"
    BANK_ACCOUNT = "bank_account"
    NATIONAL_ID = "national_id"
    MEDICAL_RECORD = "medical_record"
    BIOMETRIC = "biometric"
    CUSTOM = "custom"


class PIISeverity(str, Enum):
    """PII severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RedactionMethod(str, Enum):
    """Redaction methods."""
    MASK = "mask"  # Replace with ***
    HASH = "hash"  # Replace with hash
    REMOVE = "remove"  # Remove entirely
    ENCRYPT = "encrypt"  # Encrypt value
    TOKENIZE = "tokenize"  # Replace with token
    PARTIAL = "partial"  # Show partial (e.g., ***1234)


@dataclass
class PIIPattern:
    """A PII detection pattern."""
    pii_type: PIIType
    pattern: str
    flags: int = re.IGNORECASE
    severity: PIISeverity = PIISeverity.MEDIUM
    description: str = ""
    validation: Optional[Callable[[str], bool]] = None

    @property
    def compiled(self) -> Pattern:
        return re.compile(self.pattern, self.flags)


@dataclass
class PIIMatch:
    """A detected PII match."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    pii_type: PIIType = PIIType.CUSTOM
    value: str = ""  # Original value (may be redacted)
    redacted_value: str = ""

    # Location
    start: int = 0
    end: int = 0
    line_number: Optional[int] = None
    column: Optional[int] = None

    # Context
    context: str = ""  # Surrounding text
    field_name: str = ""  # If in structured data

    # Metadata
    severity: PIISeverity = PIISeverity.MEDIUM
    confidence: float = 1.0
    pattern_matched: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "pii_type": self.pii_type.value,
            "severity": self.severity.value,
            "start": self.start,
            "end": self.end,
            "confidence": self.confidence,
            "field_name": self.field_name,
        }


@dataclass
class PIIScanResult:
    """Result of a PII scan."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Matches
    matches: List[PIIMatch] = field(default_factory=list)

    # Summary
    total_matches: int = 0
    by_type: Dict[str, int] = field(default_factory=dict)
    by_severity: Dict[str, int] = field(default_factory=dict)

    # Source
    source_type: str = ""  # text, json, file
    source_name: str = ""
    source_size_bytes: int = 0

    # Processing
    scan_time_ms: float = 0.0
    redacted_content: str = ""

    # Timestamps
    scanned_at: datetime = field(default_factory=datetime.utcnow)

    def add_match(self, match: PIIMatch) -> None:
        """Add a match."""
        self.matches.append(match)
        self.total_matches += 1
        self.by_type[match.pii_type.value] = self.by_type.get(match.pii_type.value, 0) + 1
        self.by_severity[match.severity.value] = self.by_severity.get(match.severity.value, 0) + 1

    def has_critical(self) -> bool:
        """Check if any critical PII was found."""
        return self.by_severity.get(PIISeverity.CRITICAL.value, 0) > 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "total_matches": self.total_matches,
            "by_type": self.by_type,
            "by_severity": self.by_severity,
            "has_critical": self.has_critical(),
            "scan_time_ms": self.scan_time_ms,
            "scanned_at": self.scanned_at.isoformat(),
        }


class PIIDetector:
    """
    Detects PII in text and structured data.

    Features:
    - Pattern-based detection
    - Custom patterns
    - Confidence scoring
    - Context extraction
    """

    def __init__(self):
        self._patterns: List[PIIPattern] = []
        self._custom_detectors: Dict[str, Callable] = {}

        # Initialize default patterns
        self._init_default_patterns()

    def _init_default_patterns(self):
        """Initialize default PII patterns."""
        patterns = [
            # Email
            PIIPattern(
                pii_type=PIIType.EMAIL,
                pattern=r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
                severity=PIISeverity.MEDIUM,
                description="Email address",
            ),

            # Phone (various formats)
            PIIPattern(
                pii_type=PIIType.PHONE,
                pattern=r'\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b',
                severity=PIISeverity.MEDIUM,
                description="US phone number",
            ),
            PIIPattern(
                pii_type=PIIType.PHONE,
                pattern=r'\b\+?[0-9]{1,4}[-.\s]?[0-9]{2,4}[-.\s]?[0-9]{4,10}\b',
                severity=PIISeverity.MEDIUM,
                description="International phone number",
            ),

            # SSN
            PIIPattern(
                pii_type=PIIType.SSN,
                pattern=r'\b[0-9]{3}[-\s]?[0-9]{2}[-\s]?[0-9]{4}\b',
                severity=PIISeverity.CRITICAL,
                description="Social Security Number",
                validation=lambda x: self._validate_ssn(x),
            ),

            # Credit Card
            PIIPattern(
                pii_type=PIIType.CREDIT_CARD,
                pattern=r'\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b',
                severity=PIISeverity.CRITICAL,
                description="Credit card number",
                validation=lambda x: self._luhn_check(x),
            ),
            PIIPattern(
                pii_type=PIIType.CREDIT_CARD,
                pattern=r'\b[0-9]{4}[-\s]?[0-9]{4}[-\s]?[0-9]{4}[-\s]?[0-9]{4}\b',
                severity=PIISeverity.CRITICAL,
                description="Credit card with separators",
                validation=lambda x: self._luhn_check(re.sub(r'[-\s]', '', x)),
            ),

            # IP Address
            PIIPattern(
                pii_type=PIIType.IP_ADDRESS,
                pattern=r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b',
                severity=PIISeverity.LOW,
                description="IPv4 address",
            ),

            # Date of Birth
            PIIPattern(
                pii_type=PIIType.DATE_OF_BIRTH,
                pattern=r'\b(?:0?[1-9]|1[0-2])[/\-](?:0?[1-9]|[12][0-9]|3[01])[/\-](?:19|20)[0-9]{2}\b',
                severity=PIISeverity.MEDIUM,
                description="Date of birth (MM/DD/YYYY)",
            ),

            # Passport
            PIIPattern(
                pii_type=PIIType.PASSPORT,
                pattern=r'\b[A-Z]{1,2}[0-9]{6,9}\b',
                severity=PIISeverity.HIGH,
                description="Passport number",
            ),

            # Bank Account (basic patterns)
            PIIPattern(
                pii_type=PIIType.BANK_ACCOUNT,
                pattern=r'\b[0-9]{8,17}\b',
                severity=PIISeverity.HIGH,
                description="Bank account number",
            ),
        ]

        self._patterns = patterns

    def _validate_ssn(self, ssn: str) -> bool:
        """Validate SSN format."""
        clean = re.sub(r'[-\s]', '', ssn)
        if len(clean) != 9:
            return False
        # Check for invalid SSN patterns
        if clean.startswith('000') or clean.startswith('666'):
            return False
        if clean[3:5] == '00' or clean[5:] == '0000':
            return False
        return True

    def _luhn_check(self, number: str) -> bool:
        """Luhn algorithm for credit card validation."""
        def digits_of(n):
            return [int(d) for d in str(n)]

        digits = digits_of(number)
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]

        checksum = sum(odd_digits)
        for d in even_digits:
            checksum += sum(digits_of(d * 2))

        return checksum % 10 == 0

    def add_pattern(self, pattern: PIIPattern) -> None:
        """Add a custom pattern."""
        self._patterns.append(pattern)

    def add_detector(
        self,
        name: str,
        detector: Callable[[str], List[PIIMatch]],
    ) -> None:
        """Add a custom detector function."""
        self._custom_detectors[name] = detector

    def scan_text(
        self,
        text: str,
        pii_types: List[PIIType] = None,
        min_severity: PIISeverity = None,
    ) -> PIIScanResult:
        """Scan text for PII."""
        start_time = datetime.utcnow()

        result = PIIScanResult(
            source_type="text",
            source_size_bytes=len(text.encode()),
        )

        # Filter patterns if specific types requested
        patterns = self._patterns
        if pii_types:
            patterns = [p for p in patterns if p.pii_type in pii_types]

        severity_order = [PIISeverity.LOW, PIISeverity.MEDIUM, PIISeverity.HIGH, PIISeverity.CRITICAL]
        min_severity_index = severity_order.index(min_severity) if min_severity else 0

        # Scan with each pattern
        for pattern in patterns:
            if severity_order.index(pattern.severity) < min_severity_index:
                continue

            for match in pattern.compiled.finditer(text):
                value = match.group()

                # Validate if validator exists
                if pattern.validation and not pattern.validation(value):
                    continue

                # Calculate line number
                line_number = text[:match.start()].count('\n') + 1

                # Extract context
                context_start = max(0, match.start() - 20)
                context_end = min(len(text), match.end() + 20)
                context = text[context_start:context_end]

                pii_match = PIIMatch(
                    pii_type=pattern.pii_type,
                    value=value,
                    start=match.start(),
                    end=match.end(),
                    line_number=line_number,
                    context=context,
                    severity=pattern.severity,
                    pattern_matched=pattern.pattern,
                )

                result.add_match(pii_match)

        # Run custom detectors
        for name, detector in self._custom_detectors.items():
            try:
                custom_matches = detector(text)
                for match in custom_matches:
                    result.add_match(match)
            except Exception as e:
                logger.error(f"Custom detector {name} failed: {e}")

        result.scan_time_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        return result

    def scan_json(
        self,
        data: Dict[str, Any],
        sensitive_fields: List[str] = None,
    ) -> PIIScanResult:
        """Scan JSON/dict for PII."""
        result = PIIScanResult(source_type="json")

        def scan_value(value: Any, path: str = "") -> None:
            if isinstance(value, str):
                text_result = self.scan_text(value)
                for match in text_result.matches:
                    match.field_name = path
                    result.add_match(match)

            elif isinstance(value, dict):
                for key, val in value.items():
                    new_path = f"{path}.{key}" if path else key
                    scan_value(val, new_path)

            elif isinstance(value, list):
                for i, item in enumerate(value):
                    new_path = f"{path}[{i}]"
                    scan_value(item, new_path)

        scan_value(data)

        # Check for sensitive field names
        if sensitive_fields:
            def check_fields(obj: Any, path: str = "") -> None:
                if isinstance(obj, dict):
                    for key, val in obj.items():
                        new_path = f"{path}.{key}" if path else key
                        if any(sf.lower() in key.lower() for sf in sensitive_fields):
                            if isinstance(val, str) and val:
                                match = PIIMatch(
                                    pii_type=PIIType.CUSTOM,
                                    value=val,
                                    field_name=new_path,
                                    severity=PIISeverity.HIGH,
                                    confidence=0.8,
                                )
                                result.add_match(match)
                        check_fields(val, new_path)
                elif isinstance(obj, list):
                    for i, item in enumerate(obj):
                        check_fields(item, f"{path}[{i}]")

            check_fields(data)

        return result


class PIIRedactor:
    """
    Redacts PII from text and data.

    Features:
    - Multiple redaction methods
    - Configurable per PII type
    - Reversible tokenization
    """

    def __init__(self):
        self._method_config: Dict[PIIType, RedactionMethod] = {}
        self._token_map: Dict[str, str] = {}  # token -> original
        self._reverse_map: Dict[str, str] = {}  # original -> token

        # Default methods
        self._default_method = RedactionMethod.MASK
        self._set_default_methods()

    def _set_default_methods(self):
        """Set default redaction methods."""
        self._method_config = {
            PIIType.EMAIL: RedactionMethod.PARTIAL,
            PIIType.PHONE: RedactionMethod.PARTIAL,
            PIIType.SSN: RedactionMethod.MASK,
            PIIType.CREDIT_CARD: RedactionMethod.PARTIAL,
            PIIType.IP_ADDRESS: RedactionMethod.MASK,
            PIIType.NAME: RedactionMethod.MASK,
            PIIType.ADDRESS: RedactionMethod.MASK,
            PIIType.DATE_OF_BIRTH: RedactionMethod.MASK,
            PIIType.PASSPORT: RedactionMethod.MASK,
            PIIType.BANK_ACCOUNT: RedactionMethod.MASK,
        }

    def set_method(self, pii_type: PIIType, method: RedactionMethod) -> None:
        """Set redaction method for a PII type."""
        self._method_config[pii_type] = method

    def redact_text(
        self,
        text: str,
        matches: List[PIIMatch],
    ) -> str:
        """Redact PII from text."""
        # Sort matches by position (reverse order for safe replacement)
        sorted_matches = sorted(matches, key=lambda m: m.start, reverse=True)

        result = text
        for match in sorted_matches:
            method = self._method_config.get(match.pii_type, self._default_method)
            redacted = self._redact_value(match.value, match.pii_type, method)
            match.redacted_value = redacted
            result = result[:match.start] + redacted + result[match.end:]

        return result

    def _redact_value(
        self,
        value: str,
        pii_type: PIIType,
        method: RedactionMethod,
    ) -> str:
        """Redact a single value."""
        if method == RedactionMethod.MASK:
            return "[REDACTED]"

        elif method == RedactionMethod.REMOVE:
            return ""

        elif method == RedactionMethod.PARTIAL:
            return self._partial_redact(value, pii_type)

        elif method == RedactionMethod.HASH:
            import hashlib
            return hashlib.sha256(value.encode()).hexdigest()[:16]

        elif method == RedactionMethod.TOKENIZE:
            return self._tokenize(value)

        elif method == RedactionMethod.ENCRYPT:
            # Would use actual encryption
            return f"[ENCRYPTED:{uuid.uuid4().hex[:8]}]"

        return "[REDACTED]"

    def _partial_redact(self, value: str, pii_type: PIIType) -> str:
        """Partially redact a value."""
        if pii_type == PIIType.EMAIL:
            # Show first char and domain
            parts = value.split('@')
            if len(parts) == 2:
                return f"{parts[0][0]}***@{parts[1]}"

        elif pii_type == PIIType.PHONE:
            # Show last 4 digits
            clean = re.sub(r'[^\d]', '', value)
            if len(clean) >= 4:
                return f"***-***-{clean[-4:]}"

        elif pii_type == PIIType.CREDIT_CARD:
            # Show last 4 digits
            clean = re.sub(r'[^\d]', '', value)
            if len(clean) >= 4:
                return f"****-****-****-{clean[-4:]}"

        elif pii_type == PIIType.SSN:
            # Show last 4 digits
            clean = re.sub(r'[^\d]', '', value)
            if len(clean) >= 4:
                return f"***-**-{clean[-4:]}"

        # Default
        if len(value) > 4:
            return value[:2] + "*" * (len(value) - 4) + value[-2:]
        return "*" * len(value)

    def _tokenize(self, value: str) -> str:
        """Tokenize a value (reversible)."""
        if value in self._reverse_map:
            return self._reverse_map[value]

        token = f"[TOKEN_{uuid.uuid4().hex[:8]}]"
        self._token_map[token] = value
        self._reverse_map[value] = token
        return token

    def detokenize(self, text: str) -> str:
        """Reverse tokenization."""
        result = text
        for token, original in self._token_map.items():
            result = result.replace(token, original)
        return result

    def redact_json(
        self,
        data: Dict[str, Any],
        matches: List[PIIMatch],
    ) -> Dict[str, Any]:
        """Redact PII from JSON data."""
        import copy
        result = copy.deepcopy(data)

        def set_nested(obj: Any, path: str, value: str) -> None:
            """Set a nested value."""
            parts = []
            current = ""
            in_bracket = False

            for char in path:
                if char == '[':
                    if current:
                        parts.append(current)
                    current = ""
                    in_bracket = True
                elif char == ']':
                    parts.append(int(current))
                    current = ""
                    in_bracket = False
                elif char == '.':
                    if current:
                        parts.append(current)
                    current = ""
                else:
                    current += char

            if current:
                parts.append(current)

            # Navigate and set
            target = obj
            for part in parts[:-1]:
                target = target[part]
            target[parts[-1]] = value

        for match in matches:
            if match.field_name:
                method = self._method_config.get(match.pii_type, self._default_method)
                redacted = self._redact_value(match.value, match.pii_type, method)
                try:
                    set_nested(result, match.field_name, redacted)
                except (KeyError, IndexError) as e:
                    logger.warning(f"Could not redact field {match.field_name}: {e}")

        return result

    def get_token_map(self) -> Dict[str, str]:
        """Get token map for detokenization."""
        return dict(self._token_map)

    def clear_tokens(self) -> None:
        """Clear token maps."""
        self._token_map.clear()
        self._reverse_map.clear()
