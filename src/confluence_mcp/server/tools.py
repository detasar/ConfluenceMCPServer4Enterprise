"""MCP Tool definitions for Confluence operations."""

# NOTE: Do not use 'from __future__ import annotations' here
# FastMCP requires runtime annotation evaluation for tool parameter parsing

import json
import logging
import os
import time
from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from confluence_mcp.confluence import ConfluenceConfig, ConfluenceFetcher
from confluence_mcp.i18n import i18n
from confluence_mcp.security import (
    AuditAction,
    AuditStatus,
    PermissionChecker,
    PermissionOperation,
    get_audit_logger,
    get_sensitive_detector,
)

logger = logging.getLogger("confluence-mcp.tools")


async def get_confluence_fetcher(ctx: Context) -> ConfluenceFetcher:
    """Get ConfluenceFetcher for the current request context."""
    try:
        from fastmcp.server.dependencies import get_http_request
        from starlette.requests import Request

        request: Request = get_http_request()

        # Check for user-specific token
        user_token = getattr(request.state, "user_token", None)
        auth_type = getattr(request.state, "auth_type", None)

        if user_token and auth_type:
            # Create user-specific config
            base_url = os.getenv("CONFLUENCE_URL", "")
            ssl_verify = os.getenv("CONFLUENCE_SSL_VERIFY", "true").lower() == "true"

            if auth_type == "pat":
                config = ConfluenceConfig(
                    url=base_url,
                    auth_type="pat",
                    personal_token=user_token,
                    ssl_verify=ssl_verify,
                )
            else:  # oauth
                config = ConfluenceConfig(
                    url=base_url,
                    auth_type="basic",  # OAuth tokens use basic-like auth
                    api_token=user_token,
                    ssl_verify=ssl_verify,
                )

            return ConfluenceFetcher(config=config)

    except RuntimeError:
        # Not in HTTP context
        pass

    # Fallback to global config
    lifespan_ctx = ctx.request_context.lifespan_context
    if isinstance(lifespan_ctx, dict):
        app_context = lifespan_ctx.get("app_context")
        if app_context and app_context.confluence_config:
            return ConfluenceFetcher(config=app_context.confluence_config)

    raise ValueError(i18n.error("confluence_unavailable"))


def get_locale_from_context(ctx: Context) -> str:
    """Get locale from request context."""
    try:
        from fastmcp.server.dependencies import get_http_request

        request = get_http_request()
        return getattr(request.state, "locale", "en")
    except RuntimeError:
        return os.getenv("MCP_LOCALE", "en")


