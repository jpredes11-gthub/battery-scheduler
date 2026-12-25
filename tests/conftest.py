"""Shared test setup. pytest loads this file automatically."""

import psycopg
import pytest

from battery import db


@pytest.fixture
def conn():
    """A database connection that undoes everything the test did."""
    try:
        connection = db.connect()
    except (psycopg.OperationalError, SystemExit):
        pytest.skip("database is not running")
    db.create_tables(connection)
    yield connection
    connection.rollback()
    connection.close()
