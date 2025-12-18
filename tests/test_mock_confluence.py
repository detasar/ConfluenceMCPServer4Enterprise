"""Tests for mock Confluence integration."""

from __future__ import annotations

import pytest

from tests.conftest import (
    MOCK_COMMENTS,
    MOCK_LABELS,
    MOCK_PAGES,
    MOCK_SPACES,
    USER_PERMISSIONS,
    MockConfluence,
    MockConfluenceConfig,
    MockConfluenceFetcher,
)


class TestMockConfluence:
    """Tests for MockConfluence API client."""

    def test_admin_can_access_all_spaces(self):
        """Test admin user can access all spaces."""
        confluence = MockConfluence(current_user="admin")
        spaces = confluence.get_all_spaces()

        assert len(spaces["results"]) == len(MOCK_SPACES)

    def test_developer_can_only_access_dev_space(self):
        """Test developer can only access DEV space."""
        confluence = MockConfluence(current_user="developer")
        spaces = confluence.get_all_spaces()

        assert len(spaces["results"]) == 1
        assert spaces["results"][0]["key"] == "DEV"

    def test_guest_cannot_access_any_space(self):
        """Test guest user cannot access any space."""
        confluence = MockConfluence(current_user="guest")
        spaces = confluence.get_all_spaces()

        assert len(spaces["results"]) == 0

    def test_admin_can_read_all_pages(self):
        """Test admin can read all pages."""
        confluence = MockConfluence(current_user="admin")

        for page in MOCK_PAGES:
            result = confluence.get_page_by_id(page["id"])
            assert result is not None
            assert result["id"] == page["id"]

    def test_developer_can_read_dev_page(self):
        """Test developer can read DEV page."""
        confluence = MockConfluence(current_user="developer")

        # Developer can read page 12345 (DEV space)
        result = confluence.get_page_by_id("12345")
        assert result is not None
        assert result["title"] == "API Documentation"

    def test_developer_cannot_read_hr_page(self):
        """Test developer cannot read HR page."""
        confluence = MockConfluence(current_user="developer")

        with pytest.raises(PermissionError):
            confluence.get_page_by_id("12346")  # HR page

    def test_developer_cannot_read_security_page(self):
        """Test developer cannot read security page."""
        confluence = MockConfluence(current_user="developer")

        with pytest.raises(PermissionError):
            confluence.get_page_by_id("12347")  # Security page

    def test_guest_cannot_read_any_page(self):
        """Test guest cannot read any page."""
        confluence = MockConfluence(current_user="guest")

        for page in MOCK_PAGES:
            with pytest.raises(PermissionError):
                confluence.get_page_by_id(page["id"])

    def test_search_respects_permissions(self):
        """Test search results respect user permissions."""
        # Admin sees all
        admin_confluence = MockConfluence(current_user="admin")
        admin_results = admin_confluence.cql("type=page")
        assert len(admin_results["results"]) == len(MOCK_PAGES)

        # Developer sees only DEV
        dev_confluence = MockConfluence(current_user="developer")
        dev_results = dev_confluence.cql("type=page")
        assert len(dev_results["results"]) == 1

        # Guest sees nothing
        guest_confluence = MockConfluence(current_user="guest")
        guest_results = guest_confluence.cql("type=page")
        assert len(guest_results["results"]) == 0

    def test_admin_can_create_page(self):
        """Test admin can create page."""
        confluence = MockConfluence(current_user="admin")

        result = confluence.create_page(
            space="DEV",
            title="New Page",
            body="<p>Content</p>",
        )

        assert result is not None
        assert result["title"] == "New Page"

    def test_developer_can_create_page_in_dev(self):
        """Test developer can create page in DEV space."""
        confluence = MockConfluence(current_user="developer")

        result = confluence.create_page(
            space="DEV",
            title="New Dev Page",
            body="<p>Developer content</p>",
        )

        assert result is not None

    def test_developer_cannot_create_page_in_hr(self):
        """Test developer cannot create page in HR space."""
        confluence = MockConfluence(current_user="developer")

        with pytest.raises(PermissionError):
            confluence.create_page(
                space="HR",
                title="Unauthorized Page",
                body="<p>Should fail</p>",
            )

    def test_admin_can_delete_page(self):
        """Test admin can delete page."""
        confluence = MockConfluence(current_user="admin")

        result = confluence.remove_page("12345")
        assert result is True

    def test_developer_cannot_delete_page(self):
        """Test developer cannot delete page (no delete permission)."""
        confluence = MockConfluence(current_user="developer")

        with pytest.raises(PermissionError):
            confluence.remove_page("12345")

    def test_get_comments_respects_permissions(self):
        """Test getting comments respects page permissions."""
        # Admin can get comments
        admin_confluence = MockConfluence(current_user="admin")
        comments = admin_confluence.get_page_comments("12345")
        assert len(comments) == len(MOCK_COMMENTS)

        # Guest cannot get comments
        guest_confluence = MockConfluence(current_user="guest")
        with pytest.raises(PermissionError):
            guest_confluence.get_page_comments("12345")

    def test_get_labels_respects_permissions(self):
        """Test getting labels respects page permissions."""
        # Admin can get labels
        admin_confluence = MockConfluence(current_user="admin")
        labels = admin_confluence.get_page_labels("12345")
        assert len(labels["results"]) == len(MOCK_LABELS)

        # Guest cannot get labels
        guest_confluence = MockConfluence(current_user="guest")
        with pytest.raises(PermissionError):
            guest_confluence.get_page_labels("12345")


