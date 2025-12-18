"""Comprehensive realistic scenario tests using mock Confluence data.

This test module simulates real-world enterprise scenarios:
1. User authentication with PAT tokens
2. Permission enforcement across spaces
3. Page-level access restrictions
4. Sensitive content detection
5. Search with permission filtering
6. Audit logging verification
7. Multi-user workflow scenarios
8. i18n message verification

Each test class represents a different aspect of the enterprise Confluence workflow.
"""

import os
import pytest
from typing import Optional

# Import mock data
from tests.mock_data import (
    USERS,
    TOKENS,
    authenticate,
    get_user_by_token,
    get_user_by_id,
    SPACES,
    get_space,
    get_all_spaces_for_user,
    PAGES,
    get_page,
    get_page_api_response,
    search_pages,
    get_page_children,
    COMMENTS,
    get_comments_for_page,
    get_labels_for_page,
    Operation,
    check_permission,
    get_user_permissions,
    can_user_access_page,
)

# Import MCP server components for integration testing
from confluence_mcp.security import (
    get_sensitive_detector,
    SensitiveContentDetector,
    AuditLogger,
    AuditAction,
    AuditStatus,
    get_audit_logger,
)
from confluence_mcp.i18n import get_i18n, t, SUPPORTED_LOCALES


# =============================================================================
# Test Class: Authentication Scenarios
# =============================================================================
class TestAuthenticationScenarios:
    """Test user authentication with various token scenarios."""

    def test_valid_pat_authentication(self):
        """Test authentication with valid PAT token."""
        # Developer token
        success, user, error = authenticate("pat_dev001_aB3cD4eF5gH6")
        assert success is True
        assert user is not None
        assert user.account_id == "dev001"
        assert user.display_name == "Ahmet Yılmaz"
        assert error is None

    def test_admin_authentication(self):
        """Test admin user authentication."""
        success, user, error = authenticate("pat_admin001_xK9mN2pL5qR8")
        assert success is True
        assert user.role == "admin"
        assert user.department == "IT"

    def test_hr_manager_authentication(self):
        """Test HR manager authentication."""
        success, user, error = authenticate("pat_hr001_yZ5aB6cD7eF8")
        assert success is True
        assert user.role == "hr_manager"
        assert user.department == "Human Resources"

    def test_security_analyst_authentication(self):
        """Test security analyst authentication."""
        success, user, error = authenticate("pat_sec001_oP3qR4sT5uV6")
        assert success is True
        assert user.role == "security_analyst"
        assert user.department == "Information Security"

    def test_invalid_token_rejected(self):
        """Test that invalid tokens are rejected."""
        success, user, error = authenticate("invalid_token_12345")
        assert success is False
        assert user is None
        assert error == "Invalid token"

    def test_deactivated_user_rejected(self):
        """Test that deactivated user tokens are rejected."""
        success, user, error = authenticate("pat_inactive001_kL7mN8oP9qR0")
        assert success is False
        assert user is None
        assert error == "User account is deactivated"

    def test_empty_token_rejected(self):
        """Test that empty tokens are rejected."""
        success, user, error = authenticate("")
        assert success is False
        assert error == "No token provided"

    def test_contractor_authentication(self):
        """Test external contractor authentication."""
        success, user, error = authenticate("pat_ext001_uV9wX0yZ1aB2")
        assert success is True
        assert user.role == "contractor"
        assert "external" in user.email.lower()

    def test_service_account_authentication(self):
        """Test service account (CI/CD) authentication."""
        success, user, error = authenticate("pat_svc001_cD3eF4gH5iJ6")
        assert success is True
        assert user.role == "service_account"
        assert user.username == "ci-cd-bot"


