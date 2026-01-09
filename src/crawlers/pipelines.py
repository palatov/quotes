"""Scrapy pipelines for storing quotes in PostgreSQL."""

import logging

from src.db.queries import insert_quote, create_crawl_run, update_crawl_run
from src.utils.normalize import normalize_text, compute_hash

logger = logging.getLogger(__name__)

# Quote length limits
MIN_QUOTE_LENGTH = 20
MAX_QUOTE_LENGTH = 1000


class PostgresPipeline:
    """Pipeline for storing quotes in PostgreSQL with deduplication."""

    def __init__(self):
        self.items_found = 0
        self.items_inserted = 0
        self.crawl_run_id = None
        self.source_id = None

    def open_spider(self, spider):
        """Initialize crawl run tracking."""
        self.source_id = getattr(spider, "source_id", None)
        if self.source_id:
            self.crawl_run_id = create_crawl_run(self.source_id)
            logger.info(f"Started crawl run {self.crawl_run_id} for source {self.source_id}")

    def close_spider(self, spider):
        """Finalize crawl run with stats."""
        if self.crawl_run_id:
            update_crawl_run(
                run_id=self.crawl_run_id,
                status="completed",
                items_found=self.items_found,
                items_inserted=self.items_inserted,
            )
            logger.info(
                f"Crawl run {self.crawl_run_id} completed: "
                f"{self.items_inserted}/{self.items_found} quotes inserted"
            )

    def process_item(self, item, spider):
        """Process and store a quote item."""
        text = item.get("text", "").strip()

        # Filter by length
        if len(text) < MIN_QUOTE_LENGTH:
            logger.debug(f"Skipping short quote: {text[:50]}...")
            return item
        if len(text) > MAX_QUOTE_LENGTH:
            logger.debug(f"Skipping long quote: {text[:50]}...")
            return item

        self.items_found += 1

        # Normalize and hash
        text_normalized = normalize_text(text)
        content_hash = compute_hash(text_normalized)

        # Build quote record (truncate fields to match DB constraints)
        work = item.get("work")
        if work and len(work) > 255:
            work = work[:252] + "..."

        quote = {
            "text": text,
            "text_normalized": text_normalized,
            "content_hash": content_hash,
            "author": item.get("author"),
            "author_origin": item.get("author_origin"),
            "work": work,
            "source_id": item.get("source_id") or self.source_id,
            "source_url": item.get("source_url"),
        }

        # Insert with deduplication
        if insert_quote(quote):
            self.items_inserted += 1
            logger.debug(f"Inserted quote by {quote['author']}: {text[:50]}...")
        else:
            logger.debug(f"Duplicate quote skipped: {text[:50]}...")

        return item
