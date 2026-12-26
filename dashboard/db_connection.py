
import os
import psycopg2


def get_connection():
    """Create a fresh PostgreSQL connection."""

    password = os.getenv("DB_PASSWORD")

    if not password:
        raise ValueError(
            "DB_PASSWORD is missing. Set it in PowerShell."
        )

    return psycopg2.connect(
        host="localhost",
        database="bundesliga_intelligence",
        user="postgres",
        password=password,
        port=5432
    )

