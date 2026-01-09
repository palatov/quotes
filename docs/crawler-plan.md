# Wikiquote Crawler Plan

## Overview

Scrapy spider to crawl philosopher quotes from Wikiquote and store them in PostgreSQL with deduplication.

## Target Pages

Based on seeded sources, we'll crawl these philosopher categories:

### Greek Philosophers
- Socrates: `https://en.wikiquote.org/wiki/Socrates`
- Plato: `https://en.wikiquote.org/wiki/Plato`
- Aristotle: `https://en.wikiquote.org/wiki/Aristotle`
- Heraclitus: `https://en.wikiquote.org/wiki/Heraclitus`
- Epicurus: `https://en.wikiquote.org/wiki/Epicurus`
- Diogenes: `https://en.wikiquote.org/wiki/Diogenes`

### Roman/Stoic Philosophers
- Marcus Aurelius: `https://en.wikiquote.org/wiki/Marcus_Aurelius`
- Seneca: `https://en.wikiquote.org/wiki/Seneca_the_Younger`
- Epictetus: `https://en.wikiquote.org/wiki/Epictetus`
- Cicero: `https://en.wikiquote.org/wiki/Cicero`

### Chinese Philosophers
- Confucius: `https://en.wikiquote.org/wiki/Confucius`
- Laozi: `https://en.wikiquote.org/wiki/Laozi`
- Zhuangzi: `https://en.wikiquote.org/wiki/Zhuangzi`
- Sun Tzu: `https://en.wikiquote.org/wiki/Sun_Tzu`

### Persian Philosophers/Poets
- Rumi: `https://en.wikiquote.org/wiki/Rumi`
- Omar Khayyam: `https://en.wikiquote.org/wiki/Omar_Khayyam`

---

## Wikiquote Page Structure

### HTML Layout
```
<div class="mw-parser-output">
  <h2>Sourced</h2>           <!-- Section header -->
  <ul>
    <li>                      <!-- Quote container -->
      "Quote text here..."
      <ul>
        <li>                  <!-- Attribution/source -->
          Book Name, Chapter 1
        </li>
      </ul>
    </li>
  </ul>
</div>
```

### Key Patterns
1. **Quotes** are in `<li>` elements inside `<ul>` lists
2. **Sections** are separated by `<h2>` headers (Sourced, Attributed, Misattributed, etc.)
3. **Attributions** appear as nested `<ul><li>` under the quote
4. **Author name** is derived from the page URL/title
5. **Skip sections**: "Misattributed", "Disputed", "About X" sections should be skipped

### Quote Selection Criteria
- Include: "Sourced", "Attributed", quotes sections
- Skip: "Misattributed", "Disputed", "Quotes about X"
- Min length: 20 characters (filter out fragments)
- Max length: 1000 characters (filter out passages)

---

## Project Structure

```
quotes/
├── scrapy.cfg                    # Scrapy project config (root level)
├── src/
│   └── crawlers/
│       ├── __init__.py
│       ├── settings.py           # Scrapy settings
│       ├── items.py              # QuoteItem definition
│       ├── pipelines.py          # PostgreSQL pipeline
│       └── spiders/
│           ├── __init__.py
│           └── wikiquote.py      # Wikiquote spider
```

---

## Step-by-Step Implementation

### Step 1: Create Scrapy Configuration

**File: `scrapy.cfg`** (project root)
- Points to settings module at `src.crawlers.settings`
- Standard Scrapy project config

### Step 2: Define Settings

**File: `src/crawlers/settings.py`**
- Bot name: `quotes_crawler`
- Obey robots.txt: `True`
- Concurrent requests: `1` (be respectful)
- Download delay: `2` seconds
- User agent: Custom with contact info
- Item pipelines: Enable PostgresPipeline

### Step 3: Define Item

**File: `src/crawlers/items.py`**
```python
class QuoteItem(scrapy.Item):
    text = scrapy.Field()           # Raw quote text
    author = scrapy.Field()         # Philosopher name
    author_origin = scrapy.Field()  # greek/roman/chinese/persian
    work = scrapy.Field()           # Source work (if available)
    source_url = scrapy.Field()     # URL crawled from
    source_id = scrapy.Field()      # FK to sources table
```

### Step 4: Create Spider

