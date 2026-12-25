"""Print the best charging schedule for one day.

Example: python -m battery.schedule_day --zone N.Y.C. --date 2026-11-02
"""

import argparse
from datetime import date

from battery import db, nyiso
from battery.optimizer import Battery, best_schedule


def main() -> None:
    parser = argparse.ArgumentParser(description="Best charging schedule for one day")
    parser.add_argument("--zone", choices=sorted(nyiso.ZONES), default="N.Y.C.")
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--power", type=float, default=1.0, help="MW")
    parser.add_argument("--capacity", type=float, default=4.0, help="MWh")
    parser.add_argument("--efficiency", type=float, default=0.85, help="0 to 1")
    args = parser.parse_args()
    try:
        battery = Battery(args.power, args.capacity, args.efficiency)
    except ValueError as error:
        parser.error(str(error))

    with db.connect() as conn:
        db.create_tables(conn)
        rows = db.prices_for_day(conn, args.zone, args.date)
    if len(rows) != nyiso.hours_in_day(args.date):
        raise SystemExit(f"Only {len(rows)} hours saved for that day. Run battery.load_prices first.")

    schedule = best_schedule([float(price) for _, price in rows], battery)

    print(f"{args.zone} on {args.date}: {battery.power_mw:g} MW, {battery.capacity_mwh:g} MWh\n")
    print("Hour           Price  Action             Stored")
    for (hour_start, price), charge, discharge, stored in zip(
        rows, schedule.charge_mw, schedule.discharge_mw, schedule.stored_mwh
    ):
        action = ""
        if charge > 0:
            action = f"charge    {charge:.2f} MW"
        elif discharge > 0:
            action = f"discharge {discharge:.2f} MW"
        local = hour_start.astimezone(nyiso.NEW_YORK)
        print(f"{local:%H:%M %Z}  ${price:>8}  {action:<17}  {stored:.2f} MWh")
    print(f"\nProfit: ${schedule.profit:.2f}")


if __name__ == "__main__":
    main()
