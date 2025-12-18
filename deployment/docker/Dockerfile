# Confluence MCP Server - Enterprise Edition
# Multi-stage build for optimized image size

# Build stage
FROM python:3.11-slim as builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY pyproject.toml .
COPY src/ src/

# Create virtual environment and install dependencies
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

# Production stage
FROM python:3.11-slim

LABEL maintainer="Enterprise MCP Team"
LABEL description="Confluence MCP Server - Enterprise Edition"
LABEL version="1.0.0"

# Create non-root user for security
RUN groupadd -r mcp && useradd -r -g mcp mcp

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY --from=builder /build/src/confluence_mcp /app/confluence_mcp

# Create log directory
RUN mkdir -p /var/log/confluence-mcp && \
    chown -R mcp:mcp /var/log/confluence-mcp

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TRANSPORT=sse \
    HOST=0.0.0.0 \
    PORT=9000 \
    LOG_LEVEL=INFO \
    AUDIT_LOG_PATH=/var/log/confluence-mcp/audit.jsonl \
    AUDIT_ENABLED=true

# Switch to non-root user
USER mcp

# Expose port
EXPOSE 9000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:9000/healthz')" || exit 1

# Run the server
ENTRYPOINT ["python", "-m", "confluence_mcp"]
CMD ["--transport", "sse", "--port", "9000"]
