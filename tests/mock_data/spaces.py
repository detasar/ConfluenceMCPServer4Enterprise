"""Mock Confluence spaces simulating enterprise structure.

Spaces represent different departments and functions:
- DEV: Development team documentation
- ENGINEERING: Technical architecture
- HR: Human resources (restricted)
- SEC: Security team (highly restricted)
- FINANCE: Financial documents (restricted)
- PUBLIC: Company-wide announcements
"""

from dataclasses import dataclass
from typing import Optional
from .permissions import get_user_permissions, Operation


@dataclass
class MockSpace:
    """Represents a Confluence space."""

    key: str
    name: str
    description: str
    space_type: str = "global"
    status: str = "current"
    home_page_id: Optional[str] = None

    def to_api_response(self) -> dict:
        """Convert to Confluence API response format."""
        return {
            "id": hash(self.key) % 100000,
            "key": self.key,
            "name": self.name,
            "type": self.space_type,
            "status": self.status,
            "description": {
                "plain": {"value": self.description},
            },
            "_links": {
                "webui": f"/spaces/{self.key}",
                "self": f"/rest/api/space/{self.key}",
            },
            "homepage": {
                "id": self.home_page_id,
            } if self.home_page_id else None,
        }


# ============================================================================
# SPACE DEFINITIONS
# ============================================================================

SPACES = {
    "DEV": MockSpace(
        key="DEV",
        name="Development Team",
        description="Software development documentation, APIs, and guides",
        home_page_id="dev_001",
    ),
    "ENGINEERING": MockSpace(
        key="ENGINEERING",
        name="Engineering & Architecture",
        description="System architecture, technical designs, and infrastructure docs",
        home_page_id="eng_001",
    ),
    "HR": MockSpace(
        key="HR",
        name="Human Resources",
        description="Employee policies, procedures, and HR documents - RESTRICTED",
        home_page_id="hr_001",
    ),
    "SEC": MockSpace(
        key="SEC",
        name="Information Security",
        description="Security policies, incident reports, and audit logs - HIGHLY RESTRICTED",
        home_page_id="sec_001",
    ),
    "FINANCE": MockSpace(
        key="FINANCE",
        name="Finance Department",
        description="Financial reports, budgets, and board documents - RESTRICTED",
        home_page_id="fin_001",
    ),
    "PUBLIC": MockSpace(
        key="PUBLIC",
        name="Company Announcements",
        description="Company-wide announcements, events, and public information",
        home_page_id="pub_001",
    ),
}


def get_space(space_key: str) -> Optional[MockSpace]:
    """Get a space by key.

    Args:
        space_key: The space key

    Returns:
        MockSpace if found, None otherwise
    """
    return SPACES.get(space_key)


def get_all_spaces_for_user(user_id: str, user_role: str) -> list[MockSpace]:
    """Get all spaces a user has access to.

    Args:
        user_id: User account ID
        user_role: User's role

    Returns:
        List of accessible spaces
    """
    accessible = []

    for space_key, space in SPACES.items():
        permissions = get_user_permissions(user_id, user_role, space_key)
        if Operation.READ in permissions:
            accessible.append(space)

    return accessible


def get_space_api_response(space_key: str) -> Optional[dict]:
    """Get space in API response format."""
    space = get_space(space_key)
    return space.to_api_response() if space else None