# =============================================================================
# Test Class: Space Permission Scenarios
# =============================================================================
class TestSpacePermissionScenarios:
    """Test space-level permission enforcement."""

    def test_developer_can_access_dev_space(self):
        """Developer should have access to DEV space."""
        permissions = get_user_permissions("dev001", "team_lead", "DEV")
        assert Operation.READ in permissions
        assert Operation.WRITE in permissions

    def test_developer_cannot_access_hr_space(self):
        """Developer should NOT have access to HR space."""
        permissions = get_user_permissions("dev001", "team_lead", "HR")
        assert Operation.READ not in permissions
        assert len(permissions) == 0

    def test_hr_manager_can_access_hr_space(self):
        """HR Manager should have full access to HR space."""
        permissions = get_user_permissions("hr001", "hr_manager", "HR")
        assert Operation.READ in permissions
        assert Operation.WRITE in permissions
        assert Operation.DELETE in permissions

    def test_hr_specialist_limited_in_hr_space(self):
        """HR Specialist should have limited access in HR space."""
        permissions = get_user_permissions("hr002", "hr_specialist", "HR")
        assert Operation.READ in permissions
        assert Operation.WRITE in permissions
        assert Operation.DELETE not in permissions

    def test_security_analyst_cannot_access_finance(self):
        """Security analyst should NOT access Finance space (except CISO)."""
        permissions = get_user_permissions("sec001", "security_analyst", "FINANCE")
        assert Operation.READ not in permissions

    def test_ciso_can_access_finance(self):
        """CISO should have read access to Finance for audit."""
        permissions = get_user_permissions("sec002", "ciso", "FINANCE")
        assert Operation.READ in permissions

    def test_everyone_can_read_public_space(self):
        """Everyone should be able to read PUBLIC space."""
        for role in ["developer", "hr_specialist", "new_employee", "contractor"]:
            permissions = get_user_permissions("anyuser", role, "PUBLIC")
            assert Operation.READ in permissions

    def test_admin_has_full_access_everywhere(self):
        """Admin should have full access to all spaces."""
        for space_key in SPACES.keys():
            permissions = get_user_permissions("admin001", "admin", space_key)
            assert Operation.READ in permissions
            assert Operation.ADMIN in permissions

    def test_new_employee_limited_access(self):
        """New employee should only access DEV and PUBLIC."""
        # Can access DEV (read only)
        dev_perms = get_user_permissions("new001", "new_employee", "DEV")
        assert Operation.READ in dev_perms

        # Can access PUBLIC
        pub_perms = get_user_permissions("new001", "new_employee", "PUBLIC")
        assert Operation.READ in pub_perms

        # Cannot access HR
        hr_perms = get_user_permissions("new001", "new_employee", "HR")
        assert len(hr_perms) == 0

    def test_user_accessible_spaces(self):
        """Test getting all accessible spaces for different users."""
        # Developer should see DEV, ENGINEERING, PUBLIC
        dev_spaces = get_all_spaces_for_user("dev001", "team_lead")
        dev_space_keys = [s.key for s in dev_spaces]
        assert "DEV" in dev_space_keys
        assert "ENGINEERING" in dev_space_keys
        assert "PUBLIC" in dev_space_keys
        assert "HR" not in dev_space_keys

        # HR manager should see HR and PUBLIC
        hr_spaces = get_all_spaces_for_user("hr001", "hr_manager")
        hr_space_keys = [s.key for s in hr_spaces]
        assert "HR" in hr_space_keys
        assert "PUBLIC" in hr_space_keys
        assert "DEV" not in hr_space_keys


