"""Main FastMCP server setup for Confluence integration."""

from __future__ import annotations

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Literal

from cachetools import TTLCache
from fastmcp import FastMCP
from fastmcp.tools import Tool as FastMCPTool
from mcp.types import Tool as MCPTool
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse

from confluence_mcp.confluence import ConfluenceConfig, ConfluenceFetcher
from confluence_mcp.i18n import i18n
from confluence_mcp.security import get_audit_logger
from confluence_mcp.utils.logging import mask_sensitive

logger = logging.getLogger("confluence-mcp.server")


@dataclass
class AppContext:
    """Application context for the MCP server."""

    confluence_config: ConfluenceConfig | None = None
    read_only: bool = False
    enabled_tools: list[str] | None = None
    locale: str = "en"


def is_read_only_mode() -> bool:
    """Check if server is in read-only mode."""
    return os.getenv("READ_ONLY_MODE", "false").lower() == "true"


def get_enabled_tools() -> list[str] | None:
    """Get list of enabled tools from environment."""
    enabled = os.getenv("ENABLED_TOOLS", "")
    if not enabled:
        return None
    return [t.strip() for t in enabled.split(",") if t.strip()]


def should_include_tool(tool_name: str, enabled_tools: list[str] | None) -> bool:
    """Check if a tool should be included based on the filter."""
    if not enabled_tools:
        return True
    return tool_name in enabled_tools


async def health_check(request: Request) -> JSONResponse:
    """Health check endpoint."""
    return JSONResponse({"status": "ok", "service": "confluence-mcp-server"})


@asynccontextmanager
async def app_lifespan(app: FastMCP[AppContext]) -> AsyncIterator[dict]:
    """Application lifespan manager."""
    logger.info("Confluence MCP Server starting...")

    read_only = is_read_only_mode()
    enabled_tools = get_enabled_tools()
    locale = os.getenv("MCP_LOCALE", "en")

    confluence_config: ConfluenceConfig | None = None

    try:
        confluence_config = ConfluenceConfig.from_env()
        if confluence_config.is_auth_configured():
            logger.info("Confluence configuration loaded successfully")
        else:
            logger.warning("Confluence authentication not fully configured")
    except Exception as e:
        logger.error(f"Failed to load Confluence configuration: {e}", exc_info=True)

    app_context = AppContext(
        confluence_config=confluence_config,
        read_only=read_only,
        enabled_tools=enabled_tools,
        locale=locale,
    )

    logger.info(f"Read-only mode: {'ENABLED' if read_only else 'DISABLED'}")
    logger.info(f"Enabled tools: {enabled_tools or 'All tools enabled'}")
    logger.info(f"Locale: {locale}")

    try:
        yield {"app_context": app_context}
    except Exception as e:
        logger.error(f"Error during lifespan: {e}", exc_info=True)
        raise
    finally:
        logger.info("Confluence MCP Server shutting down...")


class ConfluenceMCP(FastMCP[AppContext]):
    """Custom FastMCP server for Confluence with tool filtering."""

    async def _mcp_list_tools(self) -> list[MCPTool]:
        """List available tools with filtering."""
        req_context = self._mcp_server.request_context
        if req_context is None or req_context.lifespan_context is None:
            logger.warning("Lifespan context not available")
            return []

        lifespan_ctx = req_context.lifespan_context
        app_context: AppContext | None = (
            lifespan_ctx.get("app_context") if isinstance(lifespan_ctx, dict) else None
        )

        read_only = app_context.read_only if app_context else False
        enabled_tools = app_context.enabled_tools if app_context else None

        all_tools: dict[str, FastMCPTool] = await self.get_tools()

        filtered_tools: list[MCPTool] = []
        for name, tool in all_tools.items():
            tags = tool.tags

            # Filter by enabled tools
            if not should_include_tool(name, enabled_tools):
                logger.debug(f"Excluding tool '{name}' (not enabled)")
                continue

            # Filter write tools in read-only mode
            if read_only and "write" in tags:
                logger.debug(f"Excluding tool '{name}' (read-only mode)")
                continue

            # Check Confluence config
            if app_context and not app_context.confluence_config:
                logger.debug(f"Excluding tool '{name}' (no Confluence config)")
                continue

            filtered_tools.append(tool.to_mcp_tool(name=name))

        logger.debug(f"Available tools: {len(filtered_tools)}")
        return filtered_tools

    def http_app(
        self,
        path: str | None = None,
        middleware: list[Middleware] | None = None,
        transport: Literal["streamable-http", "sse"] = "streamable-http",
    ) -> Starlette:
        """Create HTTP app with authentication middleware."""
        auth_middleware = Middleware(UserAuthMiddleware, mcp_server=self)
        final_middleware = [auth_middleware]
        if middleware:
            final_middleware.extend(middleware)

        return super().http_app(path=path, middleware=final_middleware, transport=transport)


# Token validation cache
token_cache: TTLCache[int, tuple[bool, str | None, ConfluenceFetcher | None]] = TTLCache(
    maxsize=100, ttl=300
)


class UserAuthMiddleware(BaseHTTPMiddleware):
    """Middleware to extract user authentication from headers."""

    def __init__(self, app: Any, mcp_server: ConfluenceMCP | None = None) -> None:
        super().__init__(app)
        self.mcp_server = mcp_server

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> JSONResponse:
        """Process request and extract authentication."""
        logger.debug(f"Request: {request.method} {request.url.path}")

        if self.mcp_server is None:
            return await call_next(request)

        # Get MCP path
        mcp_path = self.mcp_server.settings.streamable_http_path.rstrip("/")
        request_path = request.url.path.rstrip("/")

        if request_path == mcp_path and request.method == "POST":
            auth_header = request.headers.get("Authorization")
            locale_header = request.headers.get("Accept-Language", "")

            # Detect locale
            if locale_header.startswith("tr"):
                request.state.locale = "tr"
            else:
                request.state.locale = os.getenv("MCP_LOCALE", "en")

            if auth_header:
                token_masked = mask_sensitive(
                    auth_header.split(" ", 1)[1].strip()
                    if " " in auth_header
                    else auth_header
                )
                logger.debug(f"Auth header present: {token_masked}")

                if auth_header.startswith("Bearer "):
                    token = auth_header.split(" ", 1)[1].strip()
                    if not token:
                        return JSONResponse(
                            {"error": i18n.error("authentication_failed")},
                            status_code=401,
                        )
                    request.state.user_token = token
                    request.state.auth_type = "oauth"
                    logger.debug("OAuth token extracted")

                elif auth_header.startswith("Token "):
                    token = auth_header.split(" ", 1)[1].strip()
                    if not token:
                        return JSONResponse(
                            {"error": i18n.error("authentication_failed")},
                            status_code=401,
                        )
                    request.state.user_token = token
                    request.state.auth_type = "pat"
                    logger.debug("PAT token extracted")

                else:
                    return JSONResponse(
                        {"error": "Unsupported authorization type. Use 'Bearer' or 'Token'."},
                        status_code=401,
                    )
            else:
                logger.debug("No auth header, using global config")

        return await call_next(request)


# Create the MCP server instance
confluence_mcp = ConfluenceMCP(
    name="Confluence MCP Server",
    lifespan=app_lifespan,
)


# Add health check endpoint
@confluence_mcp.custom_route("/healthz", methods=["GET"], include_in_schema=False)
async def _health_check(request: Request) -> JSONResponse:
    return await health_check(request)


# Import and register tools
from .tools import register_tools

register_tools(confluence_mcp)

logger.info("Confluence MCP Server initialized")
