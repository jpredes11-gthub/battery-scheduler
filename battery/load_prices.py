"""Download prices and save them.

Example: python -m battery.load_prices --start 2026-11-01 --end 2026-11-30
"""

import argparse
from collections import Counter
from datetime import date, timedelta

from battery import db, nyiso


def find_gaps(prices: list[nyiso.Price], start: date, end: date) -> list[str]:
    """Describe any zone and day that doesn't have the expected number of hours."""
    counts = Counter(
        (p.zone, p.hour_start.astimezone(nyiso.NEW_YORK).date()) for p in prices
    )
    gaps = []
    day = start
    while day <= end:
        expected = nyiso.hours_in_day(day)
        for zone in sorted(nyiso.ZONES):
            if counts[zone, day] != expected:
                gaps.append(f"{day} {zone}: {counts[zone, day]} of {expected} hours")
        day += timedelta(days=1)
    return gaps


def main() -> None:
    parser = argparse.ArgumentParser(description="Load NYISO day-ahead prices")
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    if args.end < args.start:
        parser.error("--end must not be before --start")

    print(f"Downloading {args.start} to {args.end}...")
    prices = nyiso.fetch_prices(args.start, args.end)

    # The "with" block saves everything at the end, or nothing if there's an error.
    with db.connect() as conn:
        db.create_tables(conn)
        db.save_prices(conn, prices)
    print(f"Saved {len(prices)} hourly prices.")

    gaps = find_gaps(prices, args.start, args.end)
    if gaps:
        print(f"Warning: {len(gaps)} incomplete zone-days. First few:")
        print("\n".join(gaps[:5]))


if __name__ == "__main__":
    main()
