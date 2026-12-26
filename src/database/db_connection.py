import os
import psycopg2


def get_connection():
    """Create a PostgreSQL database connection using environment variables."""

    password = os.getenv("DB_PASSWORD")

    if not password:
        raise ValueError(
            "DB_PASSWORD is missing. Set it in PowerShell before running the pipeline."
        )

    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        database=os.getenv("DB_NAME", "bundesliga_intelligence"),
        user=os.getenv("DB_USER", "postgres"),
        password=password,
        port=os.getenv("DB_PORT", "5432")
    )