"""Mock comments for Confluence pages."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class MockComment:
    """Represents a page comment."""

    id: str
    page_id: str
    content: str
    author_id: str
    created_at: str = "2024-12-15T10:00:00.000Z"

    def to_api_response(self) -> dict:
        from .users import get_user_by_id

        author = get_user_by_id(self.author_id)
        return {
            "id": self.id,
            "type": "comment",
            "body": {
                "view": {"value": self.content},
                "storage": {"value": self.content},
            },
            "version": {
                "when": self.created_at,
                "by": author.to_api_response() if author else None,
            },
            "author": author.to_api_response() if author else None,
        }


COMMENTS = {
    "dev_002": [
        MockComment(
            id="cmt_001",
            page_id="dev_002",
            content="Great documentation! Can we add more examples for error handling?",
            author_id="dev003",
            created_at="2024-12-10T14:30:00.000Z",
        ),
        MockComment(
            id="cmt_002",
            page_id="dev_002",
            content="@Can Demir Added error examples in section 3.",
            author_id="dev002",
            created_at="2024-12-11T09:15:00.000Z",
        ),
    ],
    "eng_002": [
        MockComment(
            id="cmt_003",
            page_id="eng_002",
            content="Should we add the new fraud detection service to the diagram?",
            author_id="dev001",
            created_at="2024-12-12T11:00:00.000Z",
        ),
    ],
    "pub_003": [
        MockComment(
            id="cmt_004",
            page_id="pub_003",
            content="Will VPN be available during maintenance?",
            author_id="new001",
            created_at="2024-12-16T08:00:00.000Z",
        ),
        MockComment(
            id="cmt_005",
            page_id="pub_003",
            content="@Yeni Çalışan No, VPN will be down. Please plan accordingly.",
            author_id="dev001",
            created_at="2024-12-16T09:30:00.000Z",
        ),
    ],
}


def get_comments_for_page(page_id: str) -> list[dict]:
    """Get all comments for a page."""
    comments = COMMENTS.get(page_id, [])
    return [c.to_api_response() for c in comments]
