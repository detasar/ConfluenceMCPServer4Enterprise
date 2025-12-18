"""Security module for Confluence MCP Server.

Provides enterprise-grade security features:
- Permission pre-checking
- Audit logging (SIEM-compatible)
- Sensitive content detection
"""

from .audit_logger import (
    AuditAction,
    AuditLogger,
    AuditLogEntry,
    AuditStatus,
    get_audit_logger,
)
from .permission_checker import (
    PermissionChecker,
    PermissionOperation,
    PermissionResult,
)
from .sensitive_detector import (
    SensitiveCategory,
    SensitiveContentDetector,
    SensitiveMatch,
    SensitivePattern,
    get_sensitive_detector,
)

__all__ = [
    # Audit logging
    "AuditAction",
    "AuditLogger",
    "AuditLogEntry",
    "AuditStatus",
    "get_audit_logger",
    # Permission checking
    "PermissionChecker",
    "PermissionOperation",
    "PermissionResult",
    # Sensitive content detection
    "SensitiveCategory",
    "SensitiveContentDetector",
    "SensitiveMatch",
    "SensitivePattern",
    "get_sensitive_detector",
]
