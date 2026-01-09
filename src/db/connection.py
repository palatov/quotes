"""Database connection pool management."""

from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row

from src.config import DATABASE_URL

pool = ConnectionPool(
    DATABASE_URL,
    min_size=2,
    max_size=10,
    kwargs={"row_factory": dict_row}
)


def get_connection():
    """Get a connection from the pool (use as context manager)."""
    return pool.connection()
