from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from battery import db
from battery.api import app, get_conn
from battery.nyiso import Price

DAY = "1999-01-01"


@pytest.fixture
def client(conn):
    """The API, using the test connection. Midnight to noon is cheap, the rest is expensive."""
    midnight = datetime(1999, 1, 1, 5, tzinfo=timezone.utc)
    db.save_prices(
        conn,
        [
            Price("WEST", midnight + timedelta(hours=h), Decimal(10 if h < 12 else 50))
            for h in range(24)
        ],
    )
    app.dependency_overrides[get_conn] = lambda: conn
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_zones(client):
    assert "N.Y.C." in client.get("/zones").json()


def test_schedule(client):
    response = client.get(
        "/schedule",
        params={"zone": "WEST", "date": DAY, "power_mw": 1, "capacity_mwh": 2, "efficiency": 1},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["profit"] == 80  # 2 MWh bought at $10 and sold at $50
    assert len(body["hours"]) == 24
    assert body["hours"][0]["start"] == "1999-01-01T00:00:00-05:00"


def test_date_range(client):
    assert client.get("/date-range", params={"zone": "WEST"}).json()["first"] == DAY


def test_day_without_prices_is_not_found(client):
    response = client.get("/schedule", params={"zone": "WEST", "date": "1998-06-01"})
    assert response.status_code == 404


@pytest.mark.parametrize(
    "bad",
    [{"zone": "MARS"}, {"date": "tomorrow"}, {"power_mw": -1}, {"efficiency": 1.5}],
)
def test_bad_input_is_rejected(client, bad):
    params = {"zone": "WEST", "date": DAY} | bad
    assert client.get("/schedule", params=params).status_code == 422
