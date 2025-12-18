"""Common constants for Confluence MCP Server.

This module contains constant values used throughout the package
for consistent default values and configuration.
"""

# Default values for Confluence resources
CONFLUENCE_DEFAULT_ID = "0"
EMPTY_STRING = ""
UNKNOWN = "unknown"
UNASSIGNED = "Unassigned"

# API limits
DEFAULT_PAGE_LIMIT = 25
MAX_PAGE_LIMIT = 100
DEFAULT_SEARCH_LIMIT = 10
MAX_SEARCH_LIMIT = 50

# Content types
CONTENT_TYPE_PAGE = "page"
CONTENT_TYPE_BLOGPOST = "blogpost"
CONTENT_TYPE_COMMENT = "comment"
CONTENT_TYPE_ATTACHMENT = "attachment"

# Space types
SPACE_TYPE_GLOBAL = "global"
SPACE_TYPE_PERSONAL = "personal"

# Content status
STATUS_CURRENT = "current"
STATUS_ARCHIVED = "archived"
STATUS_DRAFT = "draft"
STATUS_HISTORICAL = "historical"

# Expansion parameters for API calls
DEFAULT_PAGE_EXPAND = "body.storage,version,space,children.attachment,ancestors"
DEFAULT_SEARCH_EXPAND = "content.body.storage,content.version,content.space"
DEFAULT_COMMENT_EXPAND = "body.view,version.by"

# Permission operations
PERMISSION_READ = "read"
PERMISSION_UPDATE = "update"
PERMISSION_DELETE = "delete"
PERMISSION_CREATE = "create"

# Time constants
CACHE_TTL_SECONDS = 300  # 5 minutes
TOKEN_CACHE_TTL_SECONDS = 300  # 5 minutes

# HTTP status codes
HTTP_OK = 200
HTTP_CREATED = 201
HTTP_NO_CONTENT = 204
HTTP_BAD_REQUEST = 400
HTTP_UNAUTHORIZED = 401
HTTP_FORBIDDEN = 403
HTTP_NOT_FOUND = 404
HTTP_CONFLICT = 409
HTTP_TOO_MANY_REQUESTS = 429
HTTP_INTERNAL_ERROR = 500

__all__ = [
    "CONFLUENCE_DEFAULT_ID",
    "EMPTY_STRING",
    "UNKNOWN",
    "UNASSIGNED",
    "DEFAULT_PAGE_LIMIT",
    "MAX_PAGE_LIMIT",
    "DEFAULT_SEARCH_LIMIT",
    "MAX_SEARCH_LIMIT",
    "CONTENT_TYPE_PAGE",
    "CONTENT_TYPE_BLOGPOST",
    "CONTENT_TYPE_COMMENT",
    "CONTENT_TYPE_ATTACHMENT",
    "SPACE_TYPE_GLOBAL",
    "SPACE_TYPE_PERSONAL",
    "STATUS_CURRENT",
    "STATUS_ARCHIVED",
    "STATUS_DRAFT",
    "STATUS_HISTORICAL",
    "DEFAULT_PAGE_EXPAND",
    "DEFAULT_SEARCH_EXPAND",
    "DEFAULT_COMMENT_EXPAND",
    "PERMISSION_READ",
    "PERMISSION_UPDATE",
    "PERMISSION_DELETE",
    "PERMISSION_CREATE",
    "CACHE_TTL_SECONDS",
    "TOKEN_CACHE_TTL_SECONDS",
]