**File: `src/crawlers/spiders/wikiquote.py`**

#### Spider Logic:
1. `start_requests()`:
   - Query enabled sources from DB where spider_name = 'wikiquote'
   - Generate URLs for each philosopher

2. `parse(response)`:
   - Extract author from URL path
   - Find all `<ul>` lists under main content
   - For each `<li>` in allowed sections:
     - Extract quote text
     - Extract work/attribution if nested `<li>` exists
     - Yield QuoteItem

#### Author Origin Mapping:
```python
AUTHOR_ORIGINS = {
    'socrates': 'greek',
    'plato': 'greek',
    'aristotle': 'greek',
    'marcus_aurelius': 'roman',
    'seneca': 'roman',
    'confucius': 'chinese',
    'laozi': 'chinese',
    'rumi': 'persian',
    # ... etc
}
```

### Step 5: Create Pipeline

**File: `src/crawlers/pipelines.py`**

#### Pipeline Logic:
1. `open_spider()`:
   - Create crawl_run record
   - Initialize counters

2. `process_item(item)`:
   - Normalize text using `normalize_text()`
   - Compute hash using `compute_hash()`
   - Build quote dict with all fields
   - Call `insert_quote()`
   - Track items_found / items_inserted

3. `close_spider()`:
   - Update crawl_run with final stats
   - Set status to 'completed' or 'failed'

---

## Data Flow

```
┌─────────────┐     ┌──────────────┐     ┌────────────────┐     ┌──────────────┐
│  Wikiquote  │────>│    Spider    │────>│    Pipeline    │────>│  PostgreSQL  │
│    Page     │     │ (parse HTML) │     │ (deduplicate)  │     │   (quotes)   │
└─────────────┘     └──────────────┘     └────────────────┘     └──────────────┘
                           │                     │
                           │                     │
                           v                     v
                    ┌─────────────┐       ┌─────────────┐
                    │  QuoteItem  │       │ crawl_runs  │
                    │   (yield)   │       │   (stats)   │
                    └─────────────┘       └─────────────┘
```

---

## XPath/CSS Selectors

```python
# Main content area
CONTENT = 'div.mw-parser-output'

# Section headers (h2)
HEADERS = 'h2 .mw-headline::text'

# Quote lists (ul directly under content, not nested)
QUOTE_LISTS = 'div.mw-parser-output > ul'

# Individual quotes (li elements)
QUOTES = 'li'

# Attribution (nested ul > li)
ATTRIBUTION = 'ul li::text'
```

---

## Edge Cases & Handling

| Case | Handling |
|------|----------|
| Empty quote text | Skip (filter in pipeline) |
| Quote too short (<20 chars) | Skip |
| Quote too long (>1000 chars) | Skip |
| Duplicate quote | `ON CONFLICT DO NOTHING` |
| No attribution | Set `work` to NULL |
| Multiple attributions | Take first one |
| Non-English characters | Unicode normalize (NFKC) |
| HTML entities | Scrapy auto-decodes |
| Nested quotes | Flatten, take outer text only |

---

## Rate Limiting & Politeness

- `DOWNLOAD_DELAY = 2` seconds between requests
- `CONCURRENT_REQUESTS = 1` (sequential)
- `ROBOTSTXT_OBEY = True`
- Custom User-Agent with contact
- AutoThrottle enabled

---

## Testing Strategy

1. **Manual test**: Crawl single philosopher page, verify output
2. **Check deduplication**: Run twice, second run should insert 0
3. **Verify DB records**: Query quotes table, check data quality
4. **Monitor crawl_runs**: Check stats match expectations

---

## Commands

```bash
# Run full crawl
docker compose exec app scrapy crawl wikiquote

# Crawl single philosopher (for testing)
docker compose exec app scrapy crawl wikiquote -a philosopher=socrates

# Dry run (no DB writes)
docker compose exec app scrapy crawl wikiquote -s LOG_LEVEL=DEBUG
```

---

## Success Criteria

- [ ] Spider crawls all configured philosopher pages
- [ ] Quotes extracted with correct author attribution
- [ ] Deduplication prevents duplicate inserts
- [ ] crawl_runs table tracks execution stats
- [ ] Respectful crawling (delays, robots.txt)
- [ ] Handles errors gracefully (logs, continues)
