"""Everything that talks to PostgreSQL."""

import os
from datetime import date
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from battery.nyiso import Price

SCHEMA = Path(__file__).with_name("schema.sql")


def connect() -> psycopg.Connection:
    load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set. Copy .env.example to .env first.")
    return psycopg.connect(url, connect_timeout=5)


def create_tables(conn: psycopg.Connection) -> None:
    conn.execute(SCHEMA.read_text())


def save_prices(conn: psycopg.Connection, prices: list[Price]) -> None:
    """Insert prices, updating any hour we already have. Safe to run twice."""
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO day_ahead_prices (zone, hour_start, price_per_mwh)
            VALUES (%s, %s, %s)
            ON CONFLICT (zone, hour_start)
            DO UPDATE SET price_per_mwh = EXCLUDED.price_per_mwh
            """,
            [(p.zone, p.hour_start, p.price_per_mwh) for p in prices],
        )


def prices_for_day(conn: psycopg.Connection, zone: str, day: date) -> list[tuple]:
    """(hour_start, price) for one zone and one New York calendar day, in order."""
    return conn.execute(
        """
        SELECT hour_start, price_per_mwh
        FROM day_ahead_prices
        WHERE zone = %(zone)s
          AND hour_start >= %(day)s::timestamp AT TIME ZONE 'America/New_York'
          AND hour_start < (%(day)s::timestamp + INTERVAL '1 day') AT TIME ZONE 'America/New_York'
        ORDER BY hour_start
        """,
        {"zone": zone, "day": day},
    ).fetchall()


def date_range(conn: psycopg.Connection, zone: str) -> tuple[date | None, date | None]:
    """First and last New York calendar day saved for a zone, or (None, None)."""
    return conn.execute(
        """
        SELECT (MIN(hour_start) AT TIME ZONE 'America/New_York')::date,
               (MAX(hour_start) AT TIME ZONE 'America/New_York')::date
        FROM day_ahead_prices
        WHERE zone = %s
        """,
        (zone,),
    ).fetchone()
