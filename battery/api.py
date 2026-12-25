"""Web API. Start it with: python -m uvicorn battery.api:app --reload"""

from collections.abc import Iterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel

from battery import db, nyiso
from battery.optimizer import Battery, best_schedule


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once when the server starts."""
    try:
        with db.connect() as conn:
            db.create_tables(conn)
    except psycopg.OperationalError as error:
        raise RuntimeError("Can't reach the database. Run: docker compose up -d --wait") from error
    yield


app = FastAPI(title="Battery Scheduler", lifespan=lifespan)


def get_conn() -> Iterator[psycopg.Connection]:
    """Give each request its own database connection, and close it afterwards."""
    try:
        conn = db.connect()
    except psycopg.OperationalError as error:
        raise HTTPException(503, "The database is not available.") from error
    try:
        yield conn
    finally:
        conn.close()


def check_zone(zone: str) -> str:
    if zone not in nyiso.ZONES:
        raise HTTPException(422, f"Unknown zone. Choose one of: {', '.join(sorted(nyiso.ZONES))}")
    return zone


Conn = Annotated[psycopg.Connection, Depends(get_conn)]
Zone = Annotated[str, Depends(check_zone)]


class DateRange(BaseModel):
    first: date
    last: date


class Hour(BaseModel):
    start: datetime
    price_per_mwh: float
    charge_mw: float
    discharge_mw: float
    stored_mwh: float


class ScheduleResponse(BaseModel):
    zone: str
    date: date
    profit: float
    hours: list[Hour]


@app.get("/zones")
def list_zones() -> list[str]:
    return sorted(nyiso.ZONES)


@app.get("/date-range")
def get_date_range(zone: Zone, conn: Conn) -> DateRange:
    """First and last day with saved prices."""
    first, last = db.date_range(conn, zone)
    if first is None:
        raise HTTPException(404, "No prices saved for this zone yet.")
    return DateRange(first=first, last=last)


@app.get("/schedule")
def get_schedule(
    zone: Zone,
    date: date,
    conn: Conn,
    power_mw: Annotated[float, Query(gt=0, le=1000)] = 1,
    capacity_mwh: Annotated[float, Query(gt=0, le=10000)] = 4,
    efficiency: Annotated[float, Query(gt=0, le=1)] = 0.85,
) -> ScheduleResponse:
    """The most profitable schedule for one zone and one day."""
    rows = db.prices_for_day(conn, zone, date)
    if len(rows) != nyiso.hours_in_day(date):
        raise HTTPException(404, f"No complete set of prices saved for {date}.")

    prices = [float(price) for _, price in rows]
    result = best_schedule(prices, Battery(power_mw, capacity_mwh, efficiency))
    hours = [
        Hour(
            start=start.astimezone(nyiso.NEW_YORK),
            price_per_mwh=price,
            charge_mw=charge,
            discharge_mw=discharge,
            stored_mwh=stored,
        )
        for (start, _), price, charge, discharge, stored in zip(
            rows, prices, result.charge_mw, result.discharge_mw, result.stored_mwh
        )
    ]
    return ScheduleResponse(zone=zone, date=date, profit=round(result.profit, 2), hours=hours)
