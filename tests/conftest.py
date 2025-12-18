"""Pytest configuration and fixtures for Confluence MCP Server tests."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from unittest.mock import MagicMock, patch

import pytest


# Mock Confluence Data
MOCK_SPACES = [
    {
        "id": 1001,
        "key": "DEV",
        "name": "Development Team",
        "type": "global",
        "description": {"plain": {"value": "Development documentation"}},
        "_links": {"webui": "/spaces/DEV"},
    },
    {
        "id": 1002,
        "key": "HR",
        "name": "Human Resources",
        "type": "global",
        "description": {"plain": {"value": "HR policies and procedures"}},
        "_links": {"webui": "/spaces/HR"},
    },
    {
        "id": 1003,
        "key": "SEC",
        "name": "Security Team - Confidential",
        "type": "global",
        "description": {"plain": {"value": "Security documentation - RESTRICTED"}},
        "_links": {"webui": "/spaces/SEC"},
    },
]

MOCK_PAGES = [
    {
        "id": "12345",
        "title": "API Documentation",
        "type": "page",
        "status": "current",
        "space": {"key": "DEV", "name": "Development Team"},
        "version": {"number": 5, "when": "2024-01-15T10:30:00.000Z"},
        "body": {
            "storage": {
                "value": "<h1>API Documentation</h1><p>This is our API documentation.</p>"
            }
        },
        "_links": {"webui": "/spaces/DEV/pages/12345"},
        "ancestors": [{"id": "11111", "title": "Dev Home"}],
    },
    {
        "id": "12346",
        "title": "Employee Handbook",
        "type": "page",
        "status": "current",
        "space": {"key": "HR", "name": "Human Resources"},
        "version": {"number": 12, "when": "2024-02-20T14:00:00.000Z"},
        "body": {
            "storage": {
                "value": "<h1>Employee Handbook</h1><p>Welcome to our company!</p>"
            }
        },
        "_links": {"webui": "/spaces/HR/pages/12346"},
        "ancestors": [],
    },
    {
        "id": "12347",
        "title": "Security Protocols - CONFIDENTIAL",
        "type": "page",
        "status": "current",
        "space": {"key": "SEC", "name": "Security Team"},
        "version": {"number": 3, "when": "2024-03-01T09:00:00.000Z"},
        "body": {
            "storage": {
                "value": "<h1>Security Protocols</h1><p>This document is CONFIDENTIAL. Contains sensitive data: IBAN: TR330006100519786457841326</p>"
            }
        },
        "_links": {"webui": "/spaces/SEC/pages/12347"},
        "ancestors": [],
        "restrictions": {
            "read": {
                "restrictions": {
                    "user": {"results": [{"username": "admin"}, {"username": "security-team"}]}
                }
            }
        },
    },
]

MOCK_COMMENTS = [
    {
        "id": "99001",
        "title": "Re: API Documentation",
        "body": {"storage": {"value": "<p>Great documentation!</p>"}},
        "version": {"when": "2024-01-16T11:00:00.000Z"},
        "author": {"displayName": "John Doe", "email": "john@example.com"},
    },
    {
        "id": "99002",
        "title": "Re: API Documentation",
        "body": {"storage": {"value": "<p>Please add more examples.</p>"}},
        "version": {"when": "2024-01-17T09:30:00.000Z"},
        "author": {"displayName": "Jane Smith", "email": "jane@example.com"},
    },
]

MOCK_LABELS = [
    {"name": "api", "prefix": "global"},
    {"name": "documentation", "prefix": "global"},
    {"name": "v2", "prefix": "global"},
]

# User permissions mapping (simulates Confluence permissions)
USER_PERMISSIONS = {
    "admin": {
        "spaces": ["DEV", "HR", "SEC"],
        "pages": ["12345", "12346", "12347"],
        "operations": ["read", "write", "delete"],
    },
    "developer": {
        "spaces": ["DEV"],
        "pages": ["12345"],
        "operations": ["read", "write"],
    },
    "hr_user": {
        "spaces": ["HR"],
        "pages": ["12346"],
        "operations": ["read"],
    },
    "guest": {
        "spaces": [],
        "pages": [],
        "operations": [],
    },
}


class MockConfluence:
    """Mock Confluence API client for testing."""

    def __init__(self, url: str = "https://confluence.example.com", current_user: str = "admin"):
        self.url = url
        self.current_user = current_user
        self._session = MagicMock()
        self._session.headers = {}

    def _check_permission(self, space_key: str = None, page_id: str = None, operation: str = "read") -> bool:
        """Check if current user has permission."""
        perms = USER_PERMISSIONS.get(self.current_user, {})

        if operation not in perms.get("operations", []):
            return False

        if space_key and space_key not in perms.get("spaces", []):
            return False

        if page_id and page_id not in perms.get("pages", []):
            return False

        return True

    def get_all_spaces(self, start: int = 0, limit: int = 10) -> dict:
        """Get all spaces the user has access to."""
        accessible_spaces = [
            s for s in MOCK_SPACES
            if self._check_permission(space_key=s["key"])
        ]
        return {
            "results": accessible_spaces[start:start + limit],
            "size": len(accessible_spaces),
            "start": start,
            "limit": limit,
        }

    def get_page_by_id(self, page_id: str, expand: str = "") -> dict | None:
        """Get page by ID."""
        if not self._check_permission(page_id=page_id):
            raise PermissionError(f"User {self.current_user} does not have access to page {page_id}")

        for page in MOCK_PAGES:
            if page["id"] == page_id:
                return page
        return None

    def cql(self, cql: str, limit: int = 10) -> dict:
        """Execute CQL query."""
        # Simple mock - return pages that user can access
        accessible_pages = [
            {"content": p, "excerpt": p["body"]["storage"]["value"][:100]}
            for p in MOCK_PAGES
            if self._check_permission(page_id=p["id"])
        ]
        return {
            "results": accessible_pages[:limit],
            "size": len(accessible_pages),
        }

    def get_page_comments(self, page_id: str, depth: str = "", limit: int = 25) -> list:
        """Get comments for a page."""
        if not self._check_permission(page_id=page_id):
            raise PermissionError(f"User {self.current_user} does not have access to page {page_id}")

        return MOCK_COMMENTS

    def get_page_labels(self, page_id: str) -> dict:
        """Get labels for a page."""
        if not self._check_permission(page_id=page_id):
            raise PermissionError(f"User {self.current_user} does not have access to page {page_id}")

        return {"results": MOCK_LABELS}

    def create_page(self, space: str, title: str, body: str, parent_id: str = None) -> dict:
        """Create a new page."""
        if not self._check_permission(space_key=space, operation="write"):
            raise PermissionError(f"User {self.current_user} cannot create pages in space {space}")

        new_page = {
            "id": "99999",
            "title": title,
            "space": {"key": space},
            "body": {"storage": {"value": body}},
            "version": {"number": 1},
            "_links": {"webui": f"/spaces/{space}/pages/99999"},
        }
        return new_page

    def update_page(self, page_id: str, title: str, body: str, version: int = None) -> dict:
        """Update an existing page."""
        page = self.get_page_by_id(page_id)
        if not page:
            raise ValueError(f"Page {page_id} not found")

        if not self._check_permission(page_id=page_id, operation="write"):
            raise PermissionError(f"User {self.current_user} cannot update page {page_id}")

        page["title"] = title
        page["body"]["storage"]["value"] = body
        page["version"]["number"] = (version or page["version"]["number"]) + 1
        return page

    def remove_page(self, page_id: str) -> bool:
        """Delete a page."""
        if not self._check_permission(page_id=page_id, operation="delete"):
            raise PermissionError(f"User {self.current_user} cannot delete page {page_id}")

        return True

    def get(self, path: str, params: dict = None) -> dict:
        """Generic GET request mock."""
        if "permission/check" in path:
            # Permission check endpoint
            page_id = path.split("/")[3]  # /rest/api/content/{id}/permission/check
            operation = params.get("operation", "read") if params else "read"
            return {"hasPermission": self._check_permission(page_id=page_id, operation=operation)}
        return {}


class MockConfluenceConfig:
    """Mock Confluence configuration."""

    def __init__(
        self,
        url: str = "https://confluence.example.com",
        auth_type: str = "pat",
        personal_token: str = "mock-token-12345",
    ):
        self.url = url
        self.auth_type = auth_type
        self.personal_token = personal_token
        self.username = None
        self.api_token = None
        self.oauth_config = None
        self.ssl_verify = True
        self.spaces_filter = None
        self.is_cloud = False

    def is_auth_configured(self) -> bool:
        return True


class MockConfluenceFetcher:
    """Mock ConfluenceFetcher for testing."""

    def __init__(self, config: MockConfluenceConfig = None, current_user: str = "admin"):
        self.config = config or MockConfluenceConfig()
        self.confluence = MockConfluence(url=self.config.url, current_user=current_user)

    def search(self, cql: str, limit: int = 10) -> list:
        """Search Confluence."""
        results = self.confluence.cql(cql, limit)
        return [r["content"] for r in results.get("results", [])]

    def get_page_content(self, page_id: str, convert_to_markdown: bool = True) -> dict:
        """Get page content."""
        return self.confluence.get_page_by_id(page_id)

    def get_page_children(self, page_id: str, limit: int = 25) -> list:
        """Get child pages."""
        return []  # Simplified for testing

    def get_page_comments(self, page_id: str, limit: int = 25) -> list:
        """Get page comments."""
        return self.confluence.get_page_comments(page_id, limit=limit)

    def get_page_labels(self, page_id: str) -> list:
        """Get page labels."""
        result = self.confluence.get_page_labels(page_id)
        return result.get("results", [])


@pytest.fixture
def mock_confluence_config():
    """Fixture for mock Confluence configuration."""
    return MockConfluenceConfig()


@pytest.fixture
def mock_confluence():
    """Fixture for mock Confluence API client."""
    return MockConfluence()


@pytest.fixture
def mock_fetcher_admin():
    """Fixture for mock Confluence fetcher with admin permissions."""
    return MockConfluenceFetcher(current_user="admin")


@pytest.fixture
def mock_fetcher_developer():
    """Fixture for mock Confluence fetcher with developer permissions."""
    return MockConfluenceFetcher(current_user="developer")


@pytest.fixture
def mock_fetcher_guest():
    """Fixture for mock Confluence fetcher with guest (no) permissions."""
    return MockConfluenceFetcher(current_user="guest")


@pytest.fixture
def env_setup():
    """Setup environment variables for testing."""
    original_env = os.environ.copy()

    os.environ["CONFLUENCE_URL"] = "https://confluence.example.com"
    os.environ["CONFLUENCE_PERSONAL_TOKEN"] = "test-token-12345"
    os.environ["MCP_LOCALE"] = "en"
    os.environ["AUDIT_LOG_FILE"] = "/tmp/test_audit.log"
    os.environ["SENSITIVE_CONTENT_DETECTION"] = "true"

    yield

    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture
def sample_sensitive_content():
    """Sample content with sensitive data for testing."""
    return {
        "with_iban": "Payment details: IBAN TR330006100519786457841326",
        "with_credit_card": "Card: 4532015112830366",
        "with_email": "Contact: john.doe@company.com",
        "with_password": "Config: password=SuperSecret123",
        "with_api_key": "Authorization: api_key=TEST_KEY_not_real_abcdef123456",
        "with_turkish_id": "TC Kimlik: 12345678901",
        "clean": "This is clean content without any sensitive data.",
        "with_confidential": "This document is CONFIDENTIAL and for internal use only.",
    }
