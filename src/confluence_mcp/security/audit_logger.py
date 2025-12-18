"""Audit logging for Confluence MCP Server.

Provides SIEM-compatible audit logging in JSON Lines format for
compliance, security monitoring, and debugging.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

logger = logging.getLogger("confluence-mcp.security.audit")


class AuditAction(str, Enum):
    """Audit log action types."""

    # Read operations
    SEARCH = "search"
    PAGE_READ = "page_read"
    COMMENTS_READ = "comments_read"
    LABELS_READ = "labels_read"
    SPACE_LIST = "space_list"
    USER_SEARCH = "user_search"

    # Write operations
    PAGE_CREATE = "page_create"
    PAGE_UPDATE = "page_update"
    PAGE_DELETE = "page_delete"
    COMMENT_ADD = "comment_add"
    LABEL_ADD = "label_add"

    # Security events
    PERMISSION_CHECK = "permission_check"
    PERMISSION_DENIED = "permission_denied"
    AUTHENTICATION_SUCCESS = "authentication_success"
    AUTHENTICATION_FAILURE = "authentication_failure"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    SENSITIVE_CONTENT_DETECTED = "sensitive_content_detected"


class AuditStatus(str, Enum):
    """Audit log status."""

    SUCCESS = "success"
    DENIED = "denied"
    ERROR = "error"
    WARNING = "warning"


@dataclass
class AuditLogEntry:
    """Audit log entry structure.

    Compatible with common SIEM systems (Splunk, ELK, etc.)
    """

    # Required fields
    timestamp: str
    request_id: str
    action: str
    status: str

    # User context
    user_id: str | None = None
    user_email: str | None = None
    user_display_name: str | None = None
    client_ip: str | None = None

    # Request details
    tool_name: str | None = None
    operation: str | None = None

    # Resource details
    resource_type: str | None = None
    resource_id: str | None = None
    space_key: str | None = None

    # Result details
    error_code: str | None = None
    error_message: str | None = None

    # Timing
    duration_ms: int | None = None

    # Security flags
    permission_check_result: bool | None = None
    sensitive_content: bool = False
    sensitive_patterns: list[str] = field(default_factory=list)

    # Additional context
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> str:
        """Convert to JSON string for logging."""
        data = asdict(self)
        # Remove None values for cleaner output
        data = {k: v for k, v in data.items() if v is not None}
        return json.dumps(data, ensure_ascii=False, default=str)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class AuditLogger:
    """Audit logger for security and compliance logging.

    Writes logs in JSON Lines format to:
    1. File (if configured)
    2. Standard logging (always)

    Logs are designed to be ingested by SIEM systems.
    """

    _instance: AuditLogger | None = None

    def __new__(cls) -> AuditLogger:
        """Singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        """Initialize audit logger."""
        if self._initialized:
            return

        self._initialized = True
        self._enabled = os.getenv("AUDIT_ENABLED", "true").lower() == "true"
        self._log_path = os.getenv("AUDIT_LOG_PATH")
        self._redact_sensitive = os.getenv("REDACT_SENSITIVE_IN_LOGS", "true").lower() == "true"

        if self._log_path:
            self._ensure_log_directory()

        logger.info(
            f"Audit logger initialized: enabled={self._enabled}, "
            f"file={self._log_path or 'none'}"
        )

    def _ensure_log_directory(self) -> None:
        """Ensure the log directory exists."""
        if self._log_path:
            log_dir = Path(self._log_path).parent
            log_dir.mkdir(parents=True, exist_ok=True)

    def _write_to_file(self, entry: AuditLogEntry) -> None:
        """Write audit entry to file."""
        if not self._log_path:
            return

        try:
            with open(self._log_path, "a", encoding="utf-8") as f:
                f.write(entry.to_json() + "\n")
        except Exception as e:
            logger.error(f"Failed to write audit log to file: {e}")

    def log(
        self,
        action: AuditAction,
        status: AuditStatus,
        *,
        user_id: str | None = None,
        user_email: str | None = None,
        user_display_name: str | None = None,
        client_ip: str | None = None,
        tool_name: str | None = None,
        operation: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        space_key: str | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        duration_ms: int | None = None,
        permission_check_result: bool | None = None,
        sensitive_content: bool = False,
        sensitive_patterns: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        request_id: str | None = None,
    ) -> AuditLogEntry:
        """Log an audit event.

        Args:
            action: The action being performed
            status: The result status
            user_id: User's Confluence account ID
            user_email: User's email address
            user_display_name: User's display name
            client_ip: Client IP address
            tool_name: MCP tool name
            operation: Operation type (read, create, update, delete)
            resource_type: Resource type (page, space, comment)
            resource_id: Resource identifier
            space_key: Confluence space key
            error_code: Error code if failed
            error_message: Error message if failed
            duration_ms: Request duration in milliseconds
            permission_check_result: Result of permission check
            sensitive_content: Whether sensitive content was detected
            sensitive_patterns: Matched sensitive patterns
            metadata: Additional context data
            request_id: Request identifier (generated if not provided)

        Returns:
            The created audit log entry
        """
        if not self._enabled:
            # Return empty entry if disabled
            return AuditLogEntry(
                timestamp=datetime.now(timezone.utc).isoformat(),
                request_id=request_id or str(uuid.uuid4()),
                action=action.value,
                status=status.value,
            )

        # Redact sensitive information if enabled
        if self._redact_sensitive:
            if user_email:
                user_email = self._redact_email(user_email)

        entry = AuditLogEntry(
            timestamp=datetime.now(timezone.utc).isoformat(),
            request_id=request_id or str(uuid.uuid4()),
            action=action.value,
            status=status.value,
            user_id=user_id,
            user_email=user_email,
            user_display_name=user_display_name,
            client_ip=client_ip,
            tool_name=tool_name,
            operation=operation,
            resource_type=resource_type,
            resource_id=resource_id,
            space_key=space_key,
            error_code=error_code,
            error_message=error_message,
            duration_ms=duration_ms,
            permission_check_result=permission_check_result,
            sensitive_content=sensitive_content,
            sensitive_patterns=sensitive_patterns or [],
            metadata=metadata or {},
        )

        # Log to standard logger
        log_level = logging.INFO
        if status == AuditStatus.ERROR:
            log_level = logging.ERROR
        elif status == AuditStatus.DENIED:
            log_level = logging.WARNING
        elif status == AuditStatus.WARNING:
            log_level = logging.WARNING

        logger.log(log_level, f"AUDIT: {entry.to_json()}")

        # Write to file
        self._write_to_file(entry)

        return entry

    def _redact_email(self, email: str) -> str:
        """Redact email address for logging."""
        if "@" not in email:
            return email

        local, domain = email.rsplit("@", 1)
        if len(local) <= 2:
            redacted_local = "*" * len(local)
        else:
            redacted_local = local[0] + "*" * (len(local) - 2) + local[-1]

        return f"{redacted_local}@{domain}"

    def log_read(
        self,
        tool_name: str,
        resource_type: str,
        resource_id: str,
        user_id: str | None = None,
        **kwargs: Any,
    ) -> AuditLogEntry:
        """Convenience method for logging read operations."""
        return self.log(
            AuditAction.PAGE_READ if resource_type == "page" else AuditAction.SEARCH,
            AuditStatus.SUCCESS,
            tool_name=tool_name,
            operation="read",
            resource_type=resource_type,
            resource_id=resource_id,
            user_id=user_id,
            **kwargs,
        )

    def log_write(
        self,
        action: AuditAction,
        resource_type: str,
        resource_id: str,
        user_id: str | None = None,
        **kwargs: Any,
    ) -> AuditLogEntry:
        """Convenience method for logging write operations."""
        return self.log(
            action,
            AuditStatus.SUCCESS,
            operation="write",
            resource_type=resource_type,
            resource_id=resource_id,
            user_id=user_id,
            **kwargs,
        )

    def log_permission_denied(
        self,
        tool_name: str,
        resource_type: str,
        resource_id: str,
        user_id: str | None = None,
        reason: str | None = None,
        **kwargs: Any,
    ) -> AuditLogEntry:
        """Log a permission denied event."""
        return self.log(
            AuditAction.PERMISSION_DENIED,
            AuditStatus.DENIED,
            tool_name=tool_name,
            resource_type=resource_type,
            resource_id=resource_id,
            user_id=user_id,
            error_code="PERMISSION_DENIED",
            error_message=reason,
            permission_check_result=False,
            **kwargs,
        )

    def log_error(
        self,
        tool_name: str,
        error_code: str,
        error_message: str,
        **kwargs: Any,
    ) -> AuditLogEntry:
        """Log an error event."""
        return self.log(
            AuditAction.PAGE_READ,  # Will be overridden by tool_name context
            AuditStatus.ERROR,
            tool_name=tool_name,
            error_code=error_code,
            error_message=error_message,
            **kwargs,
        )


# Global instance
_audit_logger: AuditLogger | None = None


def get_audit_logger() -> AuditLogger:
    """Get the global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger
