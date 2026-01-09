"""Scrapy items for quotes crawler."""

import scrapy


class QuoteItem(scrapy.Item):
    """A quote extracted from a source."""

    text = scrapy.Field()  # Raw quote text
    author = scrapy.Field()  # Philosopher name
    author_origin = scrapy.Field()  # greek/roman/chinese/persian
    work = scrapy.Field()  # Source work (if available)
    source_url = scrapy.Field()  # URL crawled from
    source_id = scrapy.Field()  # FK to sources table
