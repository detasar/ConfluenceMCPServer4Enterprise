"""Base model classes for Confluence MCP Server.

Provides common base classes for API response models:
- ApiModel: Base Pydantic model for API responses
- TimestampMixin: Common timestamp handling functionality
"""

from __future__ import annotations

import logging
from abc import abstractmethod
from datetime import datetime
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict

logger = logging.getLogger(__name__)


class ApiModel(BaseModel):
    """Base model for API responses with common functionality."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="ignore",  # Ignore extra fields from API responses
        populate_by_name=True,  # Allow population by field name or alias
    )

    @classmethod
    @abstractmethod
    def from_api_response(cls, data: dict[str, Any], **kwargs: Any) -> "ApiModel":
        """Create a model instance from an API response.

        Args:
            data: Raw API response data
            **kwargs: Additional parameters for model creation

        Returns:
            Model instance
        """
        ...

    def to_simplified_dict(self) -> dict[str, Any]:
        """Convert model to a simplified dictionary for responses.

        Override this method in subclasses to customize output.

        Returns:
            Simplified dictionary representation
        """
        return self.model_dump(exclude_none=True)


class TimestampMixin:
    """Mixin for models with timestamp fields.

    Provides common timestamp formatting functionality.
    """

    @staticmethod
    def format_timestamp(
        timestamp: str | None,
        input_format: str | None = None,
        output_format: str = "%Y-%m-%d %H:%M",
    ) -> str:
        """Format a timestamp string.

        Handles multiple input formats commonly returned by Atlassian APIs.

        Args:
            timestamp: ISO timestamp string or empty string
            input_format: Optional specific input format (auto-detected if not provided)
            output_format: Desired output format

        Returns:
            Formatted timestamp or original string if parsing fails
        """
        if not timestamp:
            return ""

        # Common formats from Atlassian APIs
        formats_to_try = [
            "%Y-%m-%dT%H:%M:%S.%f%z",  # With milliseconds and timezone
            "%Y-%m-%dT%H:%M:%S%z",  # Without milliseconds
            "%Y-%m-%dT%H:%M:%S.%fZ",  # With Z suffix
            "%Y-%m-%dT%H:%M:%SZ",  # Without milliseconds, Z suffix
            "%Y-%m-%d %H:%M:%S",  # Simple datetime
        ]

        if input_format:
            formats_to_try = [input_format] + formats_to_try

        for fmt in formats_to_try:
            try:
                # Handle Z suffix (UTC)
                ts = timestamp.replace("Z", "+0000") if timestamp.endswith("Z") else timestamp
                dt = datetime.strptime(ts, fmt)
                return dt.strftime(output_format)
            except ValueError:
                continue

        # Return original if parsing fails
        logger.debug(f"Could not parse timestamp: {timestamp}")
        return timestamp

    @staticmethod
    def parse_timestamp(timestamp: str | None) -> datetime | None:
        """Parse a timestamp string to datetime object.

        Args:
            timestamp: ISO timestamp string

        Returns:
            datetime object or None if parsing fails
        """
        if not timestamp:
            return None

        formats_to_try = [
            "%Y-%m-%dT%H:%M:%S.%f%z",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%d %H:%M:%S",
        ]

        for fmt in formats_to_try:
            try:
                ts = timestamp.replace("Z", "+0000") if timestamp.endswith("Z") else timestamp
                return datetime.strptime(ts, fmt)
            except ValueError:
                continue

        logger.debug(f"Could not parse timestamp: {timestamp}")
        return None


__all__ = ["ApiModel", "TimestampMixin"]
