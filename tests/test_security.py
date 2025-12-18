"""Tests for security module."""

from __future__ import annotations

import json
import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest


class TestSensitiveContentDetector:
    """Tests for SensitiveContentDetector."""

    def test_detector_initialization(self):
        """Test detector can be initialized."""
        from confluence_mcp.security.sensitive_detector import SensitiveContentDetector

        detector = SensitiveContentDetector(enabled=True)
        assert detector.enabled is True
        assert len(detector.patterns) > 0

    def test_detect_iban(self, sample_sensitive_content):
        """Test IBAN detection."""
        from confluence_mcp.security.sensitive_detector import (
            SensitiveCategory,
            SensitiveContentDetector,
        )

        detector = SensitiveContentDetector()
        has_sensitive, matches = detector.detect(sample_sensitive_content["with_iban"])

        assert has_sensitive is True
        assert len(matches) > 0
        assert any(m.category == SensitiveCategory.FINANCIAL for m in matches)

    def test_detect_credit_card(self, sample_sensitive_content):
        """Test credit card detection."""
        from confluence_mcp.security.sensitive_detector import (
            SensitiveCategory,
            SensitiveContentDetector,
        )

        detector = SensitiveContentDetector()
        has_sensitive, matches = detector.detect(sample_sensitive_content["with_credit_card"])

        assert has_sensitive is True
        assert any(m.category == SensitiveCategory.FINANCIAL for m in matches)

    def test_detect_email(self, sample_sensitive_content):
        """Test email detection."""
        from confluence_mcp.security.sensitive_detector import (
            SensitiveCategory,
            SensitiveContentDetector,
        )

        detector = SensitiveContentDetector()
        has_sensitive, matches = detector.detect(sample_sensitive_content["with_email"])

        assert has_sensitive is True
        assert any(m.category == SensitiveCategory.PII for m in matches)

    def test_detect_password(self, sample_sensitive_content):
        """Test password detection."""
        from confluence_mcp.security.sensitive_detector import (
            SensitiveCategory,
            SensitiveContentDetector,
        )

        detector = SensitiveContentDetector()
        has_sensitive, matches = detector.detect(sample_sensitive_content["with_password"])

        assert has_sensitive is True
        assert any(m.category == SensitiveCategory.CREDENTIALS for m in matches)

    def test_detect_api_key(self, sample_sensitive_content):
        """Test API key detection."""
        from confluence_mcp.security.sensitive_detector import (
            SensitiveCategory,
            SensitiveContentDetector,
        )

        detector = SensitiveContentDetector()
        has_sensitive, matches = detector.detect(sample_sensitive_content["with_api_key"])

        assert has_sensitive is True
        assert any(m.category == SensitiveCategory.CREDENTIALS for m in matches)

    def test_detect_turkish_id(self, sample_sensitive_content):
        """Test Turkish ID (TCKN) detection."""
        from confluence_mcp.security.sensitive_detector import (
            SensitiveCategory,
            SensitiveContentDetector,
        )

        detector = SensitiveContentDetector()
        has_sensitive, matches = detector.detect(sample_sensitive_content["with_turkish_id"])

        assert has_sensitive is True
        assert any(m.category == SensitiveCategory.PII for m in matches)

    def test_detect_confidential_marker(self, sample_sensitive_content):
        """Test confidential marker detection."""
        from confluence_mcp.security.sensitive_detector import (
            SensitiveCategory,
            SensitiveContentDetector,
        )

        detector = SensitiveContentDetector()
        has_sensitive, matches = detector.detect(sample_sensitive_content["with_confidential"])

        assert has_sensitive is True
        assert any(m.category == SensitiveCategory.INTERNAL for m in matches)

    def test_clean_content(self, sample_sensitive_content):
        """Test that clean content returns no matches."""
        from confluence_mcp.security.sensitive_detector import SensitiveContentDetector

        detector = SensitiveContentDetector()
        has_sensitive, matches = detector.detect(sample_sensitive_content["clean"])

        assert has_sensitive is False
        assert len(matches) == 0

    def test_redaction(self, sample_sensitive_content):
        """Test content redaction."""
        from confluence_mcp.security.sensitive_detector import SensitiveContentDetector

        detector = SensitiveContentDetector()
        redacted, matches = detector.redact(sample_sensitive_content["with_iban"])

        assert "[IBAN_REDACTED]" in redacted
        assert "TR330006100519786457841326" not in redacted
        assert len(matches) > 0

    def test_disabled_detector(self, sample_sensitive_content):
        """Test disabled detector returns no matches."""
        from confluence_mcp.security.sensitive_detector import SensitiveContentDetector

        detector = SensitiveContentDetector(enabled=False)
        has_sensitive, matches = detector.detect(sample_sensitive_content["with_iban"])

        assert has_sensitive is False
        assert len(matches) == 0


