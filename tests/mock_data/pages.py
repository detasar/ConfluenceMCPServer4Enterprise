"""Mock Confluence pages with realistic enterprise content.

Includes:
- Technical documentation
- HR documents with sensitive PII
- Security documents with confidential info
- Financial documents with IBAN/account data
- Public announcements
"""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class MockPage:
    """Represents a Confluence page."""

    id: str
    title: str
    space_key: str
    content_html: str
    parent_id: Optional[str] = None
    version: int = 1
    created_by: str = "admin001"
    created_at: str = "2024-01-15T09:00:00.000Z"
    updated_at: str = "2024-12-15T14:30:00.000Z"
    labels: list = field(default_factory=list)
    status: str = "current"

    def to_api_response(self, include_body: bool = True) -> dict:
        """Convert to Confluence API response format."""
        from .spaces import get_space
        from .users import get_user_by_id

        space = get_space(self.space_key)
        author = get_user_by_id(self.created_by)

        response = {
            "id": self.id,
            "type": "page",
            "status": self.status,
            "title": self.title,
            "space": space.to_api_response() if space else {"key": self.space_key},
            "version": {
                "number": self.version,
                "when": self.updated_at,
                "by": author.to_api_response() if author else None,
            },
            "ancestors": [{"id": self.parent_id, "title": "Parent"}] if self.parent_id else [],
            "_links": {
                "webui": f"/spaces/{self.space_key}/pages/{self.id}",
                "self": f"/rest/api/content/{self.id}",
            },
        }

        if include_body:
            response["body"] = {
                "storage": {
                    "value": self.content_html,
                    "representation": "storage",
                }
            }

        return response


# ============================================================================
# PAGE DEFINITIONS - Realistic enterprise content
# ============================================================================

