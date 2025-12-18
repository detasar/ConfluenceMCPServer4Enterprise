# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.x     | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly:

1. **Do NOT** create a public GitHub issue
2. Send details to security@your-org.com
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

We will respond within 48 hours and work with you to address the issue.

## Security Features

This project includes:

- Per-user authentication (no shared credentials)
- Confluence native permission enforcement
- Audit logging (SIEM-compatible)
- Sensitive content detection
- TLS support
- Rate limiting
- Container security (non-root user)

See [docs/security.md](docs/security.md) for details.
