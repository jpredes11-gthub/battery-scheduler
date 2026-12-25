"""Download and read day-ahead electricity prices from NYISO, New York's grid operator."""

import csv
import io
import zipfile
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

import requests

NEW_YORK = ZoneInfo("America/New_York")

# NYISO publishes one zip per month, with one CSV per day inside.
MONTH_URL = "https://mis.nyiso.com/public/csv/damlbmp/{:%Y%m}01damlbmp_zone_csv.zip"

# The 11 zones inside New York. The files also list neighbouring grids, which we skip.
ZONES = {
    "CAPITL", "CENTRL", "DUNWOD", "GENESE", "HUD VL", "LONGIL",
    "MHK VL", "MILLWD", "N.Y.C.", "NORTH", "WEST",
}


@dataclass(frozen=True)
class Price:
    zone: str
    hour_start: datetime  # UTC
    price_per_mwh: Decimal


def parse_prices(csv_text: str) -> list[Price]:
    """Turn one day's CSV into Price rows."""
    reader = csv.DictReader(io.StringIO(csv_text))
    needed = {"Time Stamp", "Name", "LBMP ($/MWHr)"}
    missing = needed - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"NYISO file is missing columns: {sorted(missing)}")

    prices = []
    seen = Counter()
    for row in reader:
        zone = row["Name"]
        if zone not in ZONES:
            continue
        local = datetime.strptime(row["Time Stamp"], "%m/%d/%Y %H:%M")
        # When clocks go back, 01:00 appears twice. fold=1 marks the second one.
        fold = min(seen[zone, local], 1)
        seen[zone, local] += 1
        moment = local.replace(tzinfo=NEW_YORK, fold=fold).astimezone(timezone.utc)
        prices.append(Price(zone, moment, Decimal(row["LBMP ($/MWHr)"])))
    return prices


def read_month_zip(content: bytes) -> list[Price]:
    """Read every daily CSV inside a monthly zip."""
    prices = []
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        for name in sorted(archive.namelist()):
            if name.endswith(".csv"):
                prices += parse_prices(archive.read(name).decode("utf-8-sig"))
    return prices


def months_between(start: date, end: date) -> list[date]:
    """First day of every month from start to end, including both."""
    months = []
    month = start.replace(day=1)
    while month <= end:
        months.append(month)
        month = (month + timedelta(days=32)).replace(day=1)
    return months


def fetch_prices(start: date, end: date) -> list[Price]:
    """Download prices for every day from start to end, including both."""
    prices = []
    for month in months_between(start, end):
        response = requests.get(MONTH_URL.format(month), timeout=60)
        response.raise_for_status()
        prices += read_month_zip(response.content)
    return [p for p in prices if start <= p.hour_start.astimezone(NEW_YORK).date() <= end]


def hours_in_day(day: date) -> int:
    """24 on most days, 23 when clocks go forward, 25 when they go back."""
    midnight = datetime(day.year, day.month, day.day, tzinfo=NEW_YORK)
    after = day + timedelta(days=1)
    next_midnight = datetime(after.year, after.month, after.day, tzinfo=NEW_YORK)
    seconds = next_midnight.timestamp() - midnight.timestamp()
    return round(seconds / 3600)
