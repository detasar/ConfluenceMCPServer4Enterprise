"""Internationalization (i18n) module for Confluence MCP Server.

Provides multi-language support for error messages, tool descriptions,
and user-facing content. Currently supports English (en) and Turkish (tr).
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger("confluence-mcp.i18n")

# Supported locales
SUPPORTED_LOCALES = ["en", "tr"]
DEFAULT_LOCALE = "en"


class I18n:
    """Internationalization handler for multi-language support."""

    _instance: I18n | None = None
    _messages: dict[str, dict[str, Any]] = {}

    def __new__(cls) -> I18n:
        """Singleton pattern to ensure single instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_messages()
        return cls._instance

    def _load_messages(self) -> None:
        """Load all locale message files."""
        locales_dir = Path(__file__).parent / "locales"

        for locale in SUPPORTED_LOCALES:
            locale_file = locales_dir / f"{locale}.json"
            if locale_file.exists():
                try:
                    with open(locale_file, "r", encoding="utf-8") as f:
                        self._messages[locale] = json.load(f)
                    logger.debug(f"Loaded locale: {locale}")
                except Exception as e:
                    logger.error(f"Failed to load locale {locale}: {e}")
                    self._messages[locale] = {}
            else:
                logger.warning(f"Locale file not found: {locale_file}")
                self._messages[locale] = {}

    def detect_locale(self, request_headers: dict[str, str] | None = None) -> str:
        """Detect locale from various sources.

        Priority:
        1. Environment variable MCP_LOCALE
        2. Accept-Language header
        3. Default locale (en)

        Args:
            request_headers: Optional HTTP headers from request

        Returns:
            Detected locale code (e.g., 'en', 'tr')
        """
        # 1. Environment variable
        env_locale = os.getenv("MCP_LOCALE", "").lower()
        if env_locale in SUPPORTED_LOCALES:
            return env_locale

        # 2. Accept-Language header
        if request_headers:
            accept_lang = request_headers.get("accept-language", "")
            for locale in SUPPORTED_LOCALES:
                if accept_lang.lower().startswith(locale):
                    return locale

        # 3. Default
        return DEFAULT_LOCALE

    def t(
        self,
        key: str,
        locale: str | None = None,
        **kwargs: Any,
    ) -> str:
        """Translate a message key.

        Args:
            key: Dot-separated message key (e.g., 'error.permission_denied')
            locale: Target locale (uses default if not specified)
            **kwargs: Format arguments for the message

        Returns:
            Translated message string
        """
        locale = locale or self.detect_locale()

        if locale not in self._messages:
            locale = DEFAULT_LOCALE

        # Navigate nested keys
        keys = key.split(".")
        message: Any = self._messages.get(locale, {})

        for k in keys:
            if isinstance(message, dict):
                message = message.get(k)
            else:
                break

        if message is None:
            # Fallback to default locale
            message = self._messages.get(DEFAULT_LOCALE, {})
            for k in keys:
                if isinstance(message, dict):
                    message = message.get(k)
                else:
                    break

        if message is None:
            logger.warning(f"Translation not found: {key}")
            return key

        if not isinstance(message, str):
            logger.warning(f"Translation value is not a string: {key}")
            return key

        # Format with kwargs
        if kwargs:
            try:
                return message.format(**kwargs)
            except KeyError as e:
                logger.warning(f"Missing format argument for {key}: {e}")
                return message

        return message

    def get_tool_name(self, tool_id: str, locale: str | None = None) -> str:
        """Get localized tool name.

        Args:
            tool_id: Tool identifier (e.g., 'search', 'get_page')
            locale: Target locale

        Returns:
            Localized tool name
        """
        return self.t(f"tool.{tool_id}.name", locale)

    def get_tool_description(self, tool_id: str, locale: str | None = None) -> str:
        """Get localized tool description.

        Args:
            tool_id: Tool identifier
            locale: Target locale

        Returns:
            Localized tool description
        """
        return self.t(f"tool.{tool_id}.description", locale)

    def error(self, error_key: str, locale: str | None = None, **kwargs: Any) -> str:
        """Get localized error message.

        Args:
            error_key: Error key (e.g., 'permission_denied')
            locale: Target locale
            **kwargs: Format arguments

        Returns:
            Localized error message
        """
        return self.t(f"error.{error_key}", locale, **kwargs)

    def success(self, success_key: str, locale: str | None = None, **kwargs: Any) -> str:
        """Get localized success message.

        Args:
            success_key: Success key (e.g., 'page_created')
            locale: Target locale
            **kwargs: Format arguments

        Returns:
            Localized success message
        """
        return self.t(f"success.{success_key}", locale, **kwargs)

    def info(self, info_key: str, locale: str | None = None, **kwargs: Any) -> str:
        """Get localized info message.

        Args:
            info_key: Info key (e.g., 'search_results')
            locale: Target locale
            **kwargs: Format arguments

        Returns:
            Localized info message
        """
        return self.t(f"info.{info_key}", locale, **kwargs)


# Global instance
i18n = I18n()


def get_i18n() -> I18n:
    """Get the global I18n instance."""
    return i18n


def t(key: str, locale: str | None = None, **kwargs: Any) -> str:
    """Shorthand for i18n.t()."""
    return i18n.t(key, locale, **kwargs)


__all__ = [
    "I18n",
    "i18n",
    "get_i18n",
    "t",
    "SUPPORTED_LOCALES",
    "DEFAULT_LOCALE",
]
