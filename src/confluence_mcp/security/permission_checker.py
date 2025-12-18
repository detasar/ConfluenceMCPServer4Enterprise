"""Permission pre-checker for Confluence content.

Provides explicit permission validation before API calls for enhanced security
and better user experience with localized error messages.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from confluence_mcp.confluence.client import ConfluenceClient

logger = logging.getLogger("confluence-mcp.security.permission")


class PermissionOperation(str, Enum):
    """Supported permission operations."""

    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    CREATE = "create"


@dataclass
class PermissionResult:
    """Result of a permission check."""

    has_permission: bool
    operation: PermissionOperation
    content_id: str | None = None
    space_key: str | None = None
    user_id: str | None = None
    error_message: str | None = None
    error_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "has_permission": self.has_permission,
            "operation": self.operation.value,
            "content_id": self.content_id,
            "space_key": self.space_key,
            "user_id": self.user_id,
            "error_message": self.error_message,
            "error_code": self.error_code,
        }


class PermissionChecker:
    """Handles permission pre-checks for Confluence content.

    Provides an additional security layer by explicitly checking permissions
    before allowing operations. While Confluence API already enforces permissions,
    this pre-check provides:
    - Better error messages (localized)
    - Audit logging before access attempt
    - Reduced API load for unauthorized requests
    """

    def __init__(self, confluence_client: ConfluenceClient):
        """Initialize permission checker.

        Args:
            confluence_client: Configured Confluence client
        """
        self.client = confluence_client
        self._permission_cache: dict[str, PermissionResult] = {}
        self._cache_ttl = 300  # 5 minutes

    async def check_content_permission(
        self,
        content_id: str,
        operation: PermissionOperation,
        user_id: str | None = None,
    ) -> PermissionResult:
        """Check if user has permission to perform operation on content.

        Args:
            content_id: Confluence content ID (page, blog, etc.)
            operation: Operation to check (read, update, delete)
            user_id: User account ID (uses current user if not specified)

        Returns:
            PermissionResult with check outcome
        """
        cache_key = f"{content_id}:{operation.value}:{user_id or 'current'}"

        # Check cache first
        if cache_key in self._permission_cache:
            cached = self._permission_cache[cache_key]
            logger.debug(f"Permission cache hit: {cache_key} -> {cached.has_permission}")
            return cached

        try:
            # Get current user if not specified
            if not user_id:
                user_info = self.client.get_current_user_info()
                user_id = user_info.get("accountId") or user_info.get("userKey")

            # Confluence REST API permission check
            # POST /rest/api/content/{id}/permission/check
            endpoint = f"/rest/api/content/{content_id}/permission/check"

            payload = {
                "subject": {
                    "type": "user",
                    "identifier": user_id,
                },
                "operation": operation.value,
            }

            response = self.client.confluence.post(endpoint, data=payload)

            has_permission = response.get("hasPermission", False)

            result = PermissionResult(
                has_permission=has_permission,
                operation=operation,
                content_id=content_id,
                user_id=user_id,
            )

            # Cache the result
            self._permission_cache[cache_key] = result

            logger.debug(
                f"Permission check: content={content_id}, op={operation.value}, "
                f"user={user_id}, result={has_permission}"
            )

            return result

        except Exception as e:
            error_code = "PERMISSION_CHECK_FAILED"
            error_message = str(e)

            # Handle specific HTTP errors
            if hasattr(e, "response") and hasattr(e.response, "status_code"):
                status = e.response.status_code
                if status == 404:
                    error_code = "CONTENT_NOT_FOUND"
                    error_message = f"Content not found: {content_id}"
                elif status in (401, 403):
                    error_code = "ACCESS_DENIED"
                    error_message = "Access denied"

            logger.warning(
                f"Permission check failed: content={content_id}, error={error_message}"
            )

            return PermissionResult(
                has_permission=False,
                operation=operation,
                content_id=content_id,
                user_id=user_id,
                error_message=error_message,
                error_code=error_code,
            )

    async def check_space_permission(
        self,
        space_key: str,
        operation: PermissionOperation,
        user_id: str | None = None,
    ) -> PermissionResult:
        """Check if user has permission to perform operation in a space.

        Args:
            space_key: Confluence space key
            operation: Operation to check
            user_id: User account ID

        Returns:
            PermissionResult with check outcome
        """
        try:
            # Get space to verify it exists and user can see it
            space = self.client.confluence.get_space(space_key)

            if not space:
                return PermissionResult(
                    has_permission=False,
                    operation=operation,
                    space_key=space_key,
                    error_code="SPACE_NOT_FOUND",
                    error_message=f"Space not found: {space_key}",
                )

            # For read, if we can get the space, we have read access
            if operation == PermissionOperation.READ:
                return PermissionResult(
                    has_permission=True,
                    operation=operation,
                    space_key=space_key,
                    user_id=user_id,
                )

            # For write operations, check space permissions
            # This is a simplified check - full implementation would use
            # /rest/api/space/{spaceKey}/permission endpoint
            permissions = space.get("permissions", [])

            operation_mapping = {
                PermissionOperation.CREATE: "create",
                PermissionOperation.UPDATE: "write",
                PermissionOperation.DELETE: "delete",
            }

            required_perm = operation_mapping.get(operation, "read")

            has_permission = any(
                p.get("operation", {}).get("operation") == required_perm
                for p in permissions
            )

            return PermissionResult(
                has_permission=has_permission,
                operation=operation,
                space_key=space_key,
                user_id=user_id,
            )

        except Exception as e:
            logger.warning(f"Space permission check failed: {space_key}, error={e}")

            return PermissionResult(
                has_permission=False,
                operation=operation,
                space_key=space_key,
                error_code="PERMISSION_CHECK_FAILED",
                error_message=str(e),
            )

    def check_space_filter(self, space_key: str, allowed_spaces: list[str] | None) -> bool:
        """Check if space is in the allowed spaces filter.

        Args:
            space_key: Space key to check
            allowed_spaces: List of allowed space keys (None means all allowed)

        Returns:
            True if space is allowed, False otherwise
        """
        if not allowed_spaces:
            return True

        return space_key.upper() in [s.upper() for s in allowed_spaces]

    def clear_cache(self) -> None:
        """Clear the permission cache."""
        self._permission_cache.clear()
        logger.debug("Permission cache cleared")

    def remove_from_cache(self, content_id: str) -> None:
        """Remove specific content from cache.

        Args:
            content_id: Content ID to remove
        """
        keys_to_remove = [k for k in self._permission_cache if k.startswith(f"{content_id}:")]
        for key in keys_to_remove:
            del self._permission_cache[key]
        logger.debug(f"Removed {len(keys_to_remove)} cache entries for content {content_id}")