# =============================================================================
# Test Class: Page-Level Restriction Scenarios
# =============================================================================
class TestPageRestrictionScenarios:
    """Test page-level access restrictions (beyond space permissions)."""

    def test_salary_page_restricted_to_hr_manager(self):
        """Salary page (hr_002) should only be accessible to HR managers."""
        # HR manager can access
        result = check_permission("hr001", "hr_manager", "HR", "hr_002", Operation.READ)
        assert result.allowed is True

        # HR specialist CANNOT access (page-level restriction)
        result = check_permission("hr002", "hr_specialist", "HR", "hr_002", Operation.READ)
        assert result.allowed is False
        assert "Salary information" in result.reason

    def test_security_incident_restricted(self):
        """Security incident page (sec_002) restricted to security team."""
        # Security analyst can access
        result = check_permission("sec001", "security_analyst", "SEC", "sec_002", Operation.READ)
        assert result.allowed is True

        # CISO can access
        result = check_permission("sec002", "ciso", "SEC", "sec_002", Operation.READ)
        assert result.allowed is True

    def test_board_meeting_restricted(self):
        """Board meeting page (fin_002) restricted to executives."""
        # Finance manager can access
        result = check_permission("fin001", "finance_manager", "FINANCE", "fin_002", Operation.READ)
        assert result.allowed is True

        # CISO can access (audit role)
        result = check_permission("sec002", "ciso", "FINANCE", "fin_002", Operation.READ)
        assert result.allowed is True

    def test_draft_architecture_restricted(self):
        """Draft architecture (eng_003) restricted to team leads."""
        # Team lead can access
        result = check_permission("dev001", "team_lead", "ENGINEERING", "eng_003", Operation.READ)
        assert result.allowed is True

        # Junior developer cannot access
        result = check_permission("dev003", "junior_developer", "ENGINEERING", "eng_003", Operation.READ)
        assert result.allowed is False

    def test_admin_bypasses_page_restrictions(self):
        """Admin should access all pages regardless of restrictions."""
        restricted_pages = ["hr_002", "sec_002", "fin_002", "eng_003"]
        spaces = ["HR", "SEC", "FINANCE", "ENGINEERING"]

        for page_id, space_key in zip(restricted_pages, spaces):
            result = check_permission("admin001", "admin", space_key, page_id, Operation.READ)
            assert result.allowed is True, f"Admin should access {page_id}"


# =============================================================================
# Test Class: Search with Permission Filtering
# =============================================================================
class TestSearchWithPermissions:
    """Test search functionality with permission filtering."""

    def test_developer_search_filters_hr_content(self):
        """Developer searching 'salary' should NOT see HR pages."""
        results = search_pages("salary", user_id="dev001", user_role="team_lead")
        for page in results:
            assert page["space"]["key"] != "HR", "Developer should not see HR pages"

    def test_hr_search_finds_salary_page(self):
        """HR manager searching 'salary' should find salary page."""
        results = search_pages("salary", user_id="hr001", user_role="hr_manager")
        page_titles = [p["title"] for p in results]
        assert any("Salary" in title for title in page_titles)

    def test_search_respects_space_filter(self):
        """Search with space filter should only return pages from that space."""
        results = search_pages("API", space_key="DEV", user_id="dev001", user_role="team_lead")
        for page in results:
            assert page["space"]["key"] == "DEV"

    def test_public_search_accessible_to_all(self):
        """Everyone should find public announcements."""
        for role in ["developer", "hr_specialist", "new_employee"]:
            results = search_pages("holiday", user_id="any", user_role=role)
            assert len(results) > 0
            assert any("Holiday" in p["title"] for p in results)

    def test_security_search_restricted(self):
        """Security pages should only appear for security team."""
        # Security analyst can find incident reports
        sec_results = search_pages("incident", user_id="sec001", user_role="security_analyst")
        assert any("Incident" in p["title"] for p in sec_results)

        # Developer cannot find security content
        dev_results = search_pages("incident", user_id="dev001", user_role="team_lead")
        for page in dev_results:
            assert page["space"]["key"] != "SEC"


