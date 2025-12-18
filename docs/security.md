# Security Guide

This document describes the security features and best practices for Confluence MCP Server.

## Authentication

### Per-User Authentication

Every user must authenticate with their own credentials. The server does not store or share credentials.

**Supported Methods:**

1. **Personal Access Token (PAT)** - Server/Data Center
   ```
   Authorization: Token YOUR_PERSONAL_ACCESS_TOKEN
   ```

2. **OAuth Bearer Token** - Cloud
   ```
   Authorization: Bearer YOUR_OAUTH_TOKEN
   ```

### Token Security

- Tokens are never logged (except masked versions for debugging)
- Tokens are validated on every request
- Failed authentication is logged for security monitoring

## Authorization

### Confluence Native Permissions

The server uses the user's token for all Confluence API calls. This means:

- Users can only access content they're authorized for in Confluence
- Space permissions are respected
- Page-level restrictions are enforced
- Personal spaces are protected

### Additional Controls

**Space Filtering:**
```bash
CONFLUENCE_SPACES_FILTER=PUBLIC,DOCS,WIKI
```
Only allows access to specified spaces.

**Read-Only Mode:**
```bash
READ_ONLY_MODE=true
```
Disables all write operations (create, update, delete).

**Tool Filtering:**
```bash
ENABLED_TOOLS=confluence_search,confluence_get_page
```
Only enables specified tools.

### Permission Pre-Check

Optional explicit permission validation before operations:

```bash
PERMISSION_PRECHECK_ENABLED=true
```

This provides:
- Better error messages
- Audit logging before access attempts
- Reduced load for unauthorized requests

## Audit Logging

### Log Format

Logs are in JSON Lines format, compatible with SIEM systems:

```json
{
  "timestamp": "2025-01-15T10:30:45.123Z",
  "request_id": "req_abc123",
  "user_id": "user123",
  "user_email": "u***r@example.com",
  "action": "page_read",
  "status": "success",
  "resource_type": "page",
  "resource_id": "123456",
  "space_key": "DEV",
  "duration_ms": 234,
  "permission_check_result": true,
  "sensitive_content": false
}
```

### What's Logged

- All tool invocations
- Permission denials
- Authentication failures
- Errors
- Sensitive content detection

### Configuration

```bash
AUDIT_ENABLED=true
AUDIT_LOG_PATH=/var/log/confluence-mcp/audit.jsonl
REDACT_SENSITIVE_IN_LOGS=true
```

## Sensitive Content Detection

### Detected Patterns

| Category | Examples |
|----------|----------|
| PII | National IDs, Email addresses, Phone numbers |
| Financial | Credit cards, IBANs, CVV |
| Credentials | Passwords, API keys, Tokens, Private keys |
| Internal | Confidential markers, Restricted labels |

### Configuration

```bash
SENSITIVE_CONTENT_DETECTION=true
REDACT_SENSITIVE_IN_LOGS=true
```

### Behavior

- Sensitive content is detected but not blocked
- Matches are logged in audit log
- Content can be redacted before logging

## Network Security

### TLS Configuration

Always use TLS in production:

```nginx
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256;
ssl_prefer_server_ciphers on;
```

### Security Headers

The NGINX configuration includes:
- `Strict-Transport-Security`
- `X-Content-Type-Options`
- `X-Frame-Options`
- `X-XSS-Protection`
- `Referrer-Policy`

### Rate Limiting

```nginx
limit_req_zone $binary_remote_addr zone=mcp_limit:10m rate=10r/s;
limit_conn_zone $binary_remote_addr zone=mcp_conn:10m;
```

## Container Security

### Non-Root User

The container runs as a non-root user:

```dockerfile
RUN groupadd -r mcp && useradd -r -g mcp mcp
USER mcp
```

### Kubernetes Security Context

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 1000
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop:
      - ALL
```

## Best Practices

1. **Use Personal Access Tokens** - More secure than shared credentials
2. **Enable Audit Logging** - For compliance and security monitoring
3. **Use TLS** - Always in production
4. **Apply Space Filtering** - Limit access to necessary spaces
5. **Use Read-Only Mode** - If write operations aren't needed
6. **Rotate Tokens Regularly** - Follow your organization's policy
7. **Monitor Audit Logs** - Set up alerts for suspicious activity
8. **Keep Updated** - Apply security patches promptly