class TestAuditLogger:
    """Tests for AuditLogger."""

    def test_audit_logger_singleton(self):
        """Test audit logger is singleton."""
        from confluence_mcp.security.audit_logger import AuditLogger

        # Reset singleton for testing
        AuditLogger._instance = None

        logger1 = AuditLogger()
        logger2 = AuditLogger()

        assert logger1 is logger2

    def test_audit_log_entry_creation(self):
        """Test audit log entry creation."""
        from confluence_mcp.security.audit_logger import AuditLogEntry

        entry = AuditLogEntry(
            timestamp="2024-01-15T10:30:00Z",
            request_id="req-123",
            action="page_read",
            status="success",
            user_id="user123",
            resource_type="page",
            resource_id="12345",
            space_key="DEV",
        )

        assert entry.action == "page_read"
        assert entry.user_id == "user123"
        assert entry.resource_id == "12345"
        assert entry.status == "success"

    def test_audit_log_to_dict(self):
        """Test audit log entry to dict conversion."""
        from confluence_mcp.security.audit_logger import AuditLogEntry

        entry = AuditLogEntry(
            timestamp="2024-01-15T10:30:00Z",
            request_id="req-123",
            action="page_read",
            status="success",
            user_id="user123",
            resource_type="page",
            resource_id="12345",
            space_key="DEV",
        )

        d = entry.to_dict()
        assert isinstance(d, dict)
        assert d["action"] == "page_read"
        assert d["user_id"] == "user123"

    def test_audit_log_to_json(self):
        """Test audit log entry to JSON conversion."""
        from confluence_mcp.security.audit_logger import AuditLogEntry

        entry = AuditLogEntry(
            timestamp="2024-01-15T10:30:00Z",
            request_id="req-123",
            action="page_read",
            status="success",
            user_id="user123",
        )

        json_str = entry.to_json()
        parsed = json.loads(json_str)
        assert parsed["action"] == "page_read"

    def test_audit_logger_log_method(self):
        """Test audit logger log method."""
        from confluence_mcp.security.audit_logger import (
            AuditAction,
            AuditLogger,
            AuditStatus,
        )

        # Reset singleton for testing
        AuditLogger._instance = None

        with patch.dict(os.environ, {"AUDIT_ENABLED": "true"}):
            logger = AuditLogger()

            entry = logger.log(
                AuditAction.PAGE_READ,
                AuditStatus.SUCCESS,
                user_id="user123",
                resource_type="page",
                resource_id="12345",
            )

            assert entry.action == "page_read"
            assert entry.status == "success"
            assert entry.user_id == "user123"

    def test_audit_logger_disabled(self):
        """Test audit logger when disabled."""
        from confluence_mcp.security.audit_logger import (
            AuditAction,
            AuditLogger,
            AuditStatus,
        )

        # Reset singleton for testing
        AuditLogger._instance = None

        with patch.dict(os.environ, {"AUDIT_ENABLED": "false"}):
            logger = AuditLogger()

            entry = logger.log(
                AuditAction.PAGE_READ,
                AuditStatus.SUCCESS,
                user_id="user123",
            )

            # Should still return an entry
            assert entry is not None
            assert entry.action == "page_read"

    def test_email_redaction(self):
        """Test email redaction in audit logs."""
        from confluence_mcp.security.audit_logger import AuditLogger

        # Reset singleton for testing
        AuditLogger._instance = None

        with patch.dict(os.environ, {"AUDIT_ENABLED": "true", "REDACT_SENSITIVE_IN_LOGS": "true"}):
            logger = AuditLogger()

            redacted = logger._redact_email("john.doe@company.com")
            assert "@company.com" in redacted
            assert "john.doe" not in redacted