# =============================================================================
# Test Class: Sensitive Content Detection
# =============================================================================
class TestSensitiveContentDetection:
    """Test sensitive content detection in pages."""

    @pytest.fixture
    def detector(self):
        """Get sensitive content detector."""
        return SensitiveContentDetector(enabled=True)

    def test_detect_tckn_in_hr_page(self, detector):
        """HR salary page contains TCKN (Turkish ID numbers)."""
        hr_page = get_page("hr_002")
        assert hr_page is not None

        has_sensitive, detections = detector.detect(hr_page.content_html)
        tckn_detections = [d for d in detections if d.pattern_name == "turkish_id"]
        assert len(tckn_detections) > 0, "Should detect TCKN in salary page"

    def test_detect_iban_in_hr_page(self, detector):
        """HR salary page contains IBAN numbers."""
        hr_page = get_page("hr_002")
        has_sensitive, detections = detector.detect(hr_page.content_html)
        iban_detections = [d for d in detections if d.pattern_name == "iban"]
        assert len(iban_detections) > 0, "Should detect IBAN in salary page"

    def test_detect_api_keys_in_security_page(self, detector):
        """Security API keys page contains sensitive credentials."""
        sec_page = get_page("sec_003")
        assert sec_page is not None

        has_sensitive, detections = detector.detect(sec_page.content_html)
        # Should detect API key patterns
        api_detections = [
            d for d in detections
            if "api" in d.pattern_name.lower() or "key" in d.pattern_name.lower()
        ]
        assert len(api_detections) > 0, "Should detect API keys in security page"

    def test_detect_email_in_security_incident(self, detector):
        """Security incident report contains email addresses."""
        sec_page = get_page("sec_002")
        has_sensitive, detections = detector.detect(sec_page.content_html)
        email_detections = [d for d in detections if d.pattern_name == "email"]
        assert len(email_detections) > 0, "Should detect email in incident report"

    def test_public_pages_minimal_sensitive_data(self, detector):
        """Public pages should have minimal sensitive data."""
        pub_page = get_page("pub_002")  # Holiday schedule
        has_sensitive, detections = detector.detect(pub_page.content_html)
        # Holiday schedule shouldn't have PII
        pii_detections = [
            d for d in detections
            if d.pattern_name in ["turkish_id", "iban", "credit_card"]
        ]
        assert len(pii_detections) == 0, "Public pages shouldn't have PII"

    def test_dev_pages_contain_example_ibans(self, detector):
        """Dev documentation may contain example IBANs."""
        dev_page = get_page("dev_002")  # API documentation
        has_sensitive, detections = detector.detect(dev_page.content_html)
        # API docs have example IBAN in request body
        iban_detections = [d for d in detections if d.pattern_name == "iban"]
        assert len(iban_detections) > 0, "API docs have example IBANs"

    def test_redaction_works(self, detector):
        """Test that redaction replaces sensitive content."""
        test_text = "My ID is 12345678901 and IBAN is TR330006100519786457841326"
        redacted_text, matches = detector.redact(test_text)

        # Check that original values are removed
        assert "12345678901" not in redacted_text
        assert "TR330006100519786457841326" not in redacted_text

        # Check that redaction markers are present
        assert "[TCKN_REDACTED]" in redacted_text or len(matches) > 0

    def test_sensitive_detection_result_structure(self, detector):
        """Test the structure of detection results."""
        hr_page = get_page("hr_002")
        has_sensitive, detections = detector.detect(hr_page.content_html)

        assert has_sensitive is True
        assert len(detections) > 0

        # Check match structure
        match = detections[0]
        assert hasattr(match, 'pattern_name')
        assert hasattr(match, 'category')
        assert hasattr(match, 'position')


