"""Spider for crawling philosopher quotes from Wikiquote."""

import re
import scrapy

from src.crawlers.items import QuoteItem
from src.db.queries import get_enabled_sources

# Philosopher pages to crawl
PHILOSOPHERS = {
    # Greek
    "Socrates": "greek",
    "Plato": "greek",
    "Aristotle": "greek",
    "Heraclitus": "greek",
    "Epicurus": "greek",
    "Diogenes_of_Sinope": "greek",
    # Roman/Stoic
    "Marcus_Aurelius": "roman",
    "Seneca_the_Younger": "roman",
    "Epictetus": "roman",
    "Cicero": "roman",
    # Chinese
    "Confucius": "chinese",
    "Laozi": "chinese",
    "Zhuangzi": "chinese",
    "Sun_Tzu": "chinese",
    # Persian
    "Rumi": "persian",
    "Omar_Khayyam": "persian",
}

# Sections to skip (matched as substrings, case-insensitive)
SKIP_SECTIONS = {
    "misattributed",
    "disputed",
    "quotes about",
    "about ",
    "see also",
    "external links",
    "references",
    "source unknown",
    "unsourced",
    "apocryphal",
    "wrongly attributed",
    "doubtful",
    "contested",
}


class WikiquoteSpider(scrapy.Spider):
    """Spider for Wikiquote philosopher pages."""

    name = "wikiquote"
    allowed_domains = ["en.wikiquote.org"]

    def __init__(self, philosopher=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.philosopher = philosopher
        self.source_id = None
        self.base_url = None
        self._load_source()

    def _load_source(self):
        """Load source config from database."""
        sources = get_enabled_sources()
        for source in sources:
            if source["spider_name"] == self.name:
                self.source_id = source["id"]
                self.base_url = source["base_url"]
                break

    def start_requests(self):
        """Generate requests for philosopher pages."""
        if not self.base_url:
            self.logger.error("No source configured for wikiquote spider")
            return

        # If specific philosopher requested, crawl only that one
        if self.philosopher:
            philosophers = {self.philosopher: PHILOSOPHERS.get(self.philosopher, "unknown")}
        else:
            philosophers = PHILOSOPHERS

        for name, origin in philosophers.items():
            url = f"{self.base_url}{name}"
            yield scrapy.Request(
                url,
                callback=self.parse,
                meta={"author": name.replace("_", " "), "author_origin": origin},
            )

    def parse(self, response):
        """Parse a Wikiquote philosopher page."""
        author = response.meta["author"]
        author_origin = response.meta["author_origin"]

        # Handle display names
        display_names = {
            "Seneca the Younger": "Seneca",
            "Diogenes of Sinope": "Diogenes",
        }
        author = display_names.get(author, author)

        self.logger.info(f"Parsing quotes for {author}")

        # Track current section
        current_section = "sourced"
        skip_current = False

        # Process content elements in order
        content = response.css("div.mw-parser-output")

        for element in content.css("h2, h3, ul"):
            # Check if this is a section header (h2 or h3)
            if element.root.tag in ("h2", "h3"):
                # Try new format (text directly in h2) or old format (mw-headline span)
                section_text = element.css(".mw-headline::text").get() or element.css("::text").get()
                if section_text:
                    current_section = section_text.strip().lower()
                    skip_current = any(skip in current_section for skip in SKIP_SECTIONS)
                    if skip_current:
                        self.logger.info(f"Skipping section: {section_text}")
                continue

            # Skip quotes from unwanted sections
            if skip_current:
                continue

            # Process quote list items (direct children only)
            for li in element.xpath("./li"):
                quote_text = self._extract_quote_text(li)
                if not quote_text:
                    continue

                # Extract attribution from nested list
                work = self._extract_attribution(li)

                yield QuoteItem(
                    text=quote_text,
                    author=author,
                    author_origin=author_origin,
                    work=work,
                    source_url=response.url,
                    source_id=self.source_id,
                )

    def _extract_quote_text(self, li):
        """Extract quote text from a list item, excluding nested content."""
        # Get all text content
        texts = li.xpath("./text()").getall()

        # Also get text from direct child elements (not nested ul)
        for child in li.xpath("./*[not(self::ul)]"):
            child_texts = child.xpath(".//text()").getall()
            texts.extend(child_texts)

        # Join and clean
        text = " ".join(t.strip() for t in texts if t.strip())
        text = self._clean_text(text)

        return text

    def _extract_attribution(self, li):
        """Extract attribution from nested list."""
        nested = li.css("ul li::text").get()
        if nested:
            return self._clean_text(nested)
        return None

    def _clean_text(self, text):
        """Clean up extracted text."""
        # Remove citation markers like [1], [2], etc.
        text = re.sub(r"\[\d+\]", "", text)
        # Remove edit links
        text = re.sub(r"\[edit\]", "", text)
        # Normalize whitespace
        text = re.sub(r"\s+", " ", text)
        return text.strip()