class TestPermissionChecker:
    """Tests for PermissionChecker."""

    def test_permission_result_creation(self):
        """Test PermissionResult creation."""
        from confluence_mcp.security.permission_checker import (
            PermissionOperation,
            PermissionResult,
        )

        result = PermissionResult(
            has_permission=True,
            operation=PermissionOperation.READ,
            content_id="12345",
            user_id="user123",
        )

        assert result.has_permission is True
        assert result.operation == PermissionOperation.READ
        assert result.content_id == "12345"

    def test_permission_result_denied(self):
        """Test PermissionResult for denied access."""
        from confluence_mcp.security.permission_checker import (
            PermissionOperation,
            PermissionResult,
        )

        result = PermissionResult(
            has_permission=False,
            operation=PermissionOperation.UPDATE,
            content_id="12345",
            user_id="guest",
            error_message="User does not have write access",
            error_code="ACCESS_DENIED",
        )

        assert result.has_permission is False
        assert result.error_message == "User does not have write access"

    def test_permission_result_to_dict(self):
        """Test PermissionResult to_dict method."""
        from confluence_mcp.security.permission_checker import (
            PermissionOperation,
            PermissionResult,
        )

        result = PermissionResult(
            has_permission=True,
            operation=PermissionOperation.READ,
            content_id="12345",
        )

        d = result.to_dict()
        assert isinstance(d, dict)
        assert d["has_permission"] is True
        assert d["operation"] == "read"

    def test_permission_checker_initialization(self):
        """Test permission checker initialization with mock client."""
        from confluence_mcp.security.permission_checker import PermissionChecker

        mock_client = MagicMock()
        checker = PermissionChecker(confluence_client=mock_client)

        assert checker.client is mock_client
        assert checker._permission_cache == {}

    def test_space_filter_check(self):
        """Test space filter checking."""
        from confluence_mcp.security.permission_checker import PermissionChecker

        mock_client = MagicMock()
        checker = PermissionChecker(confluence_client=mock_client)

        # No filter - all allowed
        assert checker.check_space_filter("DEV", None) is True
        assert checker.check_space_filter("HR", None) is True

        # With filter
        allowed = ["DEV", "IT"]
        assert checker.check_space_filter("DEV", allowed) is True
        assert checker.check_space_filter("HR", allowed) is False
        assert checker.check_space_filter("dev", allowed) is True  # Case insensitive

    def test_cache_clear(self):
        """Test permission cache clearing."""
        from confluence_mcp.security.permission_checker import PermissionChecker

        mock_client = MagicMock()
        checker = PermissionChecker(confluence_client=mock_client)

        # Add some cache entries
        checker._permission_cache["test_key"] = MagicMock()

        checker.clear_cache()

        assert len(checker._permission_cache) == 0

    def test_cache_remove_by_content(self):
        """Test removing specific content from cache."""
        from confluence_mcp.security.permission_checker import PermissionChecker

        mock_client = MagicMock()
        checker = PermissionChecker(confluence_client=mock_client)

        # Add cache entries
        checker._permission_cache["12345:read:user1"] = MagicMock()
        checker._permission_cache["12345:write:user1"] = MagicMock()
        checker._permission_cache["99999:read:user1"] = MagicMock()

        checker.remove_from_cache("12345")

        assert "99999:read:user1" in checker._permission_cache
        assert "12345:read:user1" not in checker._permission_cache
        assert "12345:write:user1" not in checker._permission_cache
