# Setup Guide

This guide covers the setup process for Confluence MCP Server in various environments.

## Prerequisites

- Python 3.11 or higher
- Access to a Confluence instance (Cloud, Server, or Data Center)
- Personal Access Token or API Token

## Creating a Personal Access Token

### Confluence Server/Data Center (7.9+)

1. Go to your profile settings
2. Navigate to **Personal Access Tokens**
3. Click **Create token**
4. Give it a descriptive name
5. Copy the token immediately (it won't be shown again)

### Confluence Cloud

1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Click **Create API token**
3. Give it a descriptive name
4. Copy the token

## Installation Methods

### Method 1: Docker (Recommended)

```bash
# Pull or build the image
docker build -t confluence-mcp-server .

# Run
docker run -d \
  -p 9000:9000 \
  -e CONFLUENCE_URL=https://confluence.example.com \
  -e CONFLUENCE_PERSONAL_TOKEN=your-token \
  confluence-mcp-server
```

### Method 2: Python Package

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install
pip install -e .

# Run
confluence-mcp --transport sse --port 9000
```

### Method 3: Docker Compose (Production)

```bash
cd deployment/docker
cp .env.example .env
# Edit .env with your settings
docker-compose up -d
```

## Connecting from Claude

### Claude Desktop

Add to your MCP configuration:

```json
{
  "mcpServers": {
    "confluence": {
      "url": "https://mcp.example.com/sse",
      "headers": {
        "Authorization": "Token YOUR_PAT"
      }
    }
  }
}
```

### Claude Web (Teams/Enterprise)

1. Go to Integrations → Add MCP Server
2. Enter the server URL
3. Authenticate when prompted

## Verification

Test the connection:

```bash
curl -X POST https://mcp.example.com/mcp \
  -H "Authorization: Token YOUR_PAT" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

## Troubleshooting

### Connection Refused

- Check if the server is running: `docker ps` or `ps aux | grep confluence`
- Verify the port is open: `netstat -tlnp | grep 9000`

### Authentication Failed

- Verify your token is correct
- Check if the token has expired
- Ensure you're using the correct format (`Token` for PAT, `Bearer` for OAuth)

### Permission Denied

- The user may not have access to the requested content
- Check Confluence space and page permissions
- Review the audit log for details

### SSL Errors

For self-signed certificates:
```bash
export CONFLUENCE_SSL_VERIFY=false
```

Or in Docker:
```yaml
environment:
  - CONFLUENCE_SSL_VERIFY=false
```
