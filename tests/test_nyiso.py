import io
import zipfile
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from battery.load_prices import find_gaps
from battery.nyiso import hours_in_day, months_between, parse_prices, read_month_zip

HEADER = (
    '"Time Stamp","Name","PTID","LBMP ($/MWHr)",'
    '"Marginal Cost Losses ($/MWHr)","Marginal Cost Congestion ($/MWHr)"\n'
)


def line(time, zone="WEST", price="30.00"):
    return f'"{time}","{zone}",61752,{price},0.00,0.00\n'


def test_reads_price_and_converts_to_utc():
    [price] = parse_prices(HEADER + line("12/01/2026 00:00", "N.Y.C.", "45.67"))
    assert price.zone == "N.Y.C."
    assert price.price_per_mwh == Decimal("45.67")
    assert price.hour_start == datetime(2026, 12, 1, 5, tzinfo=timezone.utc)


def test_skips_neighbouring_grids():
    assert parse_prices(HEADER + line("12/01/2026 00:00", "PJM")) == []


def test_keeps_negative_prices():
    [price] = parse_prices(HEADER + line("12/01/2026 00:00", price="-3.20"))
    assert price.price_per_mwh == Decimal("-3.20")


def test_repeated_hour_when_clocks_go_back():
    text = HEADER + line("11/01/2026 01:00", price="10") + line("11/01/2026 01:00", price="20")
    first, second = parse_prices(text)
    assert first.hour_start == datetime(2026, 11, 1, 5, tzinfo=timezone.utc)
    assert second.hour_start == datetime(2026, 11, 1, 6, tzinfo=timezone.utc)


def test_clear_error_if_nyiso_changes_the_format():
    with pytest.raises(ValueError, match="missing columns"):
        parse_prices("a,b\n1,2\n")


def test_reads_every_day_in_a_zip():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("20261201.csv", HEADER + line("12/01/2026 00:00"))
        archive.writestr("20261202.csv", HEADER + line("12/02/2026 00:00"))
    assert len(read_month_zip(buffer.getvalue())) == 2


def test_months_between_crosses_new_year():
    months = months_between(date(2026, 11, 15), date(2027, 1, 2))
    assert months == [date(2026, 11, 1), date(2026, 12, 1), date(2027, 1, 1)]


@pytest.mark.parametrize(
    "day, hours",
    [(date(2026, 12, 1), 24), (date(2026, 3, 8), 23), (date(2026, 11, 1), 25)],
)
def test_hours_in_day(day, hours):
    assert hours_in_day(day) == hours


def test_reports_missing_hours():
    prices = parse_prices(HEADER + line("12/01/2026 00:00"))
    gaps = find_gaps(prices, date(2026, 12, 1), date(2026, 12, 1))
    assert "2026-12-01 WEST: 1 of 24 hours" in gaps
