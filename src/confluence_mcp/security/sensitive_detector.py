"""Sensitive content detection for Confluence MCP Server.

Detects and optionally redacts sensitive information such as:
- Personal identifiable information (PII)
- Financial data
- Credentials
- Internal/confidential markers
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any

logger = logging.getLogger("confluence-mcp.security.sensitive")


class SensitiveCategory(str, Enum):
    """Categories of sensitive content."""

    PII = "pii"  # Personal Identifiable Information
    FINANCIAL = "financial"  # Financial data
    CREDENTIALS = "credentials"  # Passwords, tokens, keys
    INTERNAL = "internal"  # Internal/confidential markers
    HEALTH = "health"  # Health information
    CUSTOM = "custom"  # Custom patterns


@dataclass
class SensitivePattern:
    """A pattern for detecting sensitive content."""

    name: str
    pattern: str
    category: SensitiveCategory
    description: str
    redaction: str = "[REDACTED]"


@dataclass
class SensitiveMatch:
    """A match result from sensitive content detection."""

    pattern_name: str
    category: SensitiveCategory
    matched_text: str | None = None  # Only if redaction is disabled
    position: tuple[int, int] | None = None
    redacted: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "pattern_name": self.pattern_name,
            "category": self.category.value,
            "position": self.position,
            "redacted": self.redacted,
        }


# Default patterns for sensitive content detection
DEFAULT_PATTERNS: list[SensitivePattern] = [
    # PII - National IDs
    SensitivePattern(
        name="turkish_id",
        pattern=r"\b[1-9]\d{10}\b",  # 11-digit Turkish ID (TCKN)
        category=SensitiveCategory.PII,
        description="Turkish National ID (TCKN)",
        redaction="[TCKN_REDACTED]",
    ),
    SensitivePattern(
        name="ssn",
        pattern=r"\b\d{3}-\d{2}-\d{4}\b",  # US SSN
        category=SensitiveCategory.PII,
        description="US Social Security Number",
        redaction="[SSN_REDACTED]",
    ),
    # Financial - IBANs
    SensitivePattern(
        name="iban",
        pattern=r"\b[A-Z]{2}\d{2}\s?(?:\d{4}\s?){4,7}\d{0,2}\b",
        category=SensitiveCategory.FINANCIAL,
        description="International Bank Account Number (IBAN)",
        redaction="[IBAN_REDACTED]",
    ),
    # Financial - Credit Cards
    SensitivePattern(
        name="credit_card",
        pattern=r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b",
        category=SensitiveCategory.FINANCIAL,
        description="Credit Card Number",
        redaction="[CARD_REDACTED]",
    ),
    SensitivePattern(
        name="credit_card_spaced",
        pattern=r"\b\d{4}[\s-]\d{4}[\s-]\d{4}[\s-]\d{4}\b",
        category=SensitiveCategory.FINANCIAL,
        description="Credit Card Number (spaced)",
        redaction="[CARD_REDACTED]",
    ),
    # Credentials
    SensitivePattern(
        name="password_field",
        pattern=r"(?i)(?:password|parola|şifre)\s*[:=]\s*[^\s]+",
        category=SensitiveCategory.CREDENTIALS,
        description="Password in text",
        redaction="[PASSWORD_REDACTED]",
    ),
    SensitivePattern(
        name="api_key",
        pattern=r"(?i)(?:api[_-]?key|apikey)\s*[:=]\s*[a-zA-Z0-9_\-]{20,}",
        category=SensitiveCategory.CREDENTIALS,
        description="API Key",
        redaction="[API_KEY_REDACTED]",
    ),
    SensitivePattern(
        name="bearer_token",
        pattern=r"(?i)bearer\s+[a-zA-Z0-9_\-\.]+",
        category=SensitiveCategory.CREDENTIALS,
        description="Bearer Token",
        redaction="[TOKEN_REDACTED]",
    ),
    SensitivePattern(
        name="private_key",
        pattern=r"-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----",
        category=SensitiveCategory.CREDENTIALS,
        description="Private Key",
        redaction="[PRIVATE_KEY_REDACTED]",
    ),
    # Internal markers
    SensitivePattern(
        name="confidential_marker",
        pattern=r"(?i)\b(?:confidential|gizli|internal[_\s-]?only|restricted)\b",
        category=SensitiveCategory.INTERNAL,
        description="Confidentiality marker",
        redaction=None,  # Don't redact, just flag
    ),
    # Email addresses
    SensitivePattern(
        name="email",
        pattern=r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b",
        category=SensitiveCategory.PII,
        description="Email address",
        redaction="[EMAIL_REDACTED]",
    ),
    # Phone numbers (Turkish format)
    SensitivePattern(
        name="phone_tr",
        pattern=r"\b(?:\+90|0)?[\s-]?(?:5\d{2})[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}\b",
        category=SensitiveCategory.PII,
        description="Turkish phone number",
        redaction="[PHONE_REDACTED]",
    ),
    # CVV/CVC
    SensitivePattern(
        name="cvv",
        pattern=r"(?i)(?:cvv|cvc|cvv2|cvc2)\s*[:=]?\s*\d{3,4}",
        category=SensitiveCategory.FINANCIAL,
        description="Card CVV/CVC",
        redaction="[CVV_REDACTED]",
    ),
]


class SensitiveContentDetector:
    """Detects and optionally redacts sensitive content in text.

    Used for:
    1. Security auditing - flag content with sensitive data
    2. Logging - redact sensitive data before logging
    3. Compliance - detect PII, financial data, etc.
    """

    def __init__(
        self,
        patterns: list[SensitivePattern] | None = None,
        enabled: bool = True,
    ):
        """Initialize detector.

        Args:
            patterns: Custom patterns (uses defaults if not specified)
            enabled: Whether detection is enabled
        """
        self.patterns = patterns or DEFAULT_PATTERNS
        self.enabled = enabled
        self._compiled_patterns: dict[str, re.Pattern] = {}
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """Pre-compile regex patterns for performance."""
        for pattern in self.patterns:
            try:
                self._compiled_patterns[pattern.name] = re.compile(pattern.pattern)
            except re.error as e:
                logger.error(f"Invalid regex pattern '{pattern.name}': {e}")

    def detect(self, text: str) -> tuple[bool, list[SensitiveMatch]]:
        """Detect sensitive content in text.

        Args:
            text: Text to analyze

        Returns:
            Tuple of (has_sensitive_content, list of matches)
        """
        if not self.enabled or not text:
            return False, []

        matches: list[SensitiveMatch] = []

        for pattern in self.patterns:
            compiled = self._compiled_patterns.get(pattern.name)
            if not compiled:
                continue

            for match in compiled.finditer(text):
                matches.append(
                    SensitiveMatch(
                        pattern_name=pattern.name,
                        category=pattern.category,
                        position=(match.start(), match.end()),
                        redacted=False,
                    )
                )

        return len(matches) > 0, matches

    def redact(self, text: str) -> tuple[str, list[SensitiveMatch]]:
        """Detect and redact sensitive content.

        Args:
            text: Text to analyze and redact

        Returns:
            Tuple of (redacted text, list of matches)
        """
        if not self.enabled or not text:
            return text, []

        matches: list[SensitiveMatch] = []
        redacted_text = text

        for pattern in self.patterns:
            compiled = self._compiled_patterns.get(pattern.name)
            if not compiled:
                continue

            if pattern.redaction:
                # Find all matches first
                for match in compiled.finditer(text):
                    matches.append(
                        SensitiveMatch(
                            pattern_name=pattern.name,
                            category=pattern.category,
                            position=(match.start(), match.end()),
                            redacted=True,
                        )
                    )

                # Then redact
                redacted_text = compiled.sub(pattern.redaction, redacted_text)
            else:
                # Just detect, don't redact
                for match in compiled.finditer(text):
                    matches.append(
                        SensitiveMatch(
                            pattern_name=pattern.name,
                            category=pattern.category,
                            position=(match.start(), match.end()),
                            redacted=False,
                        )
                    )

        return redacted_text, matches

    def get_categories(self, matches: list[SensitiveMatch]) -> set[SensitiveCategory]:
        """Get unique categories from matches.

        Args:
            matches: List of sensitive matches

        Returns:
            Set of matched categories
        """
        return {m.category for m in matches}

    def get_pattern_names(self, matches: list[SensitiveMatch]) -> list[str]:
        """Get pattern names from matches.

        Args:
            matches: List of sensitive matches

        Returns:
            List of matched pattern names
        """
        return [m.pattern_name for m in matches]

    def add_pattern(self, pattern: SensitivePattern) -> None:
        """Add a custom pattern.

        Args:
            pattern: Pattern to add
        """
        self.patterns.append(pattern)
        try:
            self._compiled_patterns[pattern.name] = re.compile(pattern.pattern)
        except re.error as e:
            logger.error(f"Invalid regex pattern '{pattern.name}': {e}")

    def remove_pattern(self, pattern_name: str) -> bool:
        """Remove a pattern by name.

        Args:
            pattern_name: Name of pattern to remove

        Returns:
            True if removed, False if not found
        """
        for i, p in enumerate(self.patterns):
            if p.name == pattern_name:
                self.patterns.pop(i)
                self._compiled_patterns.pop(pattern_name, None)
                return True
        return False


# Global instance
_detector: SensitiveContentDetector | None = None


def get_sensitive_detector() -> SensitiveContentDetector:
    """Get the global sensitive content detector."""
    global _detector
    if _detector is None:
        import os

        enabled = os.getenv("SENSITIVE_CONTENT_DETECTION", "true").lower() == "true"
        _detector = SensitiveContentDetector(enabled=enabled)
    return _detector
