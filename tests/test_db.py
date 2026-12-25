"""These need the database running. They are skipped if it isn't, and save nothing."""

from datetime import date, datetime, timezone
from decimal import Decimal

import psycopg
import pytest

from battery import db
from battery.nyiso import Price


@pytest.fixture
def conn():
    try:
        connection = db.connect()
    except (psycopg.OperationalError, SystemExit):
        pytest.skip("database is not running")
    db.create_tables(connection)
    yield connection
    connection.rollback()
    connection.close()


def test_saving_twice_updates_instead_of_duplicating(conn):
    hour = datetime(1999, 1, 1, 5, tzinfo=timezone.utc)  # midnight in New York
    db.save_prices(conn, [Price("WEST", hour, Decimal("10.00"))])
    db.save_prices(conn, [Price("WEST", hour, Decimal("12.50"))])
    rows = db.prices_for_day(conn, "WEST", date(1999, 1, 1))
    assert [price for _, price in rows] == [Decimal("12.50")]


def test_day_uses_new_york_time(conn):
    before = datetime(1999, 1, 1, 4, tzinfo=timezone.utc)  # 11 PM the day before
    last = datetime(1999, 1, 2, 4, tzinfo=timezone.utc)  # 11 PM that day
    db.save_prices(conn, [Price("WEST", t, Decimal("1")) for t in (before, last)])
    rows = db.prices_for_day(conn, "WEST", date(1999, 1, 1))
    assert [hour for hour, _ in rows] == [last]