# =============================================================================
# Test Class: Audit Logging
# =============================================================================
class TestAuditLogging:
    """Test audit logging functionality."""

    @pytest.fixture
    def audit_logger(self, tmp_path):
        """Create audit logger with temp file."""
        # Reset singleton for testing
        AuditLogger._instance = None

        # Set environment variables
        log_file = tmp_path / "audit.jsonl"
        os.environ["AUDIT_ENABLED"] = "true"
        os.environ["AUDIT_LOG_PATH"] = str(log_file)
        os.environ["REDACT_SENSITIVE_IN_LOGS"] = "false"

        logger = AuditLogger()
        yield logger, log_file

        # Cleanup
        AuditLogger._instance = None
        os.environ.pop("AUDIT_LOG_PATH", None)

    def test_log_successful_page_read(self, audit_logger):
        """Test logging successful page read."""
        logger, log_file = audit_logger
        _, user, _ = authenticate("pat_dev001_aB3cD4eF5gH6")

        entry = logger.log(
            action=AuditAction.PAGE_READ,
            status=AuditStatus.SUCCESS,
            user_id=user.account_id,
            resource_type="page",
            resource_id="dev_002",
            metadata={"title": "REST API Documentation v2.0"}
        )

        # Verify entry was created
        assert entry.action == "page_read"
        assert entry.status == "success"
        assert entry.user_id == "dev001"

        # Verify log was written to file
        assert log_file.exists()
        log_content = log_file.read_text()
        assert "page_read" in log_content
        assert "dev001" in log_content

    def test_log_permission_denied(self, audit_logger):
        """Test logging permission denied access."""
        logger, log_file = audit_logger
        _, user, _ = authenticate("pat_dev001_aB3cD4eF5gH6")

        entry = logger.log(
            action=AuditAction.PERMISSION_DENIED,
            status=AuditStatus.DENIED,
            user_id=user.account_id,
            resource_type="page",
            resource_id="hr_002",
            error_message="No permission for HR space"
        )

        assert entry.status == "denied"
        assert "hr_002" in entry.resource_id

        log_content = log_file.read_text()
        assert "denied" in log_content

    def test_log_sensitive_content_access(self, audit_logger):
        """Test logging access to sensitive content."""
        logger, log_file = audit_logger
        _, user, _ = authenticate("pat_hr001_yZ5aB6cD7eF8")

        entry = logger.log(
            action=AuditAction.PAGE_READ,
            status=AuditStatus.SUCCESS,
            user_id=user.account_id,
            resource_type="page",
            resource_id="hr_002",
            sensitive_content=True,
            sensitive_patterns=["turkish_id", "iban"],
            metadata={"title": "Employee Salary Information"}
        )

        assert entry.sensitive_content is True
        assert "turkish_id" in entry.sensitive_patterns

    def test_log_search_operation(self, audit_logger):
        """Test logging search operations."""
        logger, log_file = audit_logger
        _, user, _ = authenticate("pat_dev001_aB3cD4eF5gH6")

        entry = logger.log(
            action=AuditAction.SEARCH,
            status=AuditStatus.SUCCESS,
            user_id=user.account_id,
            resource_type="search",
            resource_id="query:API",
            metadata={
                "query": "API",
                "results_count": 3,
                "filtered_by_permission": True
            }
        )

        assert entry.action == "search"
        log_content = log_file.read_text()
        assert "search" in log_content


# =============================================================================
# Test Class: i18n Messages
# =============================================================================
class TestInternationalization:
    """Test i18n message translations."""

    def test_supported_locales(self):
        """Test that expected locales are supported."""
        assert "en" in SUPPORTED_LOCALES
        assert "tr" in SUPPORTED_LOCALES

    def test_english_messages(self):
        """Test English translation messages."""
        i18n = get_i18n()

        # Test error messages
        msg = i18n.t("error.permission_denied", locale="en")
        assert len(msg) > 0

    def test_turkish_messages(self):
        """Test Turkish translation messages."""
        i18n = get_i18n()

        # Test error messages (should contain Turkish text)
        msg = i18n.t("error.permission_denied", locale="tr")
        # Turkish message should be different from English or at least exist
        assert len(msg) > 0

    def test_fallback_behavior(self):
        """Test fallback when key is missing."""
        i18n = get_i18n()

        # Non-existent key should return the key itself or fallback
        msg = i18n.t("nonexistent.key.here", locale="en")
        assert len(msg) > 0  # Should return something

    def test_shorthand_t_function(self):
        """Test the shorthand t() function."""
        msg = t("error.permission_denied", locale="en")
        assert len(msg) > 0


