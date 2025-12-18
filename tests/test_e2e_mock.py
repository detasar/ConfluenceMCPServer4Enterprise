"""End-to-end test with mock Confluence server."""

import asyncio
import json
import os
from unittest.mock import MagicMock, patch, AsyncMock

# Mock data
MOCK_PAGES = {
    "12345": {
        "id": "12345",
        "title": "API Documentation",
        "type": "page",
        "status": "current",
        "space": {"key": "DEV", "name": "Development Team"},
        "version": {"number": 5, "when": "2024-01-15T10:30:00.000Z"},
        "body": {
            "storage": {
                "value": "<h1>API Documentation</h1><p>This is our REST API documentation.</p><p>Version: 2.0</p>"
            }
        },
        "_links": {"webui": "/spaces/DEV/pages/12345"},
        "ancestors": [{"id": "11111", "title": "Dev Home"}],
    },
    "12346": {
        "id": "12346",
        "title": "Employee Handbook - CONFIDENTIAL",
        "type": "page",
        "status": "current",
        "space": {"key": "HR", "name": "Human Resources"},
        "version": {"number": 12, "when": "2024-02-20T14:00:00.000Z"},
        "body": {
            "storage": {
                "value": "<h1>Employee Handbook</h1><p>Contact: hr@company.com</p><p>IBAN: TR330006100519786457841326</p>"
            }
        },
        "_links": {"webui": "/spaces/HR/pages/12346"},
        "ancestors": [],
    },
}

MOCK_SEARCH_RESULTS = {
    "results": [
        {
            "content": MOCK_PAGES["12345"],
            "excerpt": "API Documentation - REST API docs...",
        }
    ],
    "size": 1,
}


class MockConfluenceAPI:
    """Mock Confluence API for testing."""

    def __init__(self):
        self._session = MagicMock()
        self._session.headers = {}
        self.url = "https://confluence.test.com"

    def get_page_by_id(self, page_id, expand=""):
        if page_id in MOCK_PAGES:
            return MOCK_PAGES[page_id]
        raise Exception(f"Page not found: {page_id}")

    def cql(self, cql, limit=10):
        # Simple mock - return first page for any query
        return MOCK_SEARCH_RESULTS

    def get_all_spaces(self, start=0, limit=10):
        return {
            "results": [
                {"key": "DEV", "name": "Development", "type": "global"},
                {"key": "HR", "name": "Human Resources", "type": "global"},
            ]
        }

    def get_page_comments(self, page_id, depth="", limit=25):
        return [
            {
                "id": "99001",
                "body": {"view": {"value": "Great documentation!"}},
                "version": {"when": "2024-01-16T11:00:00.000Z", "by": {"displayName": "John"}},
            }
        ]

    def get_page_labels(self, page_id):
        return {"results": [{"name": "api"}, {"name": "docs"}]}


def test_security_sensitive_detection():
    """Test sensitive content detection with real patterns."""
    from confluence_mcp.security import get_sensitive_detector, SensitiveCategory

    detector = get_sensitive_detector()

    # Test IBAN detection
    content = MOCK_PAGES["12346"]["body"]["storage"]["value"]
    has_sensitive, matches = detector.detect(content)

    print("\n=== Sensitive Content Detection Test ===")
    print(f"Content: {content[:100]}...")
    print(f"Has sensitive: {has_sensitive}")
    print(f"Matches: {[m.pattern_name for m in matches]}")

    assert has_sensitive, "Should detect sensitive content (IBAN, email)"
    assert any(m.pattern_name == "iban" for m in matches), "Should detect IBAN"
    assert any(m.pattern_name == "email" for m in matches), "Should detect email"

    # Test redaction
    redacted, _ = detector.redact(content)
    print(f"Redacted: {redacted}")
    assert "[IBAN_REDACTED]" in redacted
    assert "[EMAIL_REDACTED]" in redacted
    assert "TR330006100519786457841326" not in redacted

    print("✓ Sensitive detection working correctly!")


def test_audit_logging():
    """Test audit logging with real entries."""
    import tempfile
    from confluence_mcp.security import AuditLogger, AuditAction, AuditStatus

    # Reset singleton
    AuditLogger._instance = None

    with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
        log_file = f.name

    try:
        with patch.dict(os.environ, {"AUDIT_LOG_PATH": log_file, "AUDIT_ENABLED": "true"}):
            # Create new logger instance
            AuditLogger._instance = None
            logger = AuditLogger()

            # Log some events
            logger.log(
                AuditAction.PAGE_READ,
                AuditStatus.SUCCESS,
                user_id="user123",
                resource_type="page",
                resource_id="12345",
                space_key="DEV",
            )

            logger.log(
                AuditAction.PERMISSION_DENIED,
                AuditStatus.DENIED,
                user_id="guest",
                resource_type="page",
                resource_id="12346",
                error_message="Access denied to HR space",
            )

            logger.log(
                AuditAction.SENSITIVE_CONTENT_DETECTED,
                AuditStatus.WARNING,
                user_id="user123",
                resource_type="page",
                resource_id="12346",
                sensitive_content=True,
                sensitive_patterns=["iban", "email"],
            )

        # Read and verify log file
        with open(log_file) as f:
            lines = f.readlines()

        print("\n=== Audit Logging Test ===")
        print(f"Log entries: {len(lines)}")

        for i, line in enumerate(lines):
            entry = json.loads(line)
            print(f"  {i+1}. {entry['action']} - {entry['status']} - user:{entry.get('user_id', 'N/A')}")

        assert len(lines) == 3, "Should have 3 log entries"

        # Verify structure
        entry1 = json.loads(lines[0])
        assert entry1["action"] == "page_read"
        assert entry1["status"] == "success"
        assert "timestamp" in entry1
        assert "request_id" in entry1

        entry2 = json.loads(lines[1])
        assert entry2["action"] == "permission_denied"
        assert entry2["status"] == "denied"

        entry3 = json.loads(lines[2])
        assert entry3["sensitive_content"] == True
        assert "iban" in entry3["sensitive_patterns"]

        print("✓ Audit logging working correctly!")

    finally:
        import os as os_module
        if os_module.path.exists(log_file):
            os_module.unlink(log_file)