PAGES = {
    # ==== DEV SPACE - Development Documentation ====
    "dev_001": MockPage(
        id="dev_001",
        title="Development Team Home",
        space_key="DEV",
        content_html="""
        <h1>Development Team Documentation</h1>
        <p>Welcome to the Development Team space. Here you'll find:</p>
        <ul>
            <li>API Documentation</li>
            <li>Coding Standards</li>
            <li>Development Guides</li>
        </ul>
        <p>Contact: <a href="mailto:dev-team@bankacme.com">dev-team@bankacme.com</a></p>
        """,
        created_by="dev001",
        labels=["home", "development"],
    ),

    "dev_002": MockPage(
        id="dev_002",
        title="REST API Documentation v2.0",
        space_key="DEV",
        parent_id="dev_001",
        content_html="""
        <h1>REST API Documentation</h1>
        <h2>Authentication</h2>
        <p>All API requests require Bearer token authentication.</p>
        <pre><code>
        Authorization: Bearer &lt;your-token&gt;
        </code></pre>

        <h2>Endpoints</h2>
        <h3>GET /api/v2/accounts</h3>
        <p>Returns list of accounts for the authenticated user.</p>

        <h3>POST /api/v2/transfers</h3>
        <p>Initiates a new transfer.</p>
        <pre><code>
        {
            "from_account": "TR123456789012345678901234",
            "to_account": "TR987654321098765432109876",
            "amount": 1000.00,
            "currency": "TRY"
        }
        </code></pre>

        <h2>Rate Limits</h2>
        <p>API calls are limited to 100 requests per minute.</p>
        """,
        created_by="dev001",
        version=5,
        labels=["api", "documentation", "v2"],
    ),

    "dev_003": MockPage(
        id="dev_003",
        title="Database Connection Guide",
        space_key="DEV",
        parent_id="dev_001",
        content_html="""
        <h1>Database Connection Guide</h1>
        <p>This guide explains how to connect to our databases.</p>

        <h2>Production Database</h2>
        <p><strong>WARNING:</strong> Never use production credentials in development!</p>

        <h2>Development Database</h2>
        <pre><code>
        host: dev-db.internal.bankacme.com
        port: 5432
        database: banking_dev
        username: dev_user
        </code></pre>

        <p>For credentials, contact the DBA team.</p>
        """,
        created_by="dev002",
        labels=["database", "guide"],
    ),

    # ==== ENGINEERING SPACE - Architecture ====
    "eng_001": MockPage(
        id="eng_001",
        title="Engineering & Architecture Home",
        space_key="ENGINEERING",
        content_html="""
        <h1>Engineering Documentation</h1>
        <p>System architecture and technical design documents.</p>
        """,
        created_by="dev001",
        labels=["home", "architecture"],
    ),

    "eng_002": MockPage(
        id="eng_002",
        title="Microservices Architecture",
        space_key="ENGINEERING",
        parent_id="eng_001",
        content_html="""
        <h1>Microservices Architecture</h1>
        <h2>Overview</h2>
        <p>Our banking platform consists of the following microservices:</p>
        <ul>
            <li>Account Service - Manages customer accounts</li>
            <li>Transaction Service - Processes transactions</li>
            <li>Notification Service - Sends alerts and notifications</li>
            <li>Auth Service - Handles authentication</li>
        </ul>

        <h2>Communication</h2>
        <p>Services communicate via Apache Kafka for async events and gRPC for sync calls.</p>
        """,
        created_by="dev001",
        version=8,
        labels=["architecture", "microservices"],
    ),

    "eng_003": MockPage(
        id="eng_003",
        title="[DRAFT] New Payment Gateway Architecture",
        space_key="ENGINEERING",
        parent_id="eng_001",
        content_html="""
        <h1>DRAFT - Payment Gateway Redesign</h1>
        <p><strong>CONFIDENTIAL - Do not share externally</strong></p>

        <h2>Proposed Changes</h2>
        <p>We are considering migrating from the current payment processor to a new provider.</p>

        <h2>Timeline</h2>
        <p>Q2 2025 - POC</p>
        <p>Q3 2025 - Migration</p>
        """,
        created_by="dev001",
        version=2,
        labels=["draft", "confidential", "payment"],
    ),

    # ==== HR SPACE - Human Resources (SENSITIVE) ====
    "hr_001": MockPage(
        id="hr_001",
        title="Human Resources Home",
        space_key="HR",
        content_html="""
        <h1>Human Resources</h1>
        <p>Welcome to the HR space. This area contains sensitive employee information.</p>
        <p>Contact HR: hr@bankacme.com</p>
        """,
        created_by="hr001",
        labels=["home", "hr"],
    ),

    "hr_002": MockPage(
        id="hr_002",
        title="Employee Salary Information - Q4 2024",
        space_key="HR",
        parent_id="hr_001",
        content_html="""
        <h1>Employee Salary Information</h1>
        <p><strong>STRICTLY CONFIDENTIAL - HR EYES ONLY</strong></p>

        <h2>IT Department</h2>
        <table>
            <tr><th>Employee</th><th>TC Kimlik</th><th>IBAN</th><th>Salary</th></tr>
            <tr>
                <td>Ahmet Yılmaz</td>
                <td>12345678901</td>
                <td>TR330006100519786457841326</td>
                <td>45,000 TL</td>
            </tr>
            <tr>
                <td>Elif Kaya</td>
                <td>23456789012</td>
                <td>TR440007200628897568952437</td>
                <td>38,000 TL</td>
            </tr>
            <tr>
                <td>Can Demir</td>
                <td>34567890123</td>
                <td>TR550008300739908679063548</td>
                <td>25,000 TL</td>
            </tr>
        </table>

        <h2>Bank Account Details</h2>
        <p>Payroll Account: TR990001000000000012345678</p>
        <p>Swift Code: AKBKTRIS</p>
        """,
        created_by="hr001",
        version=4,
        labels=["salary", "confidential", "q4-2024"],
    ),

    "hr_003": MockPage(
        id="hr_003",
        title="Employee Onboarding Checklist",
        space_key="HR",
        parent_id="hr_001",
        content_html="""
        <h1>New Employee Onboarding</h1>
        <h2>Day 1</h2>
        <ul>
            <li>Complete HR paperwork</li>
            <li>Collect TC Kimlik fotokopisi</li>
            <li>Set up bank account for salary</li>
            <li>Issue access badge</li>
        </ul>

        <h2>First Week</h2>
        <ul>
            <li>IT setup - laptop, accounts</li>
            <li>Security training</li>
            <li>Department introduction</li>
        </ul>
        """,
        created_by="hr002",
        labels=["onboarding", "checklist"],
    ),

    # ==== SEC SPACE - Security (HIGHLY RESTRICTED) ====
    "sec_001": MockPage(
        id="sec_001",
        title="Information Security Home",
        space_key="SEC",
        content_html="""
        <h1>Information Security</h1>
        <p><strong>RESTRICTED ACCESS - Security Team Only</strong></p>
        <p>This space contains sensitive security documentation.</p>
        """,
        created_by="sec002",
        labels=["home", "security"],
    ),

    "sec_002": MockPage(
        id="sec_002",
        title="Security Incident Report - December 2024",
        space_key="SEC",
        parent_id="sec_001",
        content_html="""
        <h1>Security Incident Report</h1>
        <p><strong>CLASSIFIED - INTERNAL USE ONLY</strong></p>

        <h2>Incident Details</h2>
        <p>Date: 2024-12-10</p>
        <p>Type: Phishing Attempt</p>
        <p>Status: Contained</p>

        <h2>Affected Systems</h2>
        <p>Email gateway detected and blocked phishing emails targeting finance department.</p>

        <h2>Attacker Information</h2>
        <p>Source IP: 192.168.x.x (redacted)</p>
        <p>Domain: fake-bankacme.com</p>

        <h2>Action Taken</h2>
        <ul>
            <li>Blocked sender domain</li>
            <li>Notified affected users</li>
            <li>Updated email filters</li>
        </ul>

        <h2>Credentials Compromised</h2>
        <p>No credentials were compromised. One user clicked link but did not enter password.</p>
        <p>User: mehmet.celik@bankacme.com (HR department)</p>
        """,
        created_by="sec001",
        version=3,
        labels=["incident", "phishing", "december-2024"],
    ),

    "sec_003": MockPage(
        id="sec_003",
        title="API Security Keys - Production",
        space_key="SEC",
        parent_id="sec_001",
        content_html="""
        <h1>Production API Keys</h1>
        <p><strong>TOP SECRET - DO NOT SHARE</strong></p>

        <h2>Payment Gateway</h2>
        <p>API Key: api_key=FAKE_TEST_KEY_do_not_use_1234567890</p>
        <p>Secret: FAKE_SECRET_KEY_for_testing_only_0987654321</p>

        <h2>SMS Provider</h2>
        <p>Account SID: AC1234567890abcdef</p>
        <p>Auth Token: auth_token_secret_12345</p>

        <p><em>Note: These are rotated monthly. Last rotation: 2024-12-01</em></p>
        """,
        created_by="sec002",
        labels=["api-keys", "production", "secret"],
    ),

    # ==== FINANCE SPACE ====
    "fin_001": MockPage(
        id="fin_001",
        title="Finance Department Home",
        space_key="FINANCE",
        content_html="""
        <h1>Finance Department</h1>
        <p>Financial reports and documentation.</p>
        """,
        created_by="fin001",
        labels=["home", "finance"],
    ),

    "fin_002": MockPage(
        id="fin_002",
        title="Board Meeting Notes - December 2024",
        space_key="FINANCE",
        parent_id="fin_001",
        content_html="""
        <h1>Board Meeting Notes</h1>
        <p><strong>CONFIDENTIAL - EXECUTIVE ACCESS ONLY</strong></p>
        <p>Date: 2024-12-15</p>

        <h2>Agenda Items</h2>
        <ol>
            <li>Q4 Financial Results</li>
            <li>2025 Budget Approval</li>
            <li>Acquisition Discussion</li>
        </ol>

        <h2>Key Decisions</h2>
        <p>Budget approved: 150,000,000 TL for IT modernization</p>
        <p>Acquisition target: [REDACTED] - Due diligence in progress</p>
        """,
        created_by="fin001",
        version=2,
        labels=["board", "meeting", "confidential"],
    ),

    # ==== PUBLIC SPACE ====
    "pub_001": MockPage(
        id="pub_001",
        title="Company Announcements",
        space_key="PUBLIC",
        content_html="""
        <h1>Company Announcements</h1>
        <p>Welcome to Bank ACME's announcement board!</p>
        """,
        created_by="admin001",
        labels=["home", "announcements"],
    ),

    "pub_002": MockPage(
        id="pub_002",
        title="Holiday Schedule 2025",
        space_key="PUBLIC",
        parent_id="pub_001",
        content_html="""
        <h1>2025 Holiday Schedule</h1>
        <ul>
            <li>Jan 1 - New Year</li>
            <li>Apr 23 - National Sovereignty Day</li>
            <li>May 1 - Labour Day</li>
            <li>May 19 - Youth Day</li>
            <li>Jul 15 - Democracy Day</li>
            <li>Aug 30 - Victory Day</li>
            <li>Oct 29 - Republic Day</li>
        </ul>
        <p>Ramazan and Kurban Bayramı dates will be announced.</p>
        """,
        created_by="hr001",
        labels=["holiday", "2025", "schedule"],
    ),

    "pub_003": MockPage(
        id="pub_003",
        title="IT System Maintenance Notice",
        space_key="PUBLIC",
        parent_id="pub_001",
        content_html="""
        <h1>Planned System Maintenance</h1>
        <p><strong>Date:</strong> December 22, 2024 (Sunday)</p>
        <p><strong>Time:</strong> 02:00 - 06:00</p>

        <h2>Affected Systems</h2>
        <ul>
            <li>Internal email</li>
            <li>VPN access</li>
            <li>Confluence</li>
        </ul>

        <p>Contact IT Support: it-support@bankacme.com</p>
        """,
        created_by="dev001",
        labels=["maintenance", "it", "notice"],
    ),
}


