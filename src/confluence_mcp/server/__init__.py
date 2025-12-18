"""Confluence MCP Server - Server module.

Contains the FastMCP server setup and tool definitions.
"""

from .main import ConfluenceMCP, confluence_mcp
from .tools import register_tools

__all__ = ["ConfluenceMCP", "confluence_mcp", "register_tools"]