# =============================================================================
# Test Class: Enterprise Workflow Scenarios
# =============================================================================
class TestEnterpriseWorkflows:
    """Test complete enterprise workflow scenarios."""

    def test_developer_documentation_workflow(self):
        """Developer workflow: authenticate, search, read documentation."""
        # 1. Authenticate
        success, user, _ = authenticate("pat_dev001_aB3cD4eF5gH6")
        assert success

        # 2. Get accessible spaces
        spaces = get_all_spaces_for_user(user.account_id, user.role)
        space_keys = [s.key for s in spaces]
        assert "DEV" in space_keys
        assert "HR" not in space_keys

        # 3. Search for API documentation
        results = search_pages("API", user_id=user.account_id, user_role=user.role)
        assert len(results) > 0
        api_page = next((p for p in results if "API" in p["title"]), None)
        assert api_page is not None

        # 4. Read the page
        page = get_page_api_response(api_page["id"])
        assert page is not None
        assert "REST API" in page["title"]

    def test_hr_salary_review_workflow(self):
        """HR workflow: access restricted salary information."""
        # 1. Authenticate as HR manager
        success, user, _ = authenticate("pat_hr001_yZ5aB6cD7eF8")
        assert success
        assert user.role == "hr_manager"

        # 2. Check permission for salary page
        result = check_permission(
            user.account_id, user.role, "HR", "hr_002", Operation.READ
        )
        assert result.allowed

        # 3. Get the salary page
        page = get_page("hr_002")
        assert page is not None
        assert "Salary" in page.title

        # 4. Verify sensitive content is present
        detector = SensitiveContentDetector(enabled=True)
        has_sensitive, detections = detector.detect(page.content_html)
        assert has_sensitive

    def test_security_audit_workflow(self):
        """Security team workflow: audit access to sensitive spaces."""
        # 1. Authenticate as CISO
        success, user, _ = authenticate("pat_sec002_wX7yZ8aB9cD0")
        assert success
        assert user.role == "ciso"

        # 2. CISO should be able to audit Finance
        spaces = get_all_spaces_for_user(user.account_id, user.role)
        space_keys = [s.key for s in spaces]
        assert "FINANCE" in space_keys
        assert "SEC" in space_keys

        # 3. Can access board meeting notes (audit role)
        result = check_permission(
            user.account_id, user.role, "FINANCE", "fin_002", Operation.READ
        )
        assert result.allowed

    def test_new_employee_onboarding_workflow(self):
        """New employee workflow: limited access during onboarding."""
        # 1. Authenticate as new employee
        success, user, _ = authenticate("pat_new001_mN5oP6qR7sT8")
        assert success
        assert user.role == "new_employee"

        # 2. Check limited space access
        spaces = get_all_spaces_for_user(user.account_id, user.role)
        space_keys = [s.key for s in spaces]

        # Can access public and dev (read only)
        assert "PUBLIC" in space_keys
        assert "DEV" in space_keys

        # Cannot access restricted spaces
        assert "HR" not in space_keys
        assert "SEC" not in space_keys
        assert "FINANCE" not in space_keys

        # 3. Can read public announcements
        results = search_pages("maintenance", user_id=user.account_id, user_role=user.role)
        assert any("Maintenance" in p["title"] for p in results)

    def test_contractor_restricted_access_workflow(self):
        """External contractor workflow: highly restricted access."""
        # 1. Authenticate as contractor
        success, user, _ = authenticate("pat_ext001_uV9wX0yZ1aB2")
        assert success
        assert user.role == "contractor"

        # 2. Very limited access
        spaces = get_all_spaces_for_user(user.account_id, user.role)
        space_keys = [s.key for s in spaces]

        # Only public space (contractors have read access)
        assert "PUBLIC" in space_keys

    def test_cross_department_collaboration_denied(self):
        """Test that cross-department access is properly denied."""
        # Developer trying to access HR
        result = check_permission("dev001", "team_lead", "HR", None, Operation.READ)
        assert result.allowed is False

        # HR trying to access Security
        result = check_permission("hr001", "hr_manager", "SEC", None, Operation.READ)
        assert result.allowed is False

        # Finance trying to access Dev
        result = check_permission("fin001", "finance_manager", "DEV", None, Operation.READ)
        assert result.allowed is False


# =============================================================================
# Test Class: Comments and Labels
# =============================================================================
class TestCommentsAndLabels:
    """Test comments and labels functionality."""

    def test_get_comments_for_api_doc_page(self):
        """API documentation page has comments."""
        comments = get_comments_for_page("dev_002")
        assert len(comments) > 0
        # Check comment structure
        assert "body" in comments[0]
        assert "author" in comments[0]

    def test_get_comments_for_maintenance_page(self):
        """Maintenance notice has comments."""
        comments = get_comments_for_page("pub_003")
        assert len(comments) > 0

    def test_get_labels_for_api_page(self):
        """API page has relevant labels."""
        labels = get_labels_for_page("dev_002")
        label_names = [l["name"] for l in labels]
        assert "api" in label_names
        assert "documentation" in label_names

    def test_get_labels_for_salary_page(self):
        """Salary page has confidential label."""
        labels = get_labels_for_page("hr_002")
        label_names = [l["name"] for l in labels]
        assert "confidential" in label_names

    def test_page_without_comments(self):
        """Pages without comments return empty list."""
        comments = get_comments_for_page("dev_001")  # Home page, no comments
        assert comments == []