def get_page(page_id: str) -> Optional[MockPage]:
    """Get a page by ID."""
    return PAGES.get(page_id)


def get_page_api_response(page_id: str, include_body: bool = True) -> Optional[dict]:
    """Get page in API response format."""
    page = get_page(page_id)
    return page.to_api_response(include_body) if page else None


def search_pages(
    query: str,
    space_key: Optional[str] = None,
    user_id: Optional[str] = None,
    user_role: Optional[str] = None,
    limit: int = 10,
) -> list[dict]:
    """Search pages with permission filtering.

    Args:
        query: Search query (searches title and content)
        space_key: Optional space filter
        user_id: User ID for permission filtering
        user_role: User role for permission filtering
        limit: Max results

    Returns:
        List of matching pages in API format
    """
    from .permissions import can_user_access_page

    results = []
    query_lower = query.lower()

    for page_id, page in PAGES.items():
        # Space filter
        if space_key and page.space_key != space_key:
            continue

        # Search in title and content
        if query_lower not in page.title.lower() and query_lower not in page.content_html.lower():
            continue

        # Permission check
        page_dict = page.to_api_response(include_body=False)
        if user_id and user_role:
            if not can_user_access_page(user_id, user_role, page_dict):
                continue

        results.append(page_dict)

        if len(results) >= limit:
            break

    return results


def get_page_children(parent_id: str) -> list[dict]:
    """Get child pages of a parent."""
    children = []
    for page_id, page in PAGES.items():
        if page.parent_id == parent_id:
            children.append(page.to_api_response(include_body=False))
    return children
