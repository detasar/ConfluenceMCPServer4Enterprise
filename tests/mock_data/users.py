"""Mock user data simulating enterprise Confluence users.

Simulates a bank's Confluence instance with various user roles:
- System administrators
- Department heads
- Regular employees
- External contractors
- Service accounts
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class MockUser:
    """Represents a Confluence user."""

    account_id: str
    username: str
    email: str
    display_name: str
    department: str
    role: str
    is_active: bool = True
    created_at: str = "2023-01-15T09:00:00.000Z"
    last_login: str = "2024-12-18T08:30:00.000Z"

    def to_api_response(self) -> dict:
        """Convert to Confluence API response format."""
        return {
            "accountId": self.account_id,
            "username": self.username,
            "email": self.email,
            "displayName": self.display_name,
            "department": self.department,
            "type": "known",
            "profilePicture": {
                "path": f"/wiki/aa-avatar/{self.account_id}",
            },
        }


# ============================================================================
# USER DEFINITIONS - Realistic enterprise users
# ============================================================================

USERS = {
    # System Administrator - Full access
    "admin001": MockUser(
        account_id="admin001",
        username="admin",
        email="admin@bankacme.com",
        display_name="System Administrator",
        department="IT",
        role="admin",
    ),

    # IT Department - Development Team Lead
    "dev001": MockUser(
        account_id="dev001",
        username="ahmet.yilmaz",
        email="ahmet.yilmaz@bankacme.com",
        display_name="Ahmet Yılmaz",
        department="IT - Development",
        role="team_lead",
    ),

    # IT Department - Senior Developer
    "dev002": MockUser(
        account_id="dev002",
        username="elif.kaya",
        email="elif.kaya@bankacme.com",
        display_name="Elif Kaya",
        department="IT - Development",
        role="developer",
    ),

    # IT Department - Junior Developer
    "dev003": MockUser(
        account_id="dev003",
        username="can.demir",
        email="can.demir@bankacme.com",
        display_name="Can Demir",
        department="IT - Development",
        role="junior_developer",
    ),

    # HR Department - HR Manager
    "hr001": MockUser(
        account_id="hr001",
        username="ayse.ozturk",
        email="ayse.ozturk@bankacme.com",
        display_name="Ayşe Öztürk",
        department="Human Resources",
        role="hr_manager",
    ),

    # HR Department - HR Specialist
    "hr002": MockUser(
        account_id="hr002",
        username="mehmet.celik",
        email="mehmet.celik@bankacme.com",
        display_name="Mehmet Çelik",
        department="Human Resources",
        role="hr_specialist",
    ),

    # Security Team - Security Analyst
    "sec001": MockUser(
        account_id="sec001",
        username="zeynep.arslan",
        email="zeynep.arslan@bankacme.com",
        display_name="Zeynep Arslan",
        department="Information Security",
        role="security_analyst",
    ),

    # Security Team - CISO
    "sec002": MockUser(
        account_id="sec002",
        username="ali.security",
        email="ali.guvenlik@bankacme.com",
        display_name="Ali Güvenlik",
        department="Information Security",
        role="ciso",
    ),

    # Finance Department - Finance Manager
    "fin001": MockUser(
        account_id="fin001",
        username="fatma.mali",
        email="fatma.mali@bankacme.com",
        display_name="Fatma Mali",
        department="Finance",
        role="finance_manager",
    ),

    # New Employee - Recently joined, limited access
    "new001": MockUser(
        account_id="new001",
        username="yeni.calisan",
        email="yeni.calisan@bankacme.com",
        display_name="Yeni Çalışan",
        department="IT - Development",
        role="new_employee",
        created_at="2024-12-01T09:00:00.000Z",
    ),

    # External Contractor - Very limited access
    "ext001": MockUser(
        account_id="ext001",
        username="external.dev",
        email="contractor@external-company.com",
        display_name="External Developer",
        department="External",
        role="contractor",
    ),

    # Service Account - For automated systems
    "svc001": MockUser(
        account_id="svc001",
        username="ci-cd-bot",
        email="cicd@bankacme.com",
        display_name="CI/CD Bot",
        department="IT - Automation",
        role="service_account",
    ),

    # Deactivated User - Should not have access
    "inactive001": MockUser(
        account_id="inactive001",
        username="eski.calisan",
        email="eski.calisan@bankacme.com",
        display_name="Eski Çalışan",
        department="IT",
        role="former_employee",
        is_active=False,
    ),
}


# ============================================================================
# TOKEN DEFINITIONS - Personal Access Tokens for each user
# ============================================================================

TOKENS = {
    # Format: "pat_<user_id>_<random>" -> user_id
    "pat_admin001_xK9mN2pL5qR8": "admin001",
    "pat_dev001_aB3cD4eF5gH6": "dev001",
    "pat_dev002_iJ7kL8mN9oP0": "dev002",
    "pat_dev003_qR1sT2uV3wX4": "dev003",
    "pat_hr001_yZ5aB6cD7eF8": "hr001",
    "pat_hr002_gH9iJ0kL1mN2": "hr002",
    "pat_sec001_oP3qR4sT5uV6": "sec001",
    "pat_sec002_wX7yZ8aB9cD0": "sec002",
    "pat_fin001_eF1gH2iJ3kL4": "fin001",
    "pat_new001_mN5oP6qR7sT8": "new001",
    "pat_ext001_uV9wX0yZ1aB2": "ext001",
    "pat_svc001_cD3eF4gH5iJ6": "svc001",
    # Invalid/expired token for testing
    "pat_inactive001_kL7mN8oP9qR0": "inactive001",
    # Fake token that doesn't exist
    "pat_fake_token_12345678": None,
}

# OAuth tokens (for testing OAuth flow)
OAUTH_TOKENS = {
    "oauth_eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.admin": "admin001",
    "oauth_eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.dev001": "dev001",
}


def get_user_by_token(token: str) -> Optional[MockUser]:
    """Get user by their Personal Access Token.

    Args:
        token: The PAT token string

    Returns:
        MockUser if valid token, None otherwise
    """
    # Check PAT tokens
    user_id = TOKENS.get(token)
    if not user_id:
        # Check OAuth tokens
        user_id = OAUTH_TOKENS.get(token)

    if not user_id:
        return None

    user = USERS.get(user_id)
    if user and user.is_active:
        return user

    return None


def authenticate(token: str) -> tuple[bool, Optional[MockUser], Optional[str]]:
    """Authenticate a token and return the user.

    Args:
        token: The authentication token

    Returns:
        Tuple of (success, user, error_message)
    """
    if not token:
        return False, None, "No token provided"

    user_id = TOKENS.get(token) or OAUTH_TOKENS.get(token)

    if not user_id:
        return False, None, "Invalid token"

    user = USERS.get(user_id)

    if not user:
        return False, None, "User not found"

    if not user.is_active:
        return False, None, "User account is deactivated"

    return True, user, None


def get_user_by_id(user_id: str) -> Optional[MockUser]:
    """Get user by account ID."""
    return USERS.get(user_id)