def register_tools(mcp: FastMCP) -> None:
    """Register all Confluence tools with the MCP server."""

    @mcp.tool(tags={"confluence", "read"})
    async def confluence_search(
        ctx: Context,
        query: Annotated[
            str,
            Field(
                description=(
                    "Search query - simple text or CQL query. Examples:\n"
                    "- Simple: 'project documentation'\n"
                    "- CQL: 'type=page AND space=DEV'\n"
                    "- By title: 'title~\"Meeting Notes\"'\n"
                    "- By label: 'label=documentation'\n"
                    "- Recent: 'lastModified > startOfMonth()'"
                )
            ),
        ],
        limit: Annotated[
            int,
            Field(description="Maximum results (1-50)", default=10, ge=1, le=50),
        ] = 10,
        spaces_filter: Annotated[
            str | None,
            Field(description="Comma-separated space keys to filter", default=None),
        ] = None,
    ) -> str:
        """Search Confluence content using simple terms or CQL."""
        start_time = time.time()
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)

            # Convert simple query to CQL if needed
            if query and not any(
                x in query for x in ["=", "~", ">", "<", " AND ", " OR "]
            ):
                query = f'siteSearch ~ "{query}"'

            pages = fetcher.search(query, limit=limit, spaces_filter=spaces_filter)
            results = [page.to_simplified_dict() for page in pages]

            duration = int((time.time() - start_time) * 1000)
            audit.log(
                AuditAction.SEARCH,
                AuditStatus.SUCCESS,
                tool_name="confluence_search",
                operation="read",
                duration_ms=duration,
                metadata={"query": query, "result_count": len(results)},
            )

            return json.dumps(results, indent=2, ensure_ascii=False)

        except Exception as e:
            audit.log_error("confluence_search", "SEARCH_FAILED", str(e))
            return json.dumps(
                {"error": i18n.error("internal_error", locale)}, ensure_ascii=False
            )

    @mcp.tool(tags={"confluence", "read"})
    async def confluence_get_page(
        ctx: Context,
        page_id: Annotated[
            str | None,
            Field(description="Page ID (numeric). Provide this OR title+space_key."),
        ] = None,
        title: Annotated[
            str | None,
            Field(description="Exact page title. Use with space_key."),
        ] = None,
        space_key: Annotated[
            str | None,
            Field(description="Space key (e.g., 'DEV'). Required with title."),
        ] = None,
        include_metadata: Annotated[
            bool,
            Field(description="Include page metadata", default=True),
        ] = True,
    ) -> str:
        """Get content of a Confluence page by ID or title."""
        start_time = time.time()
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()
        sensitive_detector = get_sensitive_detector()

        try:
            fetcher = await get_confluence_fetcher(ctx)

            if page_id:
                page = fetcher.get_page_content(page_id)
            elif title and space_key:
                page = fetcher.get_page_by_title(space_key, title)
                if not page:
                    return json.dumps(
                        {"error": i18n.error("page_not_found", locale, page_id=title)},
                        ensure_ascii=False,
                    )
            else:
                return json.dumps(
                    {"error": "Provide page_id OR (title AND space_key)"},
                    ensure_ascii=False,
                )

            if not page:
                return json.dumps(
                    {"error": i18n.error("page_not_found", locale, page_id=page_id)},
                    ensure_ascii=False,
                )

            # Check for sensitive content
            has_sensitive, matches = sensitive_detector.detect(page.content or "")

            duration = int((time.time() - start_time) * 1000)
            audit.log(
                AuditAction.PAGE_READ,
                AuditStatus.SUCCESS,
                tool_name="confluence_get_page",
                operation="read",
                resource_type="page",
                resource_id=str(page.id),
                space_key=page.space_key,
                duration_ms=duration,
                sensitive_content=has_sensitive,
                sensitive_patterns=[m.pattern_name for m in matches] if matches else [],
            )

            if include_metadata:
                result = {"metadata": page.to_simplified_dict()}
            else:
                result = {"content": {"value": page.content}}

            return json.dumps(result, indent=2, ensure_ascii=False)

        except Exception as e:
            audit.log_error("confluence_get_page", "PAGE_FETCH_FAILED", str(e))
            if "403" in str(e) or "forbidden" in str(e).lower():
                return json.dumps(
                    {"error": i18n.error("permission_denied", locale)},
                    ensure_ascii=False,
                )
            return json.dumps(
                {"error": i18n.error("internal_error", locale)}, ensure_ascii=False
            )

    @mcp.tool(tags={"confluence", "read"})
    async def confluence_get_page_children(
        ctx: Context,
        parent_id: Annotated[str, Field(description="Parent page ID")],
        limit: Annotated[
            int, Field(description="Maximum children (1-50)", default=25, ge=1, le=50)
        ] = 25,
    ) -> str:
        """Get child pages of a Confluence page."""
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)
            pages = fetcher.get_page_children(page_id=parent_id, limit=limit)
            results = [page.to_simplified_dict() for page in pages]

            audit.log(
                AuditAction.PAGE_READ,
                AuditStatus.SUCCESS,
                tool_name="confluence_get_page_children",
                operation="read",
                resource_id=parent_id,
                metadata={"result_count": len(results)},
            )

            return json.dumps(
                {"parent_id": parent_id, "count": len(results), "children": results},
                indent=2,
                ensure_ascii=False,
            )

        except Exception as e:
            audit.log_error("confluence_get_page_children", "FETCH_FAILED", str(e))
            return json.dumps(
                {"error": i18n.error("internal_error", locale)}, ensure_ascii=False
            )

    @mcp.tool(tags={"confluence", "read"})
    async def confluence_get_comments(
        ctx: Context,
        page_id: Annotated[str, Field(description="Page ID")],
    ) -> str:
        """Get comments for a Confluence page."""
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)
            comments = fetcher.get_page_comments(page_id)
            results = [c.to_simplified_dict() for c in comments]

            audit.log(
                AuditAction.COMMENTS_READ,
                AuditStatus.SUCCESS,
                tool_name="confluence_get_comments",
                resource_id=page_id,
            )

            return json.dumps(results, indent=2, ensure_ascii=False)

        except Exception as e:
            audit.log_error("confluence_get_comments", "FETCH_FAILED", str(e))
            return json.dumps(
                {"error": i18n.error("internal_error", locale)}, ensure_ascii=False
            )

    @mcp.tool(tags={"confluence", "read"})
    async def confluence_get_labels(
        ctx: Context,
        page_id: Annotated[str, Field(description="Page ID")],
    ) -> str:
        """Get labels for a Confluence page."""
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)
            labels = fetcher.get_page_labels(page_id)
            results = [label.to_simplified_dict() for label in labels]

            audit.log(
                AuditAction.LABELS_READ,
                AuditStatus.SUCCESS,
                tool_name="confluence_get_labels",
                resource_id=page_id,
            )

            return json.dumps(results, indent=2, ensure_ascii=False)

        except Exception as e:
            audit.log_error("confluence_get_labels", "FETCH_FAILED", str(e))
            return json.dumps(
                {"error": i18n.error("internal_error", locale)}, ensure_ascii=False
            )

    @mcp.tool(tags={"confluence", "read", "security"})
    async def confluence_check_permission(
        ctx: Context,
        page_id: Annotated[str, Field(description="Page ID to check")],
        operation: Annotated[
            str,
            Field(description="Operation: 'read', 'update', 'delete'", default="read"),
        ] = "read",
    ) -> str:
        """Check if current user has permission for an operation on a page."""
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)
            checker = PermissionChecker(fetcher)

            op = PermissionOperation(operation)
            result = await checker.check_content_permission(page_id, op)

            audit.log(
                AuditAction.PERMISSION_CHECK,
                AuditStatus.SUCCESS if result.has_permission else AuditStatus.DENIED,
                tool_name="confluence_check_permission",
                resource_id=page_id,
                permission_check_result=result.has_permission,
            )

            return json.dumps(result.to_dict(), indent=2, ensure_ascii=False)

        except Exception as e:
            audit.log_error("confluence_check_permission", "CHECK_FAILED", str(e))
            return json.dumps(
                {"has_permission": False, "error": str(e)}, ensure_ascii=False
            )

    # Write operations (disabled in read-only mode via tool filtering)

    @mcp.tool(tags={"confluence", "write"})
    async def confluence_create_page(
        ctx: Context,
        space_key: Annotated[str, Field(description="Space key (e.g., 'DEV')")],
        title: Annotated[str, Field(description="Page title")],
        content: Annotated[str, Field(description="Page content (Markdown)")],
        parent_id: Annotated[
            str | None, Field(description="Parent page ID (optional)")
        ] = None,
    ) -> str:
        """Create a new Confluence page."""
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)
            page = fetcher.create_page(
                space_key=space_key,
                title=title,
                body=content,
                parent_id=parent_id,
            )

            audit.log(
                AuditAction.PAGE_CREATE,
                AuditStatus.SUCCESS,
                tool_name="confluence_create_page",
                resource_type="page",
                resource_id=str(page.id),
                space_key=space_key,
            )

            return json.dumps(
                {"message": i18n.success("page_created", locale, title=title), "page": page.to_simplified_dict()},
                indent=2,
                ensure_ascii=False,
            )

        except Exception as e:
            audit.log_error("confluence_create_page", "CREATE_FAILED", str(e))
            if "403" in str(e):
                return json.dumps(
                    {"error": i18n.error("permission_denied", locale)}, ensure_ascii=False
                )
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @mcp.tool(tags={"confluence", "write"})
    async def confluence_update_page(
        ctx: Context,
        page_id: Annotated[str, Field(description="Page ID to update")],
        title: Annotated[str, Field(description="New title")],
        content: Annotated[str, Field(description="New content (Markdown)")],
        version_comment: Annotated[
            str | None, Field(description="Version comment")
        ] = None,
    ) -> str:
        """Update an existing Confluence page."""
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)
            page = fetcher.update_page(
                page_id=page_id,
                title=title,
                body=content,
                version_comment=version_comment or "",
            )

            audit.log(
                AuditAction.PAGE_UPDATE,
                AuditStatus.SUCCESS,
                tool_name="confluence_update_page",
                resource_type="page",
                resource_id=page_id,
            )

            return json.dumps(
                {"message": i18n.success("page_updated", locale, title=title), "page": page.to_simplified_dict()},
                indent=2,
                ensure_ascii=False,
            )

        except Exception as e:
            audit.log_error("confluence_update_page", "UPDATE_FAILED", str(e))
            if "403" in str(e):
                return json.dumps(
                    {"error": i18n.error("permission_denied", locale)}, ensure_ascii=False
                )
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @mcp.tool(tags={"confluence", "write"})
    async def confluence_delete_page(
        ctx: Context,
        page_id: Annotated[str, Field(description="Page ID to delete")],
    ) -> str:
        """Delete a Confluence page."""
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)
            result = fetcher.delete_page(page_id=page_id)

            if result:
                audit.log(
                    AuditAction.PAGE_DELETE,
                    AuditStatus.SUCCESS,
                    tool_name="confluence_delete_page",
                    resource_type="page",
                    resource_id=page_id,
                )
                return json.dumps(
                    {"success": True, "message": i18n.success("page_deleted", locale, page_id=page_id)},
                    ensure_ascii=False,
                )
            else:
                return json.dumps({"success": False, "error": "Delete failed"}, ensure_ascii=False)

        except Exception as e:
            audit.log_error("confluence_delete_page", "DELETE_FAILED", str(e))
            if "403" in str(e):
                return json.dumps(
                    {"error": i18n.error("permission_denied", locale)}, ensure_ascii=False
                )
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @mcp.tool(tags={"confluence", "write"})
    async def confluence_add_comment(
        ctx: Context,
        page_id: Annotated[str, Field(description="Page ID")],
        content: Annotated[str, Field(description="Comment content (Markdown)")],
    ) -> str:
        """Add a comment to a Confluence page."""
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)
            comment = fetcher.add_comment(page_id=page_id, content=content)

            if comment:
                audit.log(
                    AuditAction.COMMENT_ADD,
                    AuditStatus.SUCCESS,
                    tool_name="confluence_add_comment",
                    resource_id=page_id,
                )
                return json.dumps(
                    {"success": True, "message": i18n.success("comment_added", locale), "comment": comment.to_simplified_dict()},
                    indent=2,
                    ensure_ascii=False,
                )
            else:
                return json.dumps({"success": False}, ensure_ascii=False)

        except Exception as e:
            audit.log_error("confluence_add_comment", "COMMENT_FAILED", str(e))
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @mcp.tool(tags={"confluence", "write"})
    async def confluence_add_label(
        ctx: Context,
        page_id: Annotated[str, Field(description="Page ID")],
        label: Annotated[str, Field(description="Label name")],
    ) -> str:
        """Add a label to a Confluence page."""
        locale = get_locale_from_context(ctx)
        audit = get_audit_logger()

        try:
            fetcher = await get_confluence_fetcher(ctx)
            labels = fetcher.add_page_label(page_id, label)
            results = [l.to_simplified_dict() for l in labels]

            audit.log(
                AuditAction.LABEL_ADD,
                AuditStatus.SUCCESS,
                tool_name="confluence_add_label",
                resource_id=page_id,
                metadata={"label": label},
            )

            return json.dumps(
                {"message": i18n.success("label_added", locale, label=label), "labels": results},
                indent=2,
                ensure_ascii=False,
            )

        except Exception as e:
            audit.log_error("confluence_add_label", "LABEL_FAILED", str(e))
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    logger.info("Registered Confluence tools")
