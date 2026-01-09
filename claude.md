# Project: Quotes Bot

## Overview
Telegram bot posting ancient philosopher quotes from a PostgreSQL database, populated by Scrapy crawlers.

## Tech Stack
- Python 3.11+
- PostgreSQL + psycopg3 (no ORM)
- Scrapy (crawlers)
- APScheduler (scheduling)
- python-telegram-bot (bot)
- Docker Compose (deployment)

## Key Decisions
- Raw SQL over SQLAlchemy (simple schema, 3 tables)
- Numbered .sql migrations over Alembic
- Quote dedup via SHA256 hash of normalized text
- APScheduler over Celery (simpler for MVP)

## Commands
```bash
# Start services (postgres + app)
docker compose up -d

# Run migrations
docker compose exec app python migrations/migrate.py

# Run crawler manually
docker compose exec app scrapy crawl wikiquote

# View logs
docker compose logs -f app
```

## Deployment
- Local development with Docker Compose
- Same setup deploys to VPS later (Hetzner/DO/Linode ~$5/mo)
- No backups for MVP

## Project Structure
```
quotes/
├── migrations/          # Numbered SQL files + migrate.py runner
├── src/
│   ├── config.py        # Environment config
│   ├── db/              # Connection pool + query functions
│   ├── crawlers/        # Scrapy project with spiders
│   ├── pipelines/       # Scrapy pipeline for PostgreSQL
│   ├── scheduler/       # APScheduler jobs
│   └── bot/             # Telegram bot (Phase 2)
└── tests/
```

## Database Tables
- `sources` - crawl targets (url, spider name, enabled flag)
- `quotes` - deduplicated quotes (text, author, content_hash unique)
- `crawl_runs` - execution logs per crawl

## Quote Deduplication
1. Normalize: trim, collapse whitespace, normalize unicode
2. Hash: `SHA256(text_normalized)`
3. Insert: `ON CONFLICT (content_hash) DO NOTHING`

## Philosopher Categories
- Greek: Socrates, Plato, Aristotle, Heraclitus, Epicurus, Diogenes
- Roman/Stoic: Marcus Aurelius, Seneca, Epictetus, Cicero
- Chinese: Confucius, Laozi, Zhuangzi, Mencius, Sun Tzu
- Persian: Rumi, Hafez, Omar Khayyam, Saadi
