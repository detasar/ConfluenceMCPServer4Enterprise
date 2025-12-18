"""Permission matrix for mock Confluence.

Defines who can access what in a realistic enterprise scenario:
- Space-level permissions
- Page-level restrictions
- Operation permissions (read, write, delete, admin)
"""

from dataclasses import dataclass
from typing import Optional
from enum import Enum


class Operation(str, Enum):
    """Permission operations."""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    ADMIN = "admin"


@dataclass
class PermissionResult:
    """Result of a permission check."""
    allowed: bool
    user_id: str
    resource_type: str
    resource_id: str
    operation: str
    reason: Optional[str] = None


# ============================================================================
# SPACE PERMISSIONS - Who can access which spaces
# ============================================================================

# Format: space_key -> {role/user_id: [operations]}
SPACE_PERMISSIONS = {
    "DEV": {
        # Roles
        "admin": [Operation.READ, Operation.WRITE, Operation.DELETE, Operation.ADMIN],
        "team_lead": [Operation.READ, Operation.WRITE, Operation.DELETE],
        "developer": [Operation.READ, Operation.WRITE],
        "junior_developer": [Operation.READ, Operation.WRITE],
        "new_employee": [Operation.READ],
        "service_account": [Operation.READ],
        # Specific users
        "sec001": [Operation.READ],  # Security can audit
        "ext001": [Operation.READ],  # External contractor limited
    },
    "ENGINEERING": {
        "admin": [Operation.READ, Operation.WRITE, Operation.DELETE, Operation.ADMIN],
        "team_lead": [Operation.READ, Operation.WRITE, Operation.DELETE],
        "developer": [Operation.READ, Operation.WRITE],
        "junior_developer": [Operation.READ],
        "service_account": [Operation.READ],
    },
    "HR": {
        "admin": [Operation.READ, Operation.WRITE, Operation.DELETE, Operation.ADMIN],
        "hr_manager": [Operation.READ, Operation.WRITE, Operation.DELETE],
        "hr_specialist": [Operation.READ, Operation.WRITE],
        # Only HR can access - no developers!
    },
    "SEC": {
        "admin": [Operation.READ, Operation.WRITE, Operation.DELETE, Operation.ADMIN],
        "ciso": [Operation.READ, Operation.WRITE, Operation.DELETE, Operation.ADMIN],
        "security_analyst": [Operation.READ, Operation.WRITE],
        # Highly restricted - only security team
    },
    "FINANCE": {
        "admin": [Operation.READ, Operation.WRITE, Operation.DELETE, Operation.ADMIN],
        "finance_manager": [Operation.READ, Operation.WRITE, Operation.DELETE],
        "ciso": [Operation.READ],  # CISO can audit
    },
    "PUBLIC": {
        # Everyone can read public space
        "admin": [Operation.READ, Operation.WRITE, Operation.DELETE, Operation.ADMIN],
        "team_lead": [Operation.READ, Operation.WRITE],
        "developer": [Operation.READ],
        "junior_developer": [Operation.READ],
        "hr_manager": [Operation.READ, Operation.WRITE],
        "hr_specialist": [Operation.READ],
        "security_analyst": [Operation.READ],
        "ciso": [Operation.READ, Operation.WRITE],
        "finance_manager": [Operation.READ],
        "new_employee": [Operation.READ],
        "contractor": [Operation.READ],
        "service_account": [Operation.READ],
    },
}


# ============================================================================
# PAGE-LEVEL RESTRICTIONS - Additional restrictions on specific pages
# ============================================================================

# Pages with extra restrictions (beyond space permissions)
PAGE_RESTRICTIONS = {
    # Salary information - only HR managers
    "hr_002": {
        "restricted_to_roles": ["admin", "hr_manager"],
        "restricted_to_users": [],
        "reason": "Salary information - restricted access",
    },
    # Security incident reports - only security team
    "sec_002": {
        "restricted_to_roles": ["admin", "ciso", "security_analyst"],
        "restricted_to_users": [],
        "reason": "Security incident - restricted access",
    },
    # Board meeting notes - executives only
    "fin_002": {
        "restricted_to_roles": ["admin", "ciso", "finance_manager"],
        "restricted_to_users": [],
        "reason": "Board meeting - executive access only",
    },
    # Draft architecture - team leads only
    "eng_003": {
        "restricted_to_roles": ["admin", "team_lead", "ciso"],
        "restricted_to_users": ["dev001"],  # Specific user override
        "reason": "Draft document - restricted access",
    },
}


def get_user_permissions(user_id: str, user_role: str, space_key: str) -> list[Operation]:
    """Get permissions for a user in a space.

    Args:
        user_id: User account ID
        user_role: User's role
        space_key: Space key

    Returns:
        List of allowed operations
    """
    space_perms = SPACE_PERMISSIONS.get(space_key, {})

    # Check user-specific permissions first
    if user_id in space_perms:
        return space_perms[user_id]

    # Then check role-based permissions
    if user_role in space_perms:
        return space_perms[user_role]

    # No permissions
    return []


def check_permission(
    user_id: str,
    user_role: str,
    space_key: str,
    page_id: Optional[str],
    operation: Operation,
) -> PermissionResult:
    """Check if user has permission for an operation.

    Args:
        user_id: User account ID
        user_role: User's role
        space_key: Space key
        page_id: Page ID (optional, for page-level checks)
        operation: Operation to check

    Returns:
        PermissionResult with decision and reason
    """
    resource_type = "page" if page_id else "space"
    resource_id = page_id or space_key

    # 1. Check space-level permissions
    allowed_ops = get_user_permissions(user_id, user_role, space_key)

    if operation not in allowed_ops:
        return PermissionResult(
            allowed=False,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            operation=operation.value,
            reason=f"No {operation.value} permission for space {space_key}",
        )

    # 2. Check page-level restrictions if applicable
    if page_id and page_id in PAGE_RESTRICTIONS:
        restriction = PAGE_RESTRICTIONS[page_id]

        # Check if user is in allowed users
        if user_id in restriction.get("restricted_to_users", []):
            return PermissionResult(
                allowed=True,
                user_id=user_id,
                resource_type=resource_type,
                resource_id=resource_id,
                operation=operation.value,
            )

        # Check if role is allowed
        if user_role not in restriction.get("restricted_to_roles", []):
            return PermissionResult(
                allowed=False,
                user_id=user_id,
                resource_type=resource_type,
                resource_id=resource_id,
                operation=operation.value,
                reason=restriction.get("reason", "Page has restricted access"),
            )

    # Permission granted
    return PermissionResult(
        allowed=True,
        user_id=user_id,
        resource_type=resource_type,
        resource_id=resource_id,
        operation=operation.value,
    )


def can_user_access_page(user_id: str, user_role: str, page: dict) -> bool:
    """Quick check if user can read a page.

    Args:
        user_id: User account ID
        user_role: User's role
        page: Page dict with space info

    Returns:
        True if user can read the page
    """
    space_key = page.get("space", {}).get("key", "")
    page_id = page.get("id", "")

    result = check_permission(user_id, user_role, space_key, page_id, Operation.READ)
    return result.allowed
