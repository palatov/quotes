-- Sources: websites/APIs to crawl
CREATE TABLE sources (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    base_url TEXT NOT NULL,
    spider_name VARCHAR(100) NOT NULL,
    type VARCHAR(20) DEFAULT 'html',
    enabled BOOLEAN DEFAULT true,
    crawl_interval_hours INTEGER DEFAULT 24,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_sources_enabled ON sources(enabled);

-- Quotes: deduplicated quotes from all sources
CREATE TABLE quotes (
    id SERIAL PRIMARY KEY,
    text TEXT NOT NULL,
    text_normalized TEXT NOT NULL,
    content_hash VARCHAR(64) UNIQUE NOT NULL,
    source_id INTEGER REFERENCES sources(id),
    source_url TEXT,
    author VARCHAR(255),
    author_origin VARCHAR(100),
    work VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    last_posted_at TIMESTAMP
);

CREATE INDEX idx_quotes_source_id ON quotes(source_id);
CREATE INDEX idx_quotes_author ON quotes(author);
CREATE INDEX idx_quotes_author_origin ON quotes(author_origin);
CREATE INDEX idx_quotes_last_posted_at ON quotes(last_posted_at);

-- Crawl runs: execution logs for observability
CREATE TABLE crawl_runs (
    id SERIAL PRIMARY KEY,
    source_id INTEGER REFERENCES sources(id),
    started_at TIMESTAMP NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'running',
    items_found INTEGER DEFAULT 0,
    items_inserted INTEGER DEFAULT 0,
    error TEXT
);

CREATE INDEX idx_crawl_runs_source_id ON crawl_runs(source_id);
CREATE INDEX idx_crawl_runs_started_at ON crawl_runs(started_at);
