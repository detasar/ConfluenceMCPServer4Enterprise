"""Tests for internationalization (i18n) module."""

from __future__ import annotations

import os
from unittest.mock import patch

import pytest


class TestI18n:
    """Tests for I18n class."""

    def test_i18n_singleton(self):
        """Test i18n is singleton."""
        from confluence_mcp.i18n import I18n

        # Reset singleton for testing
        I18n._instance = None
        I18n._messages = {}

        i18n1 = I18n()
        i18n2 = I18n()

        assert i18n1 is i18n2

    def test_detect_locale_from_env(self):
        """Test locale detection from environment."""
        from confluence_mcp.i18n import I18n

        # Reset singleton
        I18n._instance = None
        I18n._messages = {}

        with patch.dict(os.environ, {"MCP_LOCALE": "tr"}):
            i18n = I18n()
            locale = i18n.detect_locale()
            assert locale == "tr"

    def test_detect_locale_default(self):
        """Test default locale detection."""
        from confluence_mcp.i18n import I18n

        # Reset singleton
        I18n._instance = None
        I18n._messages = {}

        with patch.dict(os.environ, {"MCP_LOCALE": ""}):
            i18n = I18n()
            locale = i18n.detect_locale()
            assert locale == "en"

    def test_detect_locale_from_header(self):
        """Test locale detection from Accept-Language header."""
        from confluence_mcp.i18n import I18n

        # Reset singleton
        I18n._instance = None
        I18n._messages = {}

        with patch.dict(os.environ, {"MCP_LOCALE": ""}):
            i18n = I18n()
            locale = i18n.detect_locale({"accept-language": "tr-TR,tr;q=0.9"})
            assert locale == "tr"

    def test_tool_translation_english(self):
        """Test tool description translation in English."""
        from confluence_mcp.i18n import i18n

        desc = i18n.get_tool_description("search", locale="en")

        assert desc is not None
        assert len(desc) > 0
        assert "search" in desc.lower() or "Search" in desc

    def test_tool_translation_turkish(self):
        """Test tool description translation in Turkish."""
        from confluence_mcp.i18n import i18n

        desc = i18n.get_tool_description("search", locale="tr")

        assert desc is not None
        assert len(desc) > 0

    def test_error_translation_english(self):
        """Test error message translation in English."""
        from confluence_mcp.i18n import i18n

        error = i18n.error("page_not_found", locale="en", page_id="12345")

        assert error is not None
        assert len(error) > 0
        assert "12345" in error

    def test_error_translation_turkish(self):
        """Test error message translation in Turkish."""
        from confluence_mcp.i18n import i18n

        error = i18n.error("page_not_found", locale="tr", page_id="12345")

        assert error is not None
        assert len(error) > 0
        assert "12345" in error

    def test_success_translation_english(self):
        """Test success message translation in English."""
        from confluence_mcp.i18n import i18n

        msg = i18n.success("page_created", locale="en", title="Test Page")

        assert msg is not None
        assert len(msg) > 0
        assert "Test Page" in msg

    def test_success_translation_turkish(self):
        """Test success message translation in Turkish."""
        from confluence_mcp.i18n import i18n

        msg = i18n.success("page_created", locale="tr", title="Test Sayfa")

        assert msg is not None
        assert len(msg) > 0
        assert "Test Sayfa" in msg

    def test_missing_key_returns_key(self):
        """Test that missing translation key returns the key itself."""
        from confluence_mcp.i18n import i18n

        result = i18n.error("nonexistent_key_12345", locale="en")

        # Should return the full key path
        assert "nonexistent_key_12345" in result

    def test_global_i18n_instance(self):
        """Test global i18n instance."""
        from confluence_mcp.i18n import i18n

        assert i18n is not None

    def test_t_shorthand(self):
        """Test t() shorthand function."""
        from confluence_mcp.i18n import t

        result = t("error.permission_denied", locale="en")
        assert "permission" in result.lower()

    def test_parameter_substitution(self):
        """Test parameter substitution in translations."""
        from confluence_mcp.i18n import i18n

        msg = i18n.t("error.rate_limit_exceeded", locale="en", seconds=30)
        assert "30" in msg


class TestI18nLocaleFiles:
    """Tests for locale JSON files."""

    def test_english_locale_file_valid(self):
        """Test English locale file is valid JSON."""
        import json
        from pathlib import Path

        locale_file = Path(__file__).parent.parent / "src/confluence_mcp/i18n/locales/en.json"
        with open(locale_file) as f:
            data = json.load(f)

        assert "tool" in data
        assert "error" in data
        assert "success" in data

    def test_turkish_locale_file_valid(self):
        """Test Turkish locale file is valid JSON."""
        import json
        from pathlib import Path

        locale_file = Path(__file__).parent.parent / "src/confluence_mcp/i18n/locales/tr.json"
        with open(locale_file) as f:
            data = json.load(f)

        assert "tool" in data
        assert "error" in data
        assert "success" in data

    def test_locale_files_have_same_keys(self):
        """Test that both locale files have the same structure."""
        import json
        from pathlib import Path

        base_path = Path(__file__).parent.parent / "src/confluence_mcp/i18n/locales"

        with open(base_path / "en.json") as f:
            en_data = json.load(f)

        with open(base_path / "tr.json") as f:
            tr_data = json.load(f)

        # Check top-level keys match
        assert set(en_data.keys()) == set(tr_data.keys())

        # Check tool keys have same structure
        assert set(en_data["tool"].keys()) == set(tr_data["tool"].keys())

        # Check error keys have same keys
        assert set(en_data["error"].keys()) == set(tr_data["error"].keys())

        # Check success messages have same keys
        assert set(en_data["success"].keys()) == set(tr_data["success"].keys())
