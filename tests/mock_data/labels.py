"""Mock labels for Confluence pages."""

from .pages import PAGES


def get_labels_for_page(page_id: str) -> list[dict]:
    """Get labels for a page."""
    page = PAGES.get(page_id)
    if not page:
        return []

    return [
        {"name": label, "prefix": "global", "id": hash(label) % 10000}
        for label in page.labels
    ]
