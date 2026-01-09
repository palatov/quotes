"""Scrapy settings for quotes crawler."""

BOT_NAME = "quotes_crawler"

SPIDER_MODULES = ["src.crawlers.spiders"]
NEWSPIDER_MODULE = "src.crawlers.spiders"

# Crawl responsibly
ROBOTSTXT_OBEY = True
CONCURRENT_REQUESTS = 1
DOWNLOAD_DELAY = 2

# User agent
USER_AGENT = "QuotesBot/1.0 (+https://github.com/quotes-bot)"

# Pipelines
ITEM_PIPELINES = {
    "src.crawlers.pipelines.PostgresPipeline": 300,
}

# AutoThrottle
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 2
AUTOTHROTTLE_MAX_DELAY = 10
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0

# Logging
LOG_LEVEL = "INFO"

# Disable cookies (not needed)
COOKIES_ENABLED = False

# Request fingerprinting
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"
