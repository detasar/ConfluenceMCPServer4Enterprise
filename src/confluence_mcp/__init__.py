"""Confluence MCP Server - Enterprise Edition.

An enterprise-grade MCP server for Confluence with:
- Per-user authentication (PAT, OAuth)
- Permission enforcement
- Audit logging (SIEM-compatible)
- Multi-language support (TR/EN)
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
from importlib.metadata import PackageNotFoundError, version

import click
from dotenv import load_dotenv

from confluence_mcp.utils.env import is_env_truthy
from confluence_mcp.utils.lifecycle import ensure_clean_exit, setup_signal_handlers
from confluence_mcp.utils.logging import setup_logging

try:
    __version__ = version("confluence-mcp-server")
except PackageNotFoundError:
    __version__ = "1.0.0"

# Initialize logging
logging_level = logging.WARNING
if is_env_truthy("MCP_VERBOSE"):
    logging_level = logging.DEBUG

logging_stream = sys.stdout if is_env_truthy("MCP_LOGGING_STDOUT") else sys.stderr
logger = setup_logging(logging_level, logging_stream)


@click.version_option(__version__, prog_name="confluence-mcp")
@click.command()
@click.option(
    "-v", "--verbose", count=True, help="Increase verbosity (can be used multiple times)"
)
@click.option(
    "--env-file", type=click.Path(exists=True, dir_okay=False), help="Path to .env file"
)
@click.option(
    "--transport",
    type=click.Choice(["stdio", "sse", "streamable-http"]),
    default="stdio",
    help="Transport type (stdio, sse, or streamable-http)",
)
@click.option(
    "--port",
    default=9000,
    help="Port to listen on for SSE or Streamable HTTP transport",
)
@click.option(
    "--host",
    default="0.0.0.0",  # noqa: S104
    help="Host to bind to for SSE or Streamable HTTP transport",
)
@click.option(
    "--path",
    default="/mcp",
    help="Path for Streamable HTTP transport",
)
@click.option(
    "--confluence-url",
    help="Confluence URL (e.g., https://confluence.example.com)",
)
@click.option("--confluence-username", help="Confluence username/email")
@click.option("--confluence-token", help="Confluence API token")
@click.option(
    "--confluence-personal-token",
    help="Confluence Personal Access Token (for Server/Data Center)",
)
@click.option(
    "--confluence-ssl-verify/--no-confluence-ssl-verify",
    default=True,
    help="Verify SSL certificates",
)
@click.option(
    "--confluence-spaces-filter",
    help="Comma-separated list of space keys to filter",
)
@click.option(
    "--read-only",
    is_flag=True,
    help="Run in read-only mode (disables write operations)",
)
@click.option(
    "--enabled-tools",
    help="Comma-separated list of tools to enable",
)
@click.option(
    "--locale",
    type=click.Choice(["en", "tr"]),
    default="en",
    help="Language for messages (en, tr)",
)
def main(
    verbose: int,
    env_file: str | None,
    transport: str,
    port: int,
    host: str,
    path: str | None,
    confluence_url: str | None,
    confluence_username: str | None,
    confluence_token: str | None,
    confluence_personal_token: str | None,
    confluence_ssl_verify: bool,
    confluence_spaces_filter: str | None,
    read_only: bool,
    enabled_tools: str | None,
    locale: str,
) -> None:
    """Confluence MCP Server - Enterprise Edition.

    Provides Confluence integration for AI assistants via Model Context Protocol.
    Supports both Cloud and Server/Data Center deployments with per-user authentication.
    """
    # Logging level logic
    if verbose == 1:
        current_logging_level = logging.INFO
    elif verbose >= 2:
        current_logging_level = logging.DEBUG
    else:
        if is_env_truthy("MCP_VERY_VERBOSE", "false"):
            current_logging_level = logging.DEBUG
        elif is_env_truthy("MCP_VERBOSE", "false"):
            current_logging_level = logging.INFO
        else:
            current_logging_level = logging.WARNING

    logging_stream = sys.stdout if is_env_truthy("MCP_LOGGING_STDOUT") else sys.stderr

    global logger
    logger = setup_logging(current_logging_level, logging_stream)
    logger.debug(f"Logging level: {logging.getLevelName(current_logging_level)}")

    def was_option_provided(ctx: click.Context, param_name: str) -> bool:
        return (
            ctx.get_parameter_source(param_name) != click.core.ParameterSource.DEFAULT_MAP
            and ctx.get_parameter_source(param_name) != click.core.ParameterSource.DEFAULT
        )

    if env_file:
        logger.debug(f"Loading environment from: {env_file}")
        load_dotenv(env_file, override=True)
    else:
        load_dotenv(override=True)

    click_ctx = click.get_current_context(silent=True)

    # Transport
    final_transport = os.getenv("TRANSPORT", "stdio").lower()
    if click_ctx and was_option_provided(click_ctx, "transport"):
        final_transport = transport
    if final_transport not in ["stdio", "sse", "streamable-http"]:
        logger.warning(f"Invalid transport '{final_transport}', using 'stdio'")
        final_transport = "stdio"

    # Port
    final_port = 9000
    if os.getenv("PORT") and os.getenv("PORT").isdigit():
        final_port = int(os.getenv("PORT"))
    if click_ctx and was_option_provided(click_ctx, "port"):
        final_port = port

    # Host
    final_host = os.getenv("HOST", "0.0.0.0")  # noqa: S104
    if click_ctx and was_option_provided(click_ctx, "host"):
        final_host = host

    # Path
    final_path: str | None = os.getenv("STREAMABLE_HTTP_PATH", None)
    if click_ctx and was_option_provided(click_ctx, "path"):
        final_path = path

    # Set environment variables
    if click_ctx:
        if was_option_provided(click_ctx, "enabled_tools") and enabled_tools:
            os.environ["ENABLED_TOOLS"] = enabled_tools
        if was_option_provided(click_ctx, "confluence_url") and confluence_url:
            os.environ["CONFLUENCE_URL"] = confluence_url
        if was_option_provided(click_ctx, "confluence_username") and confluence_username:
            os.environ["CONFLUENCE_USERNAME"] = confluence_username
        if was_option_provided(click_ctx, "confluence_token") and confluence_token:
            os.environ["CONFLUENCE_API_TOKEN"] = confluence_token
        if was_option_provided(click_ctx, "confluence_personal_token") and confluence_personal_token:
            os.environ["CONFLUENCE_PERSONAL_TOKEN"] = confluence_personal_token
        if was_option_provided(click_ctx, "read_only"):
            os.environ["READ_ONLY_MODE"] = str(read_only).lower()
        if was_option_provided(click_ctx, "confluence_ssl_verify"):
            os.environ["CONFLUENCE_SSL_VERIFY"] = str(confluence_ssl_verify).lower()
        if was_option_provided(click_ctx, "confluence_spaces_filter") and confluence_spaces_filter:
            os.environ["CONFLUENCE_SPACES_FILTER"] = confluence_spaces_filter
        if was_option_provided(click_ctx, "locale"):
            os.environ["MCP_LOCALE"] = locale

    from confluence_mcp.server import confluence_mcp

    run_kwargs: dict = {"transport": final_transport}

    if final_transport == "stdio":
        logger.info("Starting server with STDIO transport")
    elif final_transport in ["sse", "streamable-http"]:
        run_kwargs["host"] = final_host
        run_kwargs["port"] = final_port
        run_kwargs["log_level"] = logging.getLevelName(current_logging_level).lower()

        if final_path is not None:
            run_kwargs["path"] = final_path

        log_display_path = final_path or ("/sse" if final_transport == "sse" else "/mcp")

        logger.info(
            f"Starting server with {final_transport.upper()} transport "
            f"on http://{final_host}:{final_port}{log_display_path}"
        )

    setup_signal_handlers()

    try:
        asyncio.run(confluence_mcp.run_async(**run_kwargs))
    except (KeyboardInterrupt, SystemExit) as e:
        logger.info(f"Server shutdown: {type(e).__name__}")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        ensure_clean_exit()


__all__ = ["main", "__version__"]

if __name__ == "__main__":
    main()
