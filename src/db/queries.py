"""Database queries for quotes, sources, and crawl runs."""

from typing import Optional
from src.db.connection import get_connection


def insert_quote(quote: dict) -> bool:
    """
    Insert a quote into the database.
    Returns True if inserted, False if duplicate (already exists).
    """
    with get_connection() as conn:
        result = conn.execute("""
            INSERT INTO quotes (
                text, text_normalized, content_hash,
                author, author_origin, work,
                source_id, source_url
            )
            VALUES (
                %(text)s, %(text_normalized)s, %(content_hash)s,
                %(author)s, %(author_origin)s, %(work)s,
                %(source_id)s, %(source_url)s
            )
            ON CONFLICT (content_hash) DO NOTHING
            RETURNING id
        """, quote)
        conn.commit()
        return result.rowcount > 0


def get_next_quote_to_post() -> Optional[dict]:
    """
    Get the next quote to post.
    Prioritizes unposted quotes, then oldest posted.
    """
    with get_connection() as conn:
        result = conn.execute("""
            SELECT id, text, author, author_origin, work
            FROM quotes
            WHERE last_posted_at IS NULL
               OR last_posted_at < NOW() - INTERVAL '30 days'
            ORDER BY last_posted_at NULLS FIRST, random()
            LIMIT 1
        """)
        row = result.fetchone()
        return dict(row) if row else None


def mark_quote_posted(quote_id: int) -> None:
    """Update last_posted_at timestamp for a quote."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE quotes SET last_posted_at = NOW() WHERE id = %s",
            (quote_id,)
        )
        conn.commit()


def get_enabled_sources() -> list[dict]:
    """Get all enabled sources for crawling."""
    with get_connection() as conn:
        result = conn.execute("""
            SELECT id, name, base_url, spider_name, type, crawl_interval_hours
            FROM sources
            WHERE enabled = true
        """)
        return [dict(row) for row in result.fetchall()]


def create_crawl_run(source_id: int) -> int:
    """Create a new crawl run record, returns the run ID."""
    with get_connection() as conn:
        result = conn.execute("""
            INSERT INTO crawl_runs (source_id, status)
            VALUES (%s, 'running')
            RETURNING id
        """, (source_id,))
        conn.commit()
        return result.fetchone()["id"]


def update_crawl_run(
    run_id: int,
    status: str,
    items_found: int = 0,
    items_inserted: int = 0,
    error: Optional[str] = None
) -> None:
    """Update a crawl run with results."""
    with get_connection() as conn:
        conn.execute("""
            UPDATE crawl_runs
            SET finished_at = NOW(),
                status = %s,
                items_found = %s,
                items_inserted = %s,
                error = %s
            WHERE id = %s
        """, (status, items_found, items_inserted, error, run_id))
        conn.commit()
