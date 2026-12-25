"""Print one day's prices.

Example: python -m battery.show_day --zone N.Y.C. --date 2026-11-02
"""

import argparse
from datetime import date

from battery import db, nyiso


def main() -> None:
    parser = argparse.ArgumentParser(description="Show one day of prices")
    parser.add_argument("--zone", choices=sorted(nyiso.ZONES), default="N.Y.C.")
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    args = parser.parse_args()

    with db.connect() as conn:
        db.create_tables(conn)
        rows = db.prices_for_day(conn, args.zone, args.date)
    if not rows:
        raise SystemExit("No prices saved for that day. Run battery.load_prices first.")

    for hour_start, price in rows:
        local = hour_start.astimezone(nyiso.NEW_YORK)
        print(f"{local:%H:%M %Z}  ${price:>8}  {'#' * max(0, int(price / 4))}")

    cheapest = min(rows, key=lambda r: r[1])
    priciest = max(rows, key=lambda r: r[1])
    print(f"\nCheapest: ${cheapest[1]} at {cheapest[0].astimezone(nyiso.NEW_YORK):%H:%M}")
    print(f"Priciest: ${priciest[1]} at {priciest[0].astimezone(nyiso.NEW_YORK):%H:%M}")


if __name__ == "__main__":
    main()
