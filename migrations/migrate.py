#!/usr/bin/env python3
"""Simple migration runner for numbered SQL files."""

import os
import sys
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import DATABASE_URL


def get_connection():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def ensure_migrations_table(conn):
    """Create schema_migrations table if it doesn't exist."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version VARCHAR(255) PRIMARY KEY,
            applied_at TIMESTAMP DEFAULT NOW()
        )
    """)
    conn.commit()


def get_applied_migrations(conn) -> set[str]:
    """Get set of already applied migration versions."""
    result = conn.execute("SELECT version FROM schema_migrations")
    return {row["version"] for row in result.fetchall()}


def get_pending_migrations(migrations_dir: Path, applied: set[str]) -> list[Path]:
    """Get list of SQL files that haven't been applied yet."""
    sql_files = sorted(migrations_dir.glob("*.sql"))
    return [f for f in sql_files if f.name not in applied]


def apply_migration(conn, migration_file: Path):
    """Apply a single migration file."""
    print(f"Applying {migration_file.name}...")

    sql = migration_file.read_text()
    conn.execute(sql)
    conn.execute(
        "INSERT INTO schema_migrations (version) VALUES (%s)",
        (migration_file.name,)
    )
    conn.commit()
    print(f"  Done.")


def main():
    migrations_dir = Path(__file__).parent

    print(f"Connecting to database...")
    with get_connection() as conn:
        ensure_migrations_table(conn)
        applied = get_applied_migrations(conn)
        pending = get_pending_migrations(migrations_dir, applied)

        if not pending:
            print("No pending migrations.")
            return

        print(f"Found {len(pending)} pending migration(s).")
        for migration_file in pending:
            apply_migration(conn, migration_file)

        print(f"\nAll migrations applied successfully.")


if __name__ == "__main__":
    main()