def test_i18n_translations():
    """Test i18n with both locales."""
    from confluence_mcp.i18n import I18n

    # Reset singleton
    I18n._instance = None
    I18n._messages = {}

    i18n = I18n()

    print("\n=== i18n Translation Test ===")

    # English
    en_error = i18n.error("permission_denied", locale="en")
    en_success = i18n.success("page_created", locale="en", title="Test Page")
    print(f"EN - permission_denied: {en_error}")
    print(f"EN - page_created: {en_success}")

    assert "permission" in en_error.lower()
    assert "Test Page" in en_success

    # Turkish
    tr_error = i18n.error("permission_denied", locale="tr")
    tr_success = i18n.success("page_created", locale="tr", title="Test Sayfa")
    print(f"TR - permission_denied: {tr_error}")
    print(f"TR - page_created: {tr_success}")

    assert tr_error != en_error, "Turkish should be different from English"
    assert "Test Sayfa" in tr_success

    print("✓ i18n translations working correctly!")


def test_permission_checker():
    """Test permission checker with mock client."""
    from confluence_mcp.security import PermissionChecker, PermissionOperation

    print("\n=== Permission Checker Test ===")

    mock_client = MagicMock()
    mock_client.confluence = MockConfluenceAPI()

    checker = PermissionChecker(confluence_client=mock_client)

    # Test space filter
    assert checker.check_space_filter("DEV", ["DEV", "IT"]) == True
    assert checker.check_space_filter("HR", ["DEV", "IT"]) == False
    assert checker.check_space_filter("ANYTHING", None) == True  # No filter = all allowed

    print("  Space filter: DEV in [DEV, IT] = True ✓")
    print("  Space filter: HR in [DEV, IT] = False ✓")
    print("  Space filter: ANY in None = True ✓")

    # Test cache
    checker._permission_cache["12345:read:user1"] = MagicMock(has_permission=True)
    checker._permission_cache["12345:write:user1"] = MagicMock(has_permission=False)

    checker.remove_from_cache("12345")
    assert len(checker._permission_cache) == 0
    print("  Cache removal working ✓")

    print("✓ Permission checker working correctly!")


def test_mock_confluence_flow():
    """Test full flow with mock Confluence API."""
    print("\n=== Mock Confluence Flow Test ===")

    mock_api = MockConfluenceAPI()

    # 1. Search
    results = mock_api.cql("type=page AND space=DEV")
    print(f"  Search returned {results['size']} results")
    assert results["size"] > 0

    # 2. Get page
    page = mock_api.get_page_by_id("12345")
    print(f"  Got page: {page['title']}")
    assert page["title"] == "API Documentation"

    # 3. Get comments
    comments = mock_api.get_page_comments("12345")
    print(f"  Got {len(comments)} comments")
    assert len(comments) > 0

    # 4. Get labels
    labels = mock_api.get_page_labels("12345")
    print(f"  Got {len(labels['results'])} labels")
    assert len(labels["results"]) > 0

    # 5. Check sensitive content in page
    from confluence_mcp.security import get_sensitive_detector

    detector = get_sensitive_detector()

    # Page 12345 - clean
    clean_content = page["body"]["storage"]["value"]
    has_sensitive, _ = detector.detect(clean_content)
    print(f"  Page 12345 sensitive: {has_sensitive}")

    # Page 12346 - has sensitive
    sensitive_page = mock_api.get_page_by_id("12346")
    sensitive_content = sensitive_page["body"]["storage"]["value"]
    has_sensitive, matches = detector.detect(sensitive_content)
    print(f"  Page 12346 sensitive: {has_sensitive} (patterns: {[m.pattern_name for m in matches]})")
    assert has_sensitive

    print("✓ Full mock flow working correctly!")


def run_all_tests():
    """Run all end-to-end tests."""
    print("=" * 60)
    print("CONFLUENCE MCP SERVER - END-TO-END TESTS")
    print("=" * 60)

    tests = [
        test_security_sensitive_detection,
        test_audit_logging,
        test_i18n_translations,
        test_permission_checker,
        test_mock_confluence_flow,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"\n✗ {test.__name__} FAILED: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
