"""Mock data package for realistic Confluence simulation.

This package provides a complete mock Confluence environment for testing:
- Users with different roles (admin, developer, HR, security, etc.)
- Personal Access Tokens (PAT) for authentication
- Spaces with different permission levels
- Pages with realistic content including sensitive data
- Comments and labels
- Permission checking that mirrors real Confluence

Example usage:
    from tests.mock_data import authenticate, search_pages, check_permission

    # Authenticate a user
    success, user, error = authenticate("pat_dev001_aB3cD4eF5gH6")

    # Search pages with permission filtering
    results = search_pages("API", user_id=user.account_id, user_role=user.role)

    # Check specific permission
    result = check_permission(user.account_id, user.role, "HR", "hr_002", Operation.READ)
"""

from .users import (
    USERS,
    TOKENS,
    OAUTH_TOKENS,
    MockUser,
    get_user_by_token,
    get_user_by_id,
    authenticate,
)
from .spaces import (
    SPACES,
    MockSpace,
    get_space,
    get_space_api_response,
    get_all_spaces_for_user,
)
from .pages import (
    PAGES,
    MockPage,
    get_page,
    get_page_api_response,
    search_pages,
    get_page_children,
)
from .comments import (
    COMMENTS,
    MockComment,
    get_comments_for_page,
)
from .labels import get_labels_for_page
from .permissions import (
    SPACE_PERMISSIONS,
    PAGE_RESTRICTIONS,
    Operation,
    PermissionResult,
    check_permission,
    get_user_permissions,
    can_user_access_page,
)

__all__ = [
    # Users
    "USERS",
    "TOKENS",
    "OAUTH_TOKENS",
    "MockUser",
    "get_user_by_token",
    "get_user_by_id",
    "authenticate",
    # Spaces
    "SPACES",
    "MockSpace",
    "get_space",
    "get_space_api_response",
    "get_all_spaces_for_user",
    # Pages
    "PAGES",
    "MockPage",
    "get_page",
    "get_page_api_response",
    "search_pages",
    "get_page_children",
    # Comments
    "COMMENTS",
    "MockComment",
    "get_comments_for_page",
    # Labels
    "get_labels_for_page",
    # Permissions
    "SPACE_PERMISSIONS",
    "PAGE_RESTRICTIONS",
    "Operation",
    "PermissionResult",
    "check_permission",
    "get_user_permissions",
    "can_user_access_page",
]