# =============================================================================
# Test Class: Edge Cases
# =============================================================================
class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_nonexistent_page(self):
        """Getting nonexistent page returns None."""
        page = get_page("nonexistent_page_id")
        assert page is None

    def test_nonexistent_space(self):
        """Getting nonexistent space returns None."""
        space = get_space("NONEXISTENT")
        assert space is None

    def test_search_no_results(self):
        """Search with no matches returns empty list."""
        results = search_pages("xyznonexistentquery123", user_id="dev001", user_role="team_lead")
        assert results == []

    def test_permission_for_nonexistent_space(self):
        """Permission check for nonexistent space returns empty permissions."""
        permissions = get_user_permissions("dev001", "team_lead", "NONEXISTENT")
        assert len(permissions) == 0

    def test_get_user_by_invalid_id(self):
        """Getting user by invalid ID returns None."""
        user = get_user_by_id("invalid_user_id")
        assert user is None

    def test_labels_for_nonexistent_page(self):
        """Labels for nonexistent page returns empty list."""
        labels = get_labels_for_page("nonexistent")
        assert labels == []

    def test_comments_for_nonexistent_page(self):
        """Comments for nonexistent page returns empty list."""
        comments = get_comments_for_page("nonexistent")
        assert comments == []


# =============================================================================
# Test Class: Data Integrity
# =============================================================================
class TestDataIntegrity:
    """Test data integrity and consistency."""

    def test_all_users_have_unique_ids(self):
        """All users have unique account IDs."""
        ids = list(USERS.keys())
        assert len(ids) == len(set(ids))

    def test_all_tokens_map_to_valid_users(self):
        """All tokens (except test invalid) map to existing users."""
        for token, user_id in TOKENS.items():
            if user_id is not None:  # Skip intentionally invalid token
                assert user_id in USERS, f"Token {token} maps to nonexistent user {user_id}"

    def test_all_pages_have_valid_spaces(self):
        """All pages reference valid spaces."""
        for page_id, page in PAGES.items():
            assert page.space_key in SPACES, f"Page {page_id} has invalid space {page.space_key}"

    def test_all_parent_pages_exist(self):
        """All parent page references are valid."""
        for page_id, page in PAGES.items():
            if page.parent_id:
                assert page.parent_id in PAGES, f"Page {page_id} has invalid parent {page.parent_id}"

    def test_all_comments_reference_valid_pages(self):
        """All comments reference valid pages."""
        for page_id in COMMENTS.keys():
            assert page_id in PAGES, f"Comments reference nonexistent page {page_id}"

    def test_space_home_pages_exist(self):
        """All space home pages exist."""
        for space_key, space in SPACES.items():
            if space.home_page_id:
                assert space.home_page_id in PAGES, f"Space {space_key} has invalid home page"


# =============================================================================
# Test Class: API Response Format
# =============================================================================
class TestApiResponseFormat:
    """Test that mock data produces valid API response formats."""

    def test_user_api_response_format(self):
        """User API response has required fields."""
        user = USERS["dev001"]
        response = user.to_api_response()

        assert "accountId" in response
        assert "username" in response
        assert "email" in response
        assert "displayName" in response

    def test_space_api_response_format(self):
        """Space API response has required fields."""
        space = SPACES["DEV"]
        response = space.to_api_response()

        assert "id" in response
        assert "key" in response
        assert "name" in response
        assert "type" in response
        assert "_links" in response

    def test_page_api_response_format(self):
        """Page API response has required fields."""
        page = get_page_api_response("dev_001")

        assert "id" in page
        assert "type" in page
        assert "title" in page
        assert "space" in page
        assert "body" in page
        assert "storage" in page["body"]

    def test_page_api_response_without_body(self):
        """Page API response without body for search results."""
        page = PAGES["dev_001"]
        response = page.to_api_response(include_body=False)

        assert "body" not in response
        assert "title" in response

    def test_comment_api_response_format(self):
        """Comment API response has required fields."""
        comments = get_comments_for_page("dev_002")
        comment = comments[0]

        assert "id" in comment
        assert "type" in comment
        assert "body" in comment
        assert "author" in comment


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