class TestMockConfluenceFetcher:
    """Tests for MockConfluenceFetcher."""

    def test_fetcher_search(self, mock_fetcher_admin):
        """Test fetcher search with admin."""
        results = mock_fetcher_admin.search("type=page")
        assert len(results) == len(MOCK_PAGES)

    def test_fetcher_get_page(self, mock_fetcher_admin):
        """Test fetcher get page with admin."""
        page = mock_fetcher_admin.get_page_content("12345")
        assert page is not None
        assert page["title"] == "API Documentation"

    def test_fetcher_permission_denied(self, mock_fetcher_guest):
        """Test fetcher raises error for unauthorized access."""
        with pytest.raises(PermissionError):
            mock_fetcher_guest.get_page_content("12345")


class TestMockConfluenceConfig:
    """Tests for MockConfluenceConfig."""

    def test_config_defaults(self):
        """Test config default values."""
        config = MockConfluenceConfig()

        assert config.url == "https://confluence.example.com"
        assert config.auth_type == "pat"
        assert config.personal_token is not None
        assert config.is_auth_configured() is True

    def test_config_custom_values(self):
        """Test config with custom values."""
        config = MockConfluenceConfig(
            url="https://custom.example.com",
            auth_type="basic",
            personal_token=None,
        )

        assert config.url == "https://custom.example.com"
        assert config.auth_type == "basic"


class TestPermissionMatrix:
    """Tests to verify permission matrix is correct."""

    def test_admin_has_all_permissions(self):
        """Verify admin permission configuration."""
        perms = USER_PERMISSIONS["admin"]

        assert "DEV" in perms["spaces"]
        assert "HR" in perms["spaces"]
        assert "SEC" in perms["spaces"]
        assert "read" in perms["operations"]
        assert "write" in perms["operations"]
        assert "delete" in perms["operations"]

    def test_developer_has_limited_permissions(self):
        """Verify developer permission configuration."""
        perms = USER_PERMISSIONS["developer"]

        assert perms["spaces"] == ["DEV"]
        assert "read" in perms["operations"]
        assert "write" in perms["operations"]
        assert "delete" not in perms["operations"]

    def test_hr_user_has_read_only(self):
        """Verify HR user permission configuration."""
        perms = USER_PERMISSIONS["hr_user"]

        assert perms["spaces"] == ["HR"]
        assert perms["operations"] == ["read"]

    def test_guest_has_no_permissions(self):
        """Verify guest has no permissions."""
        perms = USER_PERMISSIONS["guest"]

        assert perms["spaces"] == []
        assert perms["pages"] == []
        assert perms["operations"] == []
